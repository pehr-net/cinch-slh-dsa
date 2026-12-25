#!/usr/bin/env python3
"""Run compare.cinch's executable, report each library's median per case, and write the record.

The program times cinch-slh-dsa, RustCrypto's slh-dsa crate and PyPI's pqcrypto in its own
process, each around one call per case and round (compare.cinch), the competitors through
cinch-bindings' routes. This launches it 10 times, the method's independent unit (cinch-ports'
portbench/README.md, "Integrity"), fails on libraries that answer differently or a call that
failed, drops each launch's first round as warm-up, and prints every library's median time per
case and its ratio to cinch-slh-dsa's. cinch-ml-dsa's bench/compare.py, adapted.

With --record, it also writes the run's record (portbench/README.md): the context and every
measured round of every library. bench/record.py is a copy of portbench/record.py;
portbench/render.py makes the report and the README's speed section from the record.

Usage: compare.py COMPARE_EXE --site DIR [--launches N] [--rounds N]
                  [--record PATH --machine NAME [--host NAME] --compiler-tree DIR [--patches DIR]
                   [--port-commit C] --opt N --lto KIND]
"""

import argparse
import os
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I leaves the script's own directory off the path
import record  # noqa: E402 - bench/record.py, beside this file

OURS = "cinch-slh-dsa"
WARMUP = 1
LAUNCHES = 10
VERIFIES = 10  # compare.cinch's verify-reps
NOTES = (
    "SHA2 and SHAKE at 128s, 128f and 256s. keygen: one key pair, from three fixed seeds "
    "in this library and the crate, from the OS in pqcrypto. sign: one signature of 1 KiB "
    "under an empty context by this library's key, deterministic here and in the crate, "
    "hedged in pqcrypto. verify: 10 verifications of this library's signature. Answers "
    "count the calls that succeeded."
)


def implementations(site):
    sys.path.insert(0, site)  # where the fetched wheel was unpacked, for its metadata
    return {
        OURS: {"role": "cinch", "package": OURS, "version": None, "build": {"opt_level": 2, "lto": "thin"}},
        "slh-dsa-rs": {"role": "rust", "package": "slh-dsa",
                       "version": record.crate_version(HERE.parent / "crates" / "Cargo.lock", "slh-dsa"),
                       "via": "cinch-bindings' crates route",
                       "build": record.cargo_profile(HERE.parent / "crates" / "Cargo.toml")},
        "pqcrypto-py": {"role": "python", "package": "pqcrypto", "version": record.dist_version("pqcrypto"),
                        "via": "cinch-bindings' pypi route, CPython embedded"},
    }


def launch(args, n):
    """The measured samples of one launch of the program, numbered `n`, each named as
    portbench's record.py takes them."""
    env = {**os.environ, "PYTHONPATH": args.site, **({"PORTBENCH_ROUNDS": str(args.rounds)} if args.rounds else {})}
    out = subprocess.run([args.exe], capture_output=True, text=True, check=False, env=env)
    if out.returncode or not out.stdout:
        sys.exit(f"{args.exe} exited {out.returncode} on launch {n}: {out.stderr.strip()[-400:]}\n{out.stdout[-400:]}")
    counts, samples = {}, []
    for line in out.stdout.splitlines():
        case, name, ns, thread, process, cpu0, cpu1, answer = line.split()
        rnd = counts.get((case, name), 0) - WARMUP
        counts[(case, name)] = rnd + WARMUP + 1
        if rnd >= 0:  # each launch's first round warms up
            samples.append({"case": case, "implementation": name, "round": rnd, "ns": int(ns),
                            "answer": int(answer), "cpu_time": int(thread), "process_cpu_time": int(process),
                            "cpus": (int(cpu0), int(cpu1)), "launch": n})
    return samples


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("exe")
    ap.add_argument("--site", required=True, help="the directory holding pqcrypto, for the embedded CPython")
    ap.add_argument("--record", type=Path, help="write the run's record here")
    ap.add_argument("--machine", help="the VM's name")
    ap.add_argument("--host", help="the physical machine the VM runs on, which the VM cannot see")
    ap.add_argument("--launches", type=int, default=LAUNCHES, help=f"times the program is launched (default {LAUNCHES})")
    ap.add_argument("--rounds", type=int, help="rounds per launch, the warm-up included (default: compare.cinch's 11)")
    ap.add_argument("--compiler-tree", help="the Stage 3 tree compare.cinch was built with")
    ap.add_argument("--patches", help="the directory of patches that tree was built with")
    ap.add_argument("--port-commit", help="the port's commit, as the workstation read it")
    ap.add_argument("--opt", type=int, default=2)
    ap.add_argument("--lto", default="thin")
    args = ap.parse_args()
    if args.record:
        ctx = record.context(
            OURS, args.machine, args.exe, record.compiler(args.compiler_tree, args.patches),
            {"opt": args.opt, "lto": args.lto, "driver": "cinch-project"}, implementations(args.site),
            WARMUP, "portbench's clocks (clocks.rs) around one call: CLOCK_MONOTONIC as real_time, the calling "
            "thread's CPU time as cpu_time, the process's as process_cpu_time",
            port_commit=args.port_commit, host=args.host, upstreams=record.upstreams(HERE.parent / "upstream.json"),
            notes=NOTES)
    samples = [s for n in range(args.launches) for s in launch(args, n)]
    answers = {}
    for s in samples:
        answers.setdefault(s["case"], set()).add(s["answer"])
    wrong = {c: a for c, a in answers.items() if a != {VERIFIES if c.startswith("verify/") else 1}}
    if wrong:
        sys.exit(f"a call failed, or the libraries disagree: {wrong}")
    print(f"{'case':18} {'library':13} {'median ms':>10} {'x ' + OURS:>15}  answer")
    for case, got in answers.items():
        names = dict.fromkeys(s["implementation"] for s in samples if s["case"] == case)
        medians = {n: statistics.median(s["ns"] / 1e6 for s in samples
                                        if s["case"] == case and s["implementation"] == n) for n in names}
        for name, ms in medians.items():
            print(f"{case:18} {name:13} {ms:10.3f} {ms / medians[OURS]:15.2f}  {next(iter(got))}",
                  flush=True)
    if args.record:
        record.write(args.record, ctx, samples, 1 + max(s["round"] for s in samples))
        print(f"record: {args.record}", flush=True)


if __name__ == "__main__":
    main()
