# cinch-slh-dsa

SLH-DSA, the stateless hash-based signature of FIPS 205, in Cinch: all twelve parameter sets
(SHA2 and SHAKE at 128, 192 and 256 bits, small and fast), key generation, signing (hedged and
deterministic) and verification, through the pure interface and the pre-hash one (HashSLH-DSA,
all twelve pre-hash functions), plus the internal functions ACVP tests.

**Use it for verification. Signing is for testing only**, a limit of this port: it has had no
constant-time review ("Constant time"), so nothing shows that the secret paths run in time
independent of the secrets on the machine code the compiler emits.

## Parked (2026-12-23)

Pehr chose ML-DSA alone, with its dependencies, as the post-quantum half of hybrid signing of
Cinch port evidence, so this port stops here. What is done: the library, every ACVP vector, the
suite and the round trip (below). What is not: the speed comparison and the constant-time
review. A resumed port starts from this section.

**State at parking.**

- c1. Done and committed: the library (all twelve sets, pure and pre-hash), ACVP conformance
  2376/2376, the suite (140 checks, seed and Stage 3) and the round trip with the crate and
  pqcrypto (180/180), all on chatg.
- c2. Written but never run: `compare.cinch`, `bench/compare.py`, `bench/record.py` (portbench's
  record.py at private-runner 8570064), `steps/compare.sh` and `steps/entry.sh`. No timing was
  taken and no record exists.
- c3. Stage 3 refused compare.cinch with "polymorphic or aggregate let needs runtime lowering"
  (compiler/cinch/runtime-ir/expr.cinch) on a do-bind of a `Held`, such as
  `rk <- with-bytes a (\x -> ... rs-keygen p x y z)`. The same function compiles in an entry
  that also calls `route/py`'s `py-item`, and fails in one that does not: crosscheck.cinch
  with its Python checks removed fails on its own Rust helpers. compare.cinch now calls
  `py-item` (pqcrypto's keygen pair) and was being rebuilt when the port was parked, so it is
  unknown whether that is enough. This is a compiler or routes bug to report, not a fix.
- c4. The constant-time review (s5) is outside what this port covers, so signing is for testing only.

**The s1 findings** (the Cinch stdlib at e5cec2255, read 2026-12-23):

- a1. The stdlib has no SLH-DSA (nor SPHINCS+).
- a2. SHA-2 is there: `text/sha256` (SHA-224 and 256, persistent states, save and load,
  `sha256/sum-after-block`, SHA-NI and ARM paths) and `text/sha512` (384, 512, 512/224,
  512/256). `crypto/hmac` has HMAC-SHA-256 and HMAC-SHA-512. MGF1 is not there; it is a few
  lines in `slh-dsa/hash.cinch`.
- a3. SHA-3 and SHAKE are there: `text/sha3` has SHA3-224 to 512, SHAKE128 and 256, cSHAKE,
  sponge states with `shake-read`, and batched SHAKE (x2, x4, x8). Nobody needs to port Keccak.
- a4. ML-DSA (FIPS 204) is already in the stdlib as `crypto/ml-dsa.cinch`.
- a5. Every pre-hash function HashSLH-DSA names is in the stdlib.

**Pins and choices** (upstream.json holds them):

- d1. Rust: RustCrypto's `slh-dsa` 0.2.0 (tag `slh-dsa/v0.2.0`, 69d25bc5, Apache-2.0 OR MIT),
  final FIPS 205, pure interface with context plus `slh_keygen_internal` and
  `slh_sign_internal`; no pre-hash API. Each set is a generic type, so each needs its own
  route declaration (`bench/rust.cinch`, 84).
- d2. Python: `pqcrypto` 1.0.0 (Apache-2.0): all twelve sets, pure and pre-hash with context,
  a binary wheel, an implementation independent of RustCrypto's. It signs hedged only and
  takes no seed. Passed over: pyca/cryptography (no SLH-DSA), liboqs-python (no wheel), PySPX
  (round-3 SPHINCS+), the pure-Python `SLH-DSA` (LGPL-3.0, times the interpreter).
- d3. Conformance: ACVP-Server tag v1.1.0.44 (c719d09b, not subject to copyright in the US),
  `gen-val/json-files/SLH-DSA-{keyGen,sigGen,sigVer}-FIPS205` and the `-FIPS205-tr1`
  revisions, fetched at the pin (sigGen alone is 33 MB). There is no keyGen tr1 at that tag.

**Friction found** (sent to the Cinch hub): upstream.json cannot pin a standard with no
repository (FIPS 205); chatg has only the pinned seed, not the patched one; identifiers whose
segment starts with a digit (`kg-sha2-128f`) are refused only as "the parser cannot model
this declaration"; the crate's `&[&[u8]]` parameter has no route type; and c3 above.

## What works

- a1. Every ACVP vector for FIPS 205 at the pinned ACVP-Server release passes: keyGen, sigGen
  and sigVer, internal, pure and pre-hash, 2376 test cases, 0 failures ("Conformance").
- a2. Signatures round-trip with RustCrypto's `slh-dsa` crate and PyPI's `pqcrypto`, in both
  directions, on all twelve sets ("Round trip").
- a3. Malformed input is refused rather than misread: keys, seeds, randomness and signatures of
  the wrong length, contexts over 255 bytes, and a signature with any part changed (the suite,
  `tests/`).

## API

`slh-dsa/dsa.cinch` (import `slh-dsa/dsa`; the sets are in `slh-dsa/params`):

| function | what |
|---|---|
| `slh-keygen p seeds` | a key pair from 3n bytes of seed (SK.seed, SK.prf, PK.seed) |
| `slh-keygen-internal p sk-seed sk-prf pk-seed` | FIPS 205 Algorithm 18 |
| `slh-private-key p bytes`, `slh-public-key p bytes` | a key from its bytes, its length checked |
| `slh-public-key-of sk`, `slh-private-key-bytes`, `slh-public-key-bytes` | |
| `slh-sign sk msg ctx (Some rnd)` | hedged signing (Algorithm 22), `rnd` n fresh random bytes |
| `slh-sign-deterministic sk msg ctx` | deterministic signing (opt_rand = PK.seed) |
| `slh-verify pk msg ctx sig` | Algorithm 24 |
| `hash-slh-sign`, `hash-slh-sign-deterministic`, `hash-slh-verify` | HashSLH-DSA (Algorithms 23 and 25), the pre-hash an `SlhPreHash` |
| `slh-sign-internal`, `slh-verify-internal` | Algorithms 19 and 20, for ACVP |

Errors are an `SlhError` (`slh-error-message` gives its text). Verification answers a `Bool` and
never fails: a key, context or signature of the wrong shape simply does not verify.

The hashes are the standard library's (`text/sha256`, `text/sha512`, `crypto/hmac`,
`text/sha3`); SHA-2's PK.seed block is absorbed once per key and the state reused.

