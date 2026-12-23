# Round trips with RustCrypto's slh-dsa and PyPI's pqcrypto (README, "Conformance"): Stage 3
# builds crosscheck.cinch at --opt 2 with the crates and pypi routes, the crate from
# crates/Cargo.toml and pqcrypto from the wheel the fetch step downloaded, unpacked into
# PORT_CACHE/py for the embedded CPython (port.json, step "crosscheck").
set -eo pipefail
. steps/python-path.sh
CINCH_SHARED_CACHE="$CINCH_STAGE3_CACHE" "$CINCH_PROJECT" --stage "$CINCH_STAGE3" --root . \
  --out "$PORT_CACHE/programs" --opt 2 --route imports --crates crates crosscheck.cinch 2>&1 | tail -8
"$PORT_CACHE/programs/crosscheck"
