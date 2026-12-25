"""The route cases of cinch-slh-dsa.cinch, made from NIST's ACVP vectors (cinch-ports' docs/callable.md, a3).

    python3 -I conformance/routes.py ACVP_DIR conformance/routes

ACVP_DIR holds the SLH-DSA-sigVer folders steps/fetch.sh downloads at the pin (upstream.json), each
with its internalProjection.json. This replaces the case directory: cases.json, and the byte
strings the cases name, one file each and each written once. The porting kit's exports step runs
the cases from Rust and Python alike.

A case calls `verify` with the bytes of the five files in `inputs`, in order: parameter set,
public key, message, context, signature. It must succeed with an empty result (`output_len` 0)
or be refused with `error`, the code cinch-slh-dsa.cinch documents. `from` is the ACVP test it is, or is
made from by the one change its name says.
"""
import hashlib
import json
import pathlib
import shutil
import sys

FOLDERS = ('SLH-DSA-sigVer-FIPS205', 'SLH-DSA-sigVer-FIPS205-tr1')
SETS = tuple(f'SLH-DSA-{f}-{n}{t}' for f in ('SHA2', 'SHAKE') for n in (128, 192, 256) for t in 'sf')
# The sets whose altered ACVP tests are taken: the shortest signatures, one set for each hash.
ALTERED = ('SLH-DSA-SHA2-128s', 'SLH-DSA-SHAKE-128s')
# The malformed inputs are BASE's, with OTHER's key and signature.
BASE, OTHER = 'SLH-DSA-SHA2-128s', 'SLH-DSA-SHA2-192s'
NOT_VERIFIED, NO_SET, BAD_KEY, BAD_CONTEXT, BAD_SIGNATURE = 1, 2, 3, 4, 5
FIELDS = ('set', 'key', 'message', 'context', 'signature')


def vectors(acvp):
    """The pure interface's tests as (set, reason) -> the one with the shortest message."""
    best = {}
    for folder in FOLDERS:
        doc = json.loads((acvp / folder / 'internalProjection.json').read_text())
        for g in doc['testGroups']:
            if g['parameterSet'] not in SETS or (g.get('signatureInterface'), g.get('preHash')) != ('external', 'pure'):
                continue
            for t in g['tests']:
                reason = 'valid' if t['testPassed'] else t['reason']
                v = [g['parameterSet'].encode(), *(bytes.fromhex(t.get(k) or '') for k in ('pk', 'message', 'context', 'signature'))]
                key = (g['parameterSet'], reason)
                if key not in best or len(v[2]) < len(best[key][1][2]):
                    best[key] = (f"{folder} tcId {t['tcId']}", v)
    return best


def flipped(b, i):
    return b[:i] + bytes([b[i] ^ 1]) + b[i + 1:]


def cases(best):
    """Each case as (name, from, the five byte strings, the code or None)."""
    for s in SETS:
        source, v = best[s, 'valid']
        yield f'{s} valid', source, v, None
        yield f'{s} message with a byte added', source, [*v[:2], v[2] + b'\0', *v[3:]], NOT_VERIFIED
    for (s, reason), (source, v) in sorted(best.items()):
        if reason != 'valid' and s in ALTERED:
            yield f'{s} {reason}', source, v, BAD_SIGNATURE if 'too' in reason else NOT_VERIFIED
    source, (name, key, msg, ctx, sig) = best[BASE, 'valid']
    other = best[OTHER, 'valid'][1]
    for what, v, code in (
            ('signature, first byte altered', [name, key, msg, ctx, flipped(sig, 0)], NOT_VERIFIED),
            ('signature, last byte altered', [name, key, msg, ctx, flipped(sig, len(sig) - 1)], NOT_VERIFIED),
            ('public key, last byte altered', [name, flipped(key, len(key) - 1), msg, ctx, sig], NOT_VERIFIED),
            ('empty message', [name, key, b'', ctx, sig], NOT_VERIFIED),
            ('context of 255 bytes', [name, key, msg, bytes(255), sig], NOT_VERIFIED),
            ('context of 256 bytes', [name, key, msg, bytes(256), sig], BAD_CONTEXT),
            ('empty set name', [b'', key, msg, ctx, sig], NO_SET),
            ('set name in lower case', [name.lower(), key, msg, ctx, sig], NO_SET),
            ('set name not UTF-8', [name + b'\xff', key, msg, ctx, sig], NO_SET),
            ('public key empty', [name, b'', msg, ctx, sig], BAD_KEY),
            ('public key one byte short', [name, key[:-1], msg, ctx, sig], BAD_KEY),
            ('public key one byte long', [name, key + b'\0', msg, ctx, sig], BAD_KEY),
            (f'public key of {OTHER}', [name, other[1], msg, ctx, sig], BAD_KEY),
            ('signature empty', [name, key, msg, ctx, b''], BAD_SIGNATURE),
            ('signature one byte short', [name, key, msg, ctx, sig[:-1]], BAD_SIGNATURE),
            ('signature one byte long', [name, key, msg, ctx, sig + b'\0'], BAD_SIGNATURE),
            (f'signature of {OTHER}', [name, key, msg, ctx, other[4]], BAD_SIGNATURE),
            ('every input empty', [b''] * 5, NO_SET)):
        yield f'{BASE} {what}', source, v, code


def main():
    acvp, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    listed = []
    for name, source, values, code in cases(vectors(acvp)):
        inputs = []
        for field, value in zip(FIELDS, values, strict=True):
            file = f'{field}-{hashlib.sha256(value).hexdigest()[:12]}.bin' if value else 'empty.bin'
            (out / file).write_bytes(value)
            inputs.append(file)
        answer = {'error': code} if code else {'output_len': 0, 'output_sha256': hashlib.sha256(b'').hexdigest()}
        listed.append({'name': name.replace(' - ', ' ').replace(',', '').replace(' ', '-'), 'export': 'verify', 'inputs': inputs, 'args': [], **answer, 'from': source})
    if len({c['name'] for c in listed}) != len(listed):
        sys.exit('two cases of one name')
    doc = {'_': 'DO NOT CHANGE - Autogenerated by conformance/routes.py. Edit it instead; its header says what a case holds.',
           'cases': listed}
    (out / 'cases.json').write_text(json.dumps(doc, indent=1) + '\n')
    print(f'{len(listed)} cases, {sum(f.stat().st_size for f in out.iterdir())} bytes in {len(list(out.iterdir()))} files')


if __name__ == '__main__':
    main()
