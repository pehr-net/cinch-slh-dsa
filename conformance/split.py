"""ACVP's cases in N jobs side by side: the conformance step once per share, then the sum.

    python3 conformance/split.py N [REGEX] [-- RUN_ARGS ...]

Runs on the workstation, from the port's checkout, with the environment run.py takes
(CINCH_PORTS_RUNNER, CINCH_PORTS_STAGE3, CINCH_NEED); RUN_ARGS go to run.py, such as
--target barrow. Each share's output is in scratch/conformance/share-I.log. Exits 0 only when
every share ended well, none failed a case, and the shares add up to every case chosen.
"""
import pathlib
import re
import subprocess
import sys


def read(text):
    """(cases in the share, cases chosen in all, passed, failed) of a share's output, or None."""
    got = re.search(r'^lines to judge: (\d+) of (\d+), share', text, re.M), re.search(r'^passed (\d+) failed (\d+)', text, re.M)
    return tuple(int(x) for m in got for x in m.groups()) if all(got) else None


def main():
    args, run_args = sys.argv[1:], []
    if '--' in args:
        at = args.index('--')
        args, run_args = args[:at], args[at + 1:]
    n, pattern = int(args[0]), args[1] if len(args) > 1 else '.'
    logs = pathlib.Path('scratch/conformance')
    logs.mkdir(parents=True, exist_ok=True)
    jobs = []
    for i in range(1, n + 1):
        log = logs / f'share-{i}.log'
        with log.open('w') as out:
            jobs.append((log, subprocess.Popen(
                [sys.executable, '../cinch-ports/run.py', *run_args, 'conformance', '--', pattern, f'{i}/{n}'],
                stdout=out, stderr=subprocess.STDOUT)))
    good, passed, failed, chosen = True, 0, 0, set()
    for log, job in jobs:
        code = job.wait()
        got = read(log.read_text())
        ended = code == 0 and got is not None and got[0] == got[2] + got[3]
        print(f'{log}: exit {code}, ' + (f'{got[2]} passed, {got[3]} failed' if got else 'no verdict'))
        good &= ended
        if got:
            passed, failed, chosen = passed + got[2], failed + got[3], chosen | {got[1]}
    whole = chosen == {passed + failed}
    print(f'{passed} passed, {failed} failed, of {"/".join(map(str, sorted(chosen))) or "?"} chosen')
    sys.exit(0 if good and whole and passed and not failed else 1)


if __name__ == '__main__':
    main()
