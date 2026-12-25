# cinch-slh-dsa

SLH-DSA signature verification (FIPS 205) from a library written in
[Cinch](https://github.com/iand675/cinch) and called from Python or Rust as an ordinary package.
The package carries the compiled library, so calling it needs no Cinch compiler and no OpenSSL.

It verifies and does nothing else. It makes no keys and signs nothing: signing with this library has had no constant-time review, so nothing shows that it keeps a private key from someone who can time it.

## Python

```python
import cinch_slh_dsa

try:
    cinch_slh_dsa.verify("SLH-DSA-SHA2-128s", public_key, message, b"", signature)
except cinch_slh_dsa.CinchError as e:
    ...   # not verified; e.code says why
```

## Rust

```rust
cinch_slh_dsa::verify("SLH-DSA-SHA2-128s", &public_key, &message, b"", &signature)?;
```

The arguments are the parameter set (one of the twelve FIPS 205 names, such as `"SLH-DSA-SHA2-128s"`), the
encoded public key, the message, the context (empty when there is none) and the signature.

**Only a valid signature returns.** Anything else raises `CinchError` (Python) or gives
`Err(Error { code })` (Rust). A valid signature gives `None` in Python and
`Ok(())` in Rust, so there is no answer to test, only the call to make.

## Codes

| code | why it was refused |
| --- | --- |
| 1 | the signature does not verify |
| 2 | there is no parameter set of that name |
| 3 | the public key has the wrong length for the set |
| 4 | the context is over 255 bytes |
| 5 | the signature has the wrong length for the set |

## Limits

**Known fault: a large input can end your process.** Above about 32 kB on a 2 MiB stack, which is what a
Rust thread has, or about 131 kB on 8 MiB, the copy of your bytes runs out of stack. That is a crash, not an
error you can catch. A valid signature of a 192f or 256f set is already over the first limit. Until this is
repaired, call from a thread with a larger stack and refuse longer messages before the call.

The pure interface only: HashSLH-DSA is not offered. One call takes the whole message. The built library is for
Linux on x86-64. It has had no independent security audit.