## Conformance

NIST's ACVP vectors for SLH-DSA (ACVP-Server `gen-val/json-files`, the five FIPS 205 groups at
the pin in upstream.json), every test case in them, judged by recomputing: keyGen from the
seeds, sigGen to the byte, sigVer to the expected verdict.

```bash
python3 ../cinch-ports/run.py fetch --target girdwood
python3 ../cinch-ports/run.py conformance --target girdwood
python3 ../cinch-ports/run.py conformance --target girdwood -- '^S .*SHAKE-128f '
```

The optional argument selects lines of the flattened vectors (`conformance/acvp.py`:
`K`/`S`/`V`, the set, the test id). All of them take 32 minutes in one process, nearly all of it
signing with the small sets, so run them as shares, each a job with a build folder of its own:

```bash
CINCH_NEED='pr 1 2G 15' python3 conformance/split.py 6 -- --target barrow
```

It exits 0 only when no case failed and the shares add up to every case. Result on plain Stage 3
dd48b4847 at `--opt 2`, six shares of 396 on cinchb and cincha, 2026-12-24, 5 to 6 minutes each:

| group | cases | failed |
|---|---|---|
| keyGen | 120 | 0 |
| sigVer (FIPS205 and tr1) | 1008 | 0 |
| sigGen, fast sets | 624 | 0 |
| sigGen, small sets | 624 | 0 |

The `-tr1` groups also hold the six SHAKE-only "-24" sets of a later draft (SP 800-230
candidates, not in FIPS 205); `acvp.py` leaves them out and counts what it left out on stderr.

## Round trip

`crosscheck.cinch` calls the crate and pqcrypto in the same process, through cinch-bindings'
routes, and checks for every set (15 checks a set, 180 in all, 0 failed):

- b1. the crate makes the same keys from the same seeds;
- b2. the crate's deterministic and hedged signatures equal this library's byte for byte;
- b3. this library's signatures verify in the crate and in pqcrypto, and theirs here;
- b4. a signature with one bit changed verifies nowhere;
- b5. pqcrypto's HashSLH-DSA signatures (SHA2-256) verify here and ours there, and ours are
  refused as pure signatures.

pqcrypto signs hedged only and takes no seed for keys, so its keys and signatures are compared
by verification, not by bytes. The crate offers no pre-hash call this route can make (its
`slh_sign_internal` takes `&[&[u8]]`, which the route cannot pass yet; cinch-bindings
`docs/gaps.md`), so pre-hash round trips are with pqcrypto alone.

```bash
python3 ../cinch-ports/run.py crosscheck --target girdwood
```

## From Rust and Python

