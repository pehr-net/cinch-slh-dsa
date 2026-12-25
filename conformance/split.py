"""ACVP's cases in N jobs side by side: the conformance step once per share, then the sum.

    python3 conformance/split.py N [REGEX] [-- RUN_ARGS ...]

Runs from the port's checkout, with the environment run.py takes
(CINCH_PORTS_RUNNER, CINCH_PORTS_STAGE3, CINCH_NEED); RUN_ARGS go to run.py, such as
--target MACHINE. Each share's output is in scratch/conformance/share-I.log. Exits 0 only when
every share ended well, none failed a case, and the shares add up to every case chosen.

Given no REGEX, and once every share has its verdict and they add up, it writes the counts to
conformance/result.json, in the kit's form (cinch-ports' registry.py), failures included, with the
commit they ran on and how many cases acvp.py left out. Shares of different commits, shares that
left out different numbers, one share or a selection never do: they are not the suite.
"""
import datetime
import json
import pathlib
import re
import subprocess
import sys

JUDGED = "FIPS 205's twelve parameter sets"
LEFT_OUT = "SP 800-230's draft parameter sets, which FIPS 205 doesn't define"


def read(text):
    """(cases in the share, cases chosen in all, passed, failed) of a share's output, or None."""
    got = re.search(r'^lines to judge: (\d+) of (\d+), share', text, re.M), re.search(r'^passed (\d+) failed (\d+)', text, re.M)
    return tuple(int(x) for m in got for x in m.groups()) if all(got) else None


def ran_on(text):
    """The port's commit a share ran on, or None where its output names none."""
    got = re.search(r'^port commit: (\S+)$', text, re.M)
    return got and got[1]


def left_out(text):
    """How many of the vectors' cases a share says acvp.py left out, for sets FIPS 205 does not define."""
    return sum(int(x) for x in re.findall(r'^ *(\d+) \S+ \S+: not FIPS 205, left out$', text, re.M))


def result_of(passed, total, skipped, commit):
    return {'suite': "NIST's ACVP vectors for SLH-DSA (FIPS 205): key generation, signing and verification, all twelve parameter sets",
            'passed': passed, 'total': total, 'date': datetime.datetime.now().astimezone().date().isoformat(),
            'sections': {JUDGED: {'passed': passed, 'total': total}, **({LEFT_OUT: {'skipped': skipped}} if skipped else {})},
            **({'port_commit': commit} if commit else {})}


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
    good, judged, passed, failed, chosen = True, True, 0, 0, set()
    commits, skipped = set(), set()
    for log, job in jobs:
        code = job.wait()
        got = read(log.read_text())
        commits.add(ran_on(log.read_text()))
        skipped.add(left_out(log.read_text()))
        ended = code == 0 and got is not None and got[0] == got[2] + got[3]
        print(f'{log}: exit {code}, ' + (f'{got[2]} passed, {got[3]} failed' if got else 'no verdict'))
        good &= ended
        judged &= got is not None and got[0] == got[2] + got[3]
        if got:
            passed, failed, chosen = passed + got[2], failed + got[3], chosen | {got[1]}
    whole = chosen == {passed + failed}
    print(f'{passed} passed, {failed} failed, of {"/".join(map(str, sorted(chosen))) or "?"} chosen')
    if len(commits) > 1:
        print(f'the shares ran on different commits, so they are not one result: {", ".join(sorted(map(str, commits)))}')
        good = False
    elif len(skipped) > 1:
        print(f'the shares left out different numbers of cases, so they are not one result: {", ".join(map(str, sorted(skipped)))}')
        good = False
    elif judged and whole and pattern == '.':
        pathlib.Path('conformance/result.json').write_text(json.dumps(result_of(passed, passed + failed, *skipped, *commits), indent=1) + '\n')
        print('wrote conformance/result.json')
    sys.exit(0 if good and whole and passed and not failed else 1)


if __name__ == '__main__':
    main()
