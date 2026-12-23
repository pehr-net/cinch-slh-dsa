"""ACVP's SLH-DSA vectors as one line per test, for conformance/acvp.cinch to run.

    python3 -I conformance/acvp.py ACVP_DIR OUT [SET ...]

ACVP_DIR holds one directory per test group file (steps/fetch.sh fetches them at the pin in
upstream.json), each with its internalProjection.json, the prompts and expected answers
together. OUT gets one line per test, fields separated by one space, byte strings in hex and
"." for an empty one or one the interface does not take:

    K SET ID SKSEED SKPRF PKSEED SK PK                           keyGen
    S SET ID IFACE HASH SK MSG CTX RND SIG                       sigGen (RND "." when deterministic)
    V SET ID IFACE HASH PK MSG CTX SIG EXPECT                    sigVer (EXPECT 1 or 0)

IFACE is internal, pure or prehash; HASH the pre-hash's ACVP name or "."; ID the file's
short name and the test's tcId. This script only reformats: every answer is computed and
judged by the Cinch program. Sets FIPS 205 does not define (the "-24" sets of the tr1
revision) are counted on stderr and left out; given SET names, only those sets are written.
"""
import collections
import json
import pathlib
import sys

FIPS205 = {f'SLH-DSA-{f}-{c}{t}' for f in ('SHA2', 'SHAKE') for c in ('128', '192', '256') for t in 'sf'}
FILES = {'SLH-DSA-keyGen-FIPS205': 'kg', 'SLH-DSA-sigGen-FIPS205': 'sg', 'SLH-DSA-sigVer-FIPS205': 'sv',
         'SLH-DSA-sigGen-FIPS205-tr1': 'sg1', 'SLH-DSA-sigVer-FIPS205-tr1': 'sv1'}


def h(v):
    return v.lower() if v else '.'


def iface(group):
    if group.get('signatureInterface') == 'internal':
        return 'internal'
    return 'prehash' if group.get('preHash') == 'preHash' else 'pure'


def lines(name, short, doc, only, tally):
    for g in doc['testGroups']:
        ps = g['parameterSet']
        if ps not in FIPS205:
            tally[f'{name} {ps}: not FIPS 205, left out'] += len(g['tests'])
            continue
        if only and ps not in only:
            continue
        for t in g['tests']:
            tid = f"{short}-{t['tcId']}"
            if doc['mode'] == 'keyGen':
                yield f"K {ps} {tid} {h(t['skSeed'])} {h(t['skPrf'])} {h(t['pkSeed'])} {h(t['sk'])} {h(t['pk'])}"
                continue
            i = iface(g)
            ctx = '.' if i == 'internal' else h(t.get('context'))
            hsh = t['hashAlg'] if i == 'prehash' else '.'
            if doc['mode'] == 'sigGen':
                rnd = '.' if g['deterministic'] else h(t['additionalRandomness'])
                yield f"S {ps} {tid} {i} {hsh} {h(t['sk'])} {h(t['message'])} {ctx} {rnd} {h(t['signature'])}"
            else:
                yield f"V {ps} {tid} {i} {hsh} {h(t['pk'])} {h(t['message'])} {ctx} {h(t['signature'])} {int(t['testPassed'])}"
            tally[f"{name} {i}{' with a context' if i == 'internal' and t.get('context') else ''}"] += 1


def main():
    src, out, only = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), set(sys.argv[3:])
    tally = collections.Counter()
    with out.open('w') as f:
        for name, short in FILES.items():
            doc = json.loads((src / name / 'internalProjection.json').read_text())
            for line in lines(name, short, doc, only, tally):
                f.write(line + '\n')
    for k, v in sorted(tally.items()):
        print(f'{v:5} {k}', file=sys.stderr)


if __name__ == '__main__':
    main()