**Written and not yet run**: no crate or wheel has been built from it. `cinch-slh-dsa.cinch` exports
one function, `verify`, for the crate and the wheel the kit's `package` step builds from `package.toml`
(cinch-ports' README, m11):

```python
import cinch_slh_dsa
cinch_slh_dsa.verify("SLH-DSA-SHA2-128s", public_key, message, b"", signature)   # raises unless it verifies
```

```rust
cinch_slh_dsa::verify("SLH-DSA-SHA2-128s", &public_key, &message, b"", &signature)?;
```

Only a valid signature returns. Anything else is a `CinchError` or an `Err` whose `code` says which
of two things happened: 1, the signature does not verify; 2 to 5, an input is malformed (the set's
name, the key's length, the context's length, the signature's length). A valid signature's result
is empty bytes, which Python counts as false, so call it and do not test what it returns.

There is no export that makes a key or signs: signing has had no constant-time review, a limit of this port, so it is for testing only. HashSLH-DSA is in the library and not exported yet.

`conformance/routes/` holds 69 cases for the kit's `exports` step, made by `conformance/routes.py`: a
valid signature for each of the twelve sets from NIST's ACVP vectors, and 57 to refuse. Those are
ACVP's altered signatures and messages, inputs of the wrong length, keys and signatures of all
zeros or all ones, and bytes moved between the context and the message.
OpenSSL 3.5.5 accepts and refuses the same ones (2026-12-25).

| What is wrong | Code |
| --- | --- |
| the parameter set's name is unknown, of any length | 2 |
| the public key's length is not the set's | 3 |
| the context is over 255 bytes | 4 |
| the signature's length is not the set's | 5 |
| every length is right and the signature does not verify, whatever its bytes | 1 |

Where several of 2 to 5 hold, the lowest is given. Each input is copied before any is used, so two
arguments that are the same memory, or overlap, change nothing; that is by reading
(cinch-bindings' `route/lent`), and no case tests it.

## Speed

Not measured: the port was parked first ("Parked", c2 and c3).

<!-- portbench:begin -->
<!-- portbench:end -->

## Proofs

`port.json`'s `proofs` states each claim, what it leaves out and what is only tested; `proofs/`
holds the check programs, `proofs/false/` the programs that must be refused, `proofs/spec/` a
specification transcribed from FIPS 205 that imports nothing of the port, and `proofs/result.json`
the last run. Three things to know before relying on them:

- a1. Bounds and termination are proved of the port's own modules. The standard library's hashes
  are outside both, and its SHA-3 is hand-written assembly that nothing proves.
- a2. Equality with the standard is proved for the address alone. The rest of the port, and the
  specification's own verifier, are tested on ACVP's vectors (`conformance`, step `spec-kat`).
- a3. No claim covers secrets: constant time is not reviewed, and the seeds and signing randomness
  are the caller's to draw. A signature is only as good as they are.

`environment` in `port.json` lists what the proofs rest on and what the program can touch. To run:

```bash
CINCH_PORTS_STAGE3=plain@dd48b48474aad47897522d8d913bd199ddaefb62 CINCH_NEED='pr 1 2G 60' python3 ../cinch-ports/run.py prove --target barrow
```

## Constant time

Not reviewed, a limit of this port ("Parked", c4).

## Working here

Cinch runs only on the VMs, through the port kit's driver and private-runner's runner, never on
the workstation:

```bash
export CINCH_PORTS_RUNNER=~/private-runner/infra/portrunner.py
python3 ../cinch-ports/run.py --list
python3 ../cinch-ports/run.py check --target girdwood
python3 ../cinch-ports/run.py test --target girdwood
python3 ../cinch-ports/run.py stage3 --target girdwood
```

`check` type-checks every module; `test` runs the suite on the seed compiler and `stage3` on
the Stage 3 build (156 checks each: Table 2's sizes for all twelve sets and 30 refusal and
round-trip checks on four). `fetch` downloads the vectors, the crate and the wheel into the
runner's `PORT_SRC`, and `lock` brings back the lockfile it resolved. `compare` (written, never run) is a timing step, for a timing machine inside a window only;
`entry` builds an entry as `compare` does and runs it bare.

`watch.py . --check` (cinch-ports) checks upstream.json's pins.

## Layout

| Path | What |
| --- | --- |
| `slh-dsa/` | The library: `params` (the twelve sets), `address` (ADRS, full and compressed), `hash` (F, H, T, PRF, PRF_msg, H_msg for both families), `trees` (WOTS+, XMSS, the hypertree, FORS), `dsa` (the API), `util` |
| `tests/`, `main.cinch` | The suite: sizes and refusals |
| `conformance/`, `conformance.cinch` | ACVP's vectors flattened (`acvp.py`) and judged (`run.cinch`) |
| `cinch-slh-dsa.cinch`, `package.toml`, `docs/package-readme.md`, `conformance/routes.py`, `conformance/routes/` | What Rust and Python call, the packages' metadata and the page their users read, and the cases with the script that makes them |
| `crosscheck.cinch` | The round trip with the crate and pqcrypto |
| `compare.cinch`, `bench/` | The comparison, its driver `compare.py`, `record.py` (portbench's), the routes' declarations (`rust.cinch`, `python.cinch`), `results/` and `report/` |
| `crates/` | The crates route's manifest and lockfile: configuration only |
| `steps/`, `port.json` | The kit's steps |
| `upstream.json` | The pins: ACVP-Server, the crate, pqcrypto |
| `scratch/` | A run's leavings, ignored by git |

## Licence

Apache-2.0 (LICENSE, NOTICE). The library is written from FIPS 205, not translated from
another implementation. Nothing upstream is vendored: the vectors, the crate and the wheel are
fetched at their pins on the VM.
