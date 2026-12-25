# cinch-slh-dsa

SLH-DSA, the stateless hash-based signature of FIPS 205, in Cinch: all twelve parameter sets
(SHA2 and SHAKE at 128, 192 and 256 bits, small and fast), key generation, signing (hedged and
deterministic) and verification, through the pure interface and the pre-hash one (HashSLH-DSA,
all twelve pre-hash functions), plus the internal functions ACVP tests.

## Status (2026-12-25)

Complete means verification.

- s1. **Built:** key generation, signing and verification for all twelve parameter sets, pure and pre-hash.
- s2. **Tested:** 2,376 of the 2,940 cases in NIST's files at the pinned release, none failed. The other 564 are
  skipped: they are for draft parameter sets that FIPS 205 does not define ("Conformance"). Also round trips
  with a Rust and a Python library; malformed input.
- s3. **Proved:** eight claims about the code ("What is proved, and what is tested").
- s4. **Not reviewed: signing.** Key generation and signing are in the library because the tests and the
  vectors use them. They have had no constant-time review, so nothing shows that their running time is
  independent of the secrets. Do not use them with real keys. They are not exported to Rust or Python.
  That is a stated limit of the port ("Constant time").
- s5. **Slower than its competitors** in every case tried: 1.5 to 4.1 times the time of RustCrypto's
  `slh-dsa` and 1.5 to 3.6 times that of `pqcrypto` ("Speed").
- s6. **Callable from Rust and Python: verification.** 69 of 69 cases pass from each, 57 of them refusals. The wheel
  and the crate are built and tested, not published ("From Rust and Python").
  **Known fault: a large input can end the caller's process.** The bindings' copy of a
  caller's bytes ends the caller's process above about 32 kB on a 2 MiB stack
  (a Rust thread's) and about 131 kB on 8 MiB, measured
  with another export on 2026-12-25. A valid signature of the 192f sets (35,664 bytes) or the 256f sets
  (49,856) is already over the first limit, and so is any large message. Do not release either package
  before the repair.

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
the pin in upstream.json), every test case of the twelve parameter sets FIPS 205 defines, judged by
recomputing: keyGen from the seeds, sigGen to the byte, sigVer to the expected verdict.

```bash
python3 ../cinch-ports/run.py fetch
python3 ../cinch-ports/run.py conformance
python3 ../cinch-ports/run.py conformance -- '^S .*SHAKE-128f '
```

The optional argument selects lines of the flattened vectors (`conformance/acvp.py`:
`K`/`S`/`V`, the set, the test id). All of them take 32 minutes in one process, nearly all of it
signing with the small sets, so run them as shares, each a job with a build folder of its own:

```bash
python3 conformance/split.py 6
```

It exits 0 only when no case failed and the shares add up to every case, and writes the counts to
`conformance/result.json` for the ports' results page. Result on plain Stage 3
dd48b4847 at `--opt 2`, six shares of 396, 2026-12-25, 5.5 to 6.5 minutes each:

| group | cases | failed |
|---|---|---|
| keyGen | 120 | 0 |
| sigVer (FIPS205 and tr1) | 1008 | 0 |
| sigGen, fast sets | 624 | 0 |
| sigGen, small sets | 624 | 0 |

The `-tr1` groups also hold 564 cases, 312 for signing and 252 for verifying, of six "-24" sets, three
SHA-2 and three SHAKE, of a later draft (SP 800-230 candidates). FIPS 205 does not define those sets, and neither
this port nor the `slh-dsa` crate has them, so `acvp.py` leaves them out, and
`conformance/result.json` records them as skipped: 2,376 of NIST's 2,940 cases run, and all 2,376 pass.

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
`docs/gaps.md`, g10), so pre-hash round trips are with pqcrypto alone.

```bash
python3 ../cinch-ports/run.py crosscheck
```

## From Rust and Python

