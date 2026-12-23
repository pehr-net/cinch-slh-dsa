# Download what the port reads at its pins, running none of it (port.json, step "fetch", in
# the fetch sandbox): ACVP's SLH-DSA vectors at the commit upstream.json pins, one
# internalProjection.json per test group (keyGen has no tr1 revision at the pin) (prompts and answers together), into
# $PORT_SRC/acvp/<group>/. About 115 MB; once per pin.
set -eo pipefail
commit=$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["upstreams"]["acvp-server"]["commit"])' upstream.json)
base="https://raw.githubusercontent.com/usnistgov/ACVP-Server/$commit/gen-val/json-files"
for g in SLH-DSA-keyGen-FIPS205 SLH-DSA-sigGen-FIPS205 SLH-DSA-sigVer-FIPS205 \
         SLH-DSA-sigGen-FIPS205-tr1 SLH-DSA-sigVer-FIPS205-tr1; do
  d="$PORT_SRC/acvp/$commit/$g"; mkdir -p "$d"
  [ -s "$d/internalProjection.json" ] || curl -fsSL --retry 3 -o "$d/internalProjection.json.part" "$base/$g/internalProjection.json"
  if [ -s "$d/internalProjection.json.part" ]; then mv "$d/internalProjection.json.part" "$d/internalProjection.json"; fi
  echo "$g $(stat -c %s "$d/internalProjection.json") bytes"
done
