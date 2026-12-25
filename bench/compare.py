#!/usr/bin/env python3
"""Run compare.cinch's executable, report each library's median per case, and write the record.

The program times cinch-slh-dsa, RustCrypto's slh-dsa crate and PyPI's pqcrypto in its own
process, each around one call per case and round (compare.cinch), the competitors through
cinch-bindings' routes. This runs it with pqcrypto on the embedded CPython's path, drops its
first round as warm-up, and prints every library's median time per case and its ratio to
cinch-slh-dsa's. The libraries must give the same answer, or the run fails.
cinch-flatbuffers' bench/compare.py, adapted.

With --record, it also writes the run's record (cinch-ports' portbench/README.md): the
context and every measured round of every library. bench/record.py is a copy of cinch-ports'
portbench/record.py; cinch-ports' portbench/render.py makes the report and the README's speed
section from the record.

Usage: compare.py COMPARE_EXE --site DIR [--record PATH --machine NAME --compiler-tree DIR
                                          [--patches DIR] [--port-commit C] --opt N --lto KIND]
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


def implementations():
    return {
        OURS: {"role": "cinch", "package": OURS, "version": None},
        "slh-dsa-rs": {"role": "rust", "package": "slh-dsa",
                       "version": record.crate_version(HERE.parent / "crates" / "Cargo.lock", "slh-dsa"),
                       "via": "cinch-bindings' crates route",
                       "build": record.cargo_profile(HERE.parent / "crates" / "Cargo.toml")},
        "pqcrypto-py": {"role": "python", "package": "pqcrypto", "version": record.dist_version("pqcrypto"),
                        "via": "cinch-bindings' pypi route, CPython embedded"},
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("exe")
    ap.add_argument("--site", required=True, help="the directory holding pqcrypto, for the embedded CPython")
    ap.add_argument("--record", type=Path, help="write the run's record here")
    ap.add_argument("--machine", help="the VM's name")
    ap.add_argument("--compiler-tree", help="the Stage 3 tree compare.cinch was built with")
    ap.add_argument("--patches", help="the directory of patches that tree was built with")
    ap.add_argument("--port-commit", help="the port's commit, as the workstation read it")
    ap.add_argument("--opt", type=int, default=2)
    ap.add_argument("--lto", default="thin")
    args = ap.parse_args()
    sys.path.insert(0, args.site)  # for record.dist_version("pqcrypto")
    if args.record:
        ctx = record.context(
            OURS, args.machine, args.exe, record.compiler(args.compiler_tree, args.patches),
            {"opt": args.opt, "lto": args.lto, "driver": "cinch-project"}, implementations(), WARMUP,
            "the Cinch runtime's monotonic clock (cinch_clock_monotonic_ns) around one call",
            port_commit=args.port_commit,
            upstreams=record.upstreams(HERE.parent / "upstream.json"),
            notes="SHA2 and SHAKE at 128s, 128f and 256s. keygen: one key pair, from three fixed seeds "
                  "in this library and the crate, from the OS in pqcrypto. sign: one signature of 1 KiB "
                  "under an empty context by this library's key, deterministic here and in the crate, "
                  "hedged in pqcrypto. verify: 10 verifications of this library's signature. Answers "
                  "count the calls that succeeded.")
    env = dict(os.environ, PYTHONPATH=args.site)
    out = subprocess.run([args.exe], capture_output=True, text=True, check=False, env=env)
    if out.returncode:
        sys.exit(f"{args.exe} exited {out.returncode}: {out.stdout.strip()[-400:]} {out.stderr.strip()[-400:]}")
    times, answers, counts, samples = {}, {}, {}, []
    for line in out.stdout.splitlines():
        case, name, ns, answer = line.split()
        answers.setdefault(case, set()).add(int(answer))
        rnd = counts.get((case, name), 0) - WARMUP
        counts[(case, name)] = rnd + WARMUP + 1
        if rnd >= 0:  # the first round warms up
            times.setdefault(case, {}).setdefault(name, []).append(int(ns) / 1e6)
            samples.append((case, name, rnd, int(ns), int(answer)))
    wrong = {c: a for c, a in answers.items() if len(a) != 1}
    if wrong:
        sys.exit(f"the libraries disagree: {wrong}\n{out.stdout}")
    print(f"{'case':18} {'library':14} {'median ms':>11} {'x ' + OURS:>17}  answer")
    for case, libraries in times.items():
        medians = {n: statistics.median(t) for n, t in libraries.items()}
        for name, ms in medians.items():
            ratio = ms / medians[OURS]
            print(f"{case:18} {name:14} {ms:11.3f} {ratio:17.3f}  {next(iter(answers[case]))}", flush=True)
    if args.record:
        rounds = max(counts.values()) - WARMUP
        record.write(args.record, ctx, samples, rounds)
        print(f"record: {args.record}", flush=True)


if __name__ == "__main__":
    main()