`cinch-slh-dsa.cinch` exports one function, `verify`, for the crate and the wheel the kit's `package`
step builds from `package.toml` (cinch-ports' README, m11). Each was installed offline, with no Cinch
compiler present, and gave the right answer to all 69 cases below, leaking nothing (2026-12-25, Linux
on x86-64; `conformance/routes/result.json`). Neither is published:

```python
import cinch_slh_dsa
cinch_slh_dsa.verify("SLH-DSA-SHA2-128s", public_key, message, b"", signature)   # raises unless it verifies
```

```rust
cinch_slh_dsa::verify("SLH-DSA-SHA2-128s", &public_key, &message, b"", &signature)?;
```

Only a valid signature returns. Anything else is a `CinchError` or an `Err` whose `code` says which
of two things happened: 1, the signature does not verify; 2 to 5, an input is malformed (the set's
name, the key's length, the context's length, the signature's length). A valid signature gives
`None` in Python and `Ok(())` in Rust: there is no answer to test, only the call to make.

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

`compare` times key generation, signing and verification of six parameter sets, all in one process, against
RustCrypto's `slh-dsa` crate and PyPI's `pqcrypto`. A verification case is ten verifications. It follows the kit's reviewed
method (cinch-ports' portbench/README.md, "Integrity"): ten launches, a warm-up round in each, and the CPU's
time beside the wall's. The figures are from an otherwise idle machine.

This port is slower than both in every case. With the SHA-2 sets it takes 3.7 to 4.1 times as long as
`slh-dsa` and 2.9 to 3.6 times as long as `pqcrypto`; with the SHAKE sets, 1.5 to 1.6 times as long as either.

`count` needs no quiet machine: it counts the instructions of one call of each operation in each
library under callgrind, for the two 128f sets. A count is not a time. Callgrind has no SHA-NI, so on
the SHA2 set it counts the libraries' portable SHA-256 and not the code a current processor runs.

<!-- portbench:begin -->
<!-- DO NOT CHANGE - Autogenerated by portbench render.py. Edit the records in bench/results/ (by a bench run) instead. -->

2026-12-25 on chatg: chatg, 12 cores (Intel(R) Core(TM) Ultra X7 358H, microcode 0x11a), a KVM guest on girdwood, kernel 7.0.0-56-generic, load 0.5, 1.2, 2.6 at the start; Cinch Stage 3 at upstream `dd48b4847` (2026-12-24), unpatched; `--opt 2`, LTO thin. Milliseconds, the median of 10 launches' medians, each over 10 rounds after a warm-up; the chart shows every round and each median's 95% interval. Every implementation gave the same answer. The full report, with every run so far: [bench/report/](bench/report/README.md).

![cinch-slh-dsa against slh-dsa-rs: from 1.5x slower (keygen/SHAKE-128f) to 4.1x slower (verify/SHA2-128s) (time per call, lower is faster): make keys, sign and verify with SLH-DSA (FIPS 205), a 1 KiB message · slh-dsa/compare/2026-12-25T1013-chatg](bench/report/2026-12-25T1013-chatg.svg)

Each round is a faint dot and each median a large one with its 95% interval; the axis is logarithmic.

**make keys, sign and verify with SLH-DSA (FIPS 205), a 1 KiB message, `slh-dsa/compare/2026-12-25T1013-chatg`: time per call in milliseconds, and Cinch's time over each other's.** Cinch is faster than slh-dsa-rs in 0 of 18 cases and slower in 18; faster than pqcrypto-py in 0 of 18 cases and slower in 18. A time is the median of 10 launches' medians, each over 10 rounds; a ratio is each launch's median of its rounds paired, then the median over launches, and below 1 Cinch is faster.

| case: what it times | cinch-slh-dsa, ms per call | slh-dsa-rs, ms per call | Cinch / slh-dsa-rs, time ratio, below 1 = Cinch faster | pqcrypto-py, ms per call | Cinch / pqcrypto-py, time ratio, below 1 = Cinch faster |
|---|---|---|---|---|---|
| make one key pair (SHA-2, 128-bit, small signatures) (keygen/SHA2-128s) | 53.2 | 13.4 | 3.96 | 14.9 | 3.59 |
| sign a 1 KiB message once (SHA-2, 128-bit, small signatures) (sign/SHA2-128s) | 414 | 102 | 4.07 | 120 | 3.44 |
| verify one signature of a 1 KiB message 10 times (SHA-2, 128-bit, small signatures) (verify/SHA2-128s) | 4.38 | 1.07 | 4.09 | 1.23 | 3.58 |
| make one key pair (SHA-2, 128-bit, fast signing) (keygen/SHA2-128f) | 0.808 | 0.216 | 3.74 | 0.239 | 3.37 |
| sign a 1 KiB message once (SHA-2, 128-bit, fast signing) (sign/SHA2-128f) | 19.8 | 4.92 | 4.00 | 5.52 | 3.59 |
| verify one signature of a 1 KiB message 10 times (SHA-2, 128-bit, fast signing) (verify/SHA2-128f) | 12.8 | 3.19 | 4.01 | 3.53 | 3.62 |
| make one key pair (SHA-2, 256-bit, small signatures) (keygen/SHA2-256s) | 52.0 | 14.1 | 3.71 | 16.0 | 3.27 |
| sign a 1 KiB message once (SHA-2, 256-bit, small signatures) (sign/SHA2-256s) | 788 | 199 | 3.98 | 272 | 2.92 |
| verify one signature of a 1 KiB message 10 times (SHA-2, 256-bit, small signatures) (verify/SHA2-256s) | 10.6 | 2.87 | 3.68 | 3.59 | 2.96 |
| make one key pair (SHAKE, 128-bit, small signatures) (keygen/SHAKE-128s) | 102 | 65.8 | 1.55 | 66.2 | 1.54 |
| sign a 1 KiB message once (SHAKE, 128-bit, small signatures) (sign/SHAKE-128s) | 778 | 500 | 1.56 | 501 | 1.56 |
| verify one signature of a 1 KiB message 10 times (SHAKE, 128-bit, small signatures) (verify/SHAKE-128s) | 7.67 | 4.81 | 1.59 | 4.72 | 1.62 |
| make one key pair (SHAKE, 128-bit, fast signing) (keygen/SHAKE-128f) | 1.58 | 1.06 | 1.48 | 1.05 | 1.51 |
| sign a 1 KiB message once (SHAKE, 128-bit, fast signing) (sign/SHAKE-128f) | 37.6 | 24.2 | 1.55 | 24.1 | 1.56 |
| verify one signature of a 1 KiB message 10 times (SHAKE, 128-bit, fast signing) (verify/SHAKE-128f) | 22.0 | 13.8 | 1.59 | 13.8 | 1.59 |
| make one key pair (SHAKE, 256-bit, small signatures) (keygen/SHAKE-256s) | 98.1 | 63.9 | 1.54 | 63.2 | 1.55 |
| sign a 1 KiB message once (SHAKE, 256-bit, small signatures) (sign/SHAKE-256s) | 1201 | 778 | 1.55 | 756 | 1.59 |
| verify one signature of a 1 KiB message 10 times (SHAKE, 256-bit, small signatures) (verify/SHAKE-256s) | 16.4 | 10.3 | 1.58 | 10.2 | 1.59 |

Every difference is significant at p < 0.05 (Wilcoxon's signed-rank test on the paired ratios, and the 95% interval lies beyond 1 by more than 5%, the spread between separate runs).
<!-- portbench:end -->

## What is proved, and what is tested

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
CINCH_PORTS_STAGE3=plain@dd48b48474aad47897522d8d913bd199ddaefb62 python3 ../cinch-ports/run.py prove
```

## Constant time

Verification handles no secrets, so it needs no such review. Key generation and signing do, and have
had none; they stay in the library for testing and are not exported.

## Working here

Every step runs through the port kit's driver (cinch-ports, `run.py`), which hands it to the runner
`CINCH_PORTS_RUNNER` names; cinch-ports' README says what a runner is. Each command here also takes
`--target MACHINE`, a machine that runner knows.

```bash
export CINCH_PORTS_RUNNER=path/to/portrunner.py
python3 ../cinch-ports/run.py --list
python3 ../cinch-ports/run.py check
python3 ../cinch-ports/run.py test
python3 ../cinch-ports/run.py stage3
```

`check` type-checks every module; `test` runs the suite on the seed compiler and `stage3` on
the Stage 3 build (156 checks each: Table 2's sizes for all twelve sets and 30 refusal and
round-trip checks on four). `fetch` downloads the vectors, the crate and the wheel into the
runner's `PORT_SRC`, and `lock` brings back the lockfile it resolved. `compare` is a timing step, for a timing machine inside a window only (`compare -- quick`
is its two-round trial, which writes no record); `count` counts instructions ("Speed");
`entry` builds an entry as `compare` does and runs it bare.

`watch.py . --check` (cinch-ports) checks upstream.json's pins.

## Choices

- d1. **The Rust library compared with** is RustCrypto's `slh-dsa` 0.2.0: final FIPS 205, the pure interface with
  a context, and the internal key generation and signing. It offers no pre-hash call the route can make.
- d2. **The Python one** is `pqcrypto` 1.0.0: all twelve sets, pure and pre-hash, in a binary wheel, and
  independent of RustCrypto's code. It signs hedged only and takes no seed. Passed over:
  pyca/cryptography (no SLH-DSA), liboqs-python (no wheel), PySPX (an earlier SPHINCS+) and the
  pure-Python `SLH-DSA` (LGPL-3.0, and it would time the interpreter).
- d3. **The hashes are the standard library's.** It has SHA-2, HMAC and SHAKE; only MGF1 is written here,
  in `slh-dsa/hash.cinch`. It has no SLH-DSA of its own.

## Friction met

Numbers are items of the Cinch Patch Series' friction log (cinch-patch-series, `friction.md`).

- f1. **37:** a name with a digit after a hyphen (`kg-sha2-128f`) is refused only as "the parser cannot model
  this declaration". `bench/rust.cinch` and `bench/python.cinch` name the sets `s128` and `f128`.
- f2. **48:** a `Held` bound from a program's own function was refused with "polymorphic or aggregate let
  needs runtime lowering" unless the program also called the route's `py-item`. `compare.cinch` calls it.
- f3. **93:** `export module slh-dsa/params` in `slh-dsa/dsa` re-exports only the names `dsa` itself imports, so a
  caller imports the parameter sets from `slh-dsa/params`.
- f4. A limit of the bindings rather than of Cinch: the crates route cannot lend a slice of slices
  (cinch-bindings, `docs/gaps.md`, g10), so the crate's `slh_sign_internal` cannot be called.

## Layout

| Path | What |
| --- | --- |
| `slh-dsa/` | The library: `params` (the twelve sets), `address` (ADRS, full and compressed), `hash` (F, H, T, PRF, PRF_msg, H_msg for both families), `trees` (WOTS+, XMSS, the hypertree, FORS), `dsa` (the API), `util` |
| `tests/`, `main.cinch` | The suite: sizes and refusals |
| `conformance/`, `conformance.cinch` | ACVP's vectors flattened (`acvp.py`) and judged (`run.cinch`) |
| `cinch-slh-dsa.cinch`, `package.toml`, `docs/package-readme.md`, `conformance/routes.py`, `conformance/routes/` | What Rust and Python call, the packages' metadata and the page their users read, and the cases with the script that makes them |
| `crosscheck.cinch` | The round trip with the crate and pqcrypto |
| `compare.cinch`, `bench/` | The comparison, its driver `compare.py`, `record.py` and `clocks/` (portbench's), the routes' declarations (`rust.cinch`, `python.cinch`), `results/` and `report/` |
| `crates/` | The crates route's manifest and lockfile: configuration only |
| `steps/`, `port.json` | The kit's steps |
| `upstream.json`, `upstream-ledger.json` | The pins: ACVP-Server, the crate, pqcrypto; and what each has changed since, with what was decided |
| `scratch/` | A run's leavings, ignored by git |

## Licence

Apache-2.0 (LICENSE, NOTICE). The library is written from FIPS 205, not translated from
another implementation. Nothing upstream is vendored: the vectors, the crate and the wheel are
fetched at their pins on the VM.

## Feature coverage

<!-- coverage:begin -->
Counted by function, against the Rust crate slh-dsa 0.2.0, and PyPI's pqcrypto 1.0.0 where it has more: 39 public functions, of which 38 are planned here.

| | of all functions | of the planned ones |
|---|---|---|
| Code | 53% (21 of 39) | 55% (21 of 38) |
| Tests | 48% (19 of 39) | 50% (19 of 38) |
| Proved in bounds | 51% (20 of 39) | 52% (20 of 38) |
| Proved never to trap | 51% (20 of 39) | 52% (20 of 38) |
| Proved to end | 51% (20 of 39) | 52% (20 of 38) |
| Proved right | 0% (0 of 39) | 0% (0 of 38) |

Code: we have it, for a program in Cinch; what Rust and Python can call is said elsewhere on this page. Tests: its answers were compared with the reference or an official test set. The three proofs of safety are counted apart: in bounds (every read and write by index stays inside its buffer), never to trap, and always to end. All three hold of 51% (20 of 39), which is the one figure the results page gives. Proved right: that it gives the right answer is proved. A function with no read by index, or nothing that can trap, is ticked only where a claim covers it, and a type or a constant has nothing to prove and is not. Computed from the committed list and results, never typed in.

**Not written yet:** `ParameterSet::ALGORITHM_OID, and the algorithm identifiers of keys and signatures`, `SigningKey: MultipartSigner`, `SigningKey: RandomizedMultipartSigner`, `SigningKey: from PKCS#8`, `SigningKey: to PKCS#8`, `SigningKey: equality`, `SigningKey: cleared from memory when dropped`, `VerifyingKey: MultipartVerifier`, `VerifyingKey: from SubjectPublicKeyInfo`, `VerifyingKey: to SubjectPublicKeyInfo`, `VerifyingKey: equality`, `VerifyingKey: Hash`, `Signature: to a DER bit string`, `Signature: equality`, `Signature: Hash`.

**Partly written, and counted as not written:**

- `SigningKey::new`: the caller draws the random bytes and passes them; no function here draws them
- `SigningKey: RandomizedSigner`: the caller draws the random bytes and passes them; no function here draws them

**Left out on purpose:**

- `Debug text of every type`: text for Rust's own debugging, which shows nothing of a key
<!-- coverage:end -->
