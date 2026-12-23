# Download what the port reads at its pins, running none of it (port.json, step "fetch", in
# the fetch sandbox):
#   a1. ACVP's SLH-DSA vectors at the commit upstream.json pins, one internalProjection.json
#       per test group (prompts and answers together; keyGen has no tr1 revision at the
#       pin), into $PORT_SRC/acvp/<commit>/<group>/, about 140 MB, once per pin;
#   a2. the crates crates/Cargo.lock names, resolving the lockfile first when the tree has
#       none (kept in $PORT_SRC/Cargo.lock for the `lock` step to bring back);
#   a3. pqcrypto's wheel at the version upstream.json pins, as a binary, into $PORT_SRC/wheels.
set -eo pipefail
pin() { python3 -I -c 'import json,sys; print(json.load(open("upstream.json"))["upstreams"][sys.argv[1]][sys.argv[2]])' "$1" "$2"; }
commit=$(pin acvp-server commit)
base="https://raw.githubusercontent.com/usnistgov/ACVP-Server/$commit/gen-val/json-files"
for g in SLH-DSA-keyGen-FIPS205 SLH-DSA-sigGen-FIPS205 SLH-DSA-sigVer-FIPS205 \
         SLH-DSA-sigGen-FIPS205-tr1 SLH-DSA-sigVer-FIPS205-tr1; do
  d="$PORT_SRC/acvp/$commit/$g"; mkdir -p "$d"
  [ -s "$d/internalProjection.json" ] || curl -fsSL --retry 3 -o "$d/internalProjection.json.part" "$base/$g/internalProjection.json"
  if [ -s "$d/internalProjection.json.part" ]; then mv "$d/internalProjection.json.part" "$d/internalProjection.json"; fi
  echo "$g $(stat -c %s "$d/internalProjection.json") bytes"
done
if [ ! -s crates/Cargo.lock ]; then
  cargo generate-lockfile --quiet --manifest-path crates/Cargo.toml
  cp crates/Cargo.lock "$PORT_SRC/Cargo.lock"
  echo "crates/Cargo.lock resolved; the lock step brings it back"
fi
cargo fetch --locked --quiet --manifest-path crates/Cargo.toml
version=$(pin pqcrypto tag); version=${version#v}
mkdir -p "$PORT_SRC/wheels"
ls "$PORT_SRC/wheels"/pqcrypto-"$version"-*.whl >/dev/null 2>&1 || {
  python3 -m venv "$PORT_SRC/pip-venv" && "$PORT_SRC/pip-venv/bin/pip" download --quiet --only-binary=:all: --no-deps \
    -d "$PORT_SRC/wheels" "pqcrypto==$version"; }
ls -l "$PORT_SRC/wheels"
