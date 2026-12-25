# ACVP's sigVer vectors, internal and pure, against the specification alone (proofs/spec/), as
# conformance.sh runs them against the library: Stage 3 builds proofs/slh-dsa-spec.cinch at --opt 2
# and it judges each line. Optional argument: an extended regular expression a line must also
# match, such as 'SHAKE-128f' (port.json, step "spec-kat").
set -eo pipefail
commit=$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["upstreams"]["acvp-server"]["commit"])' upstream.json)
mkdir -p "$PORT_CACHE"
python3 -I conformance/acvp.py "$PORT_SRC/acvp/$commit" "$PORT_CACHE/acvp-all.lines"
grep -E '^V [^ ]+ [^ ]+ (internal|pure) ' "$PORT_CACHE/acvp-all.lines" | grep -E "${1:-.}" > "$PORT_CACHE/spec.lines" || true
echo "lines to judge: $(wc -l < "$PORT_CACHE/spec.lines"), $(grep -c ' 1$' "$PORT_CACHE/spec.lines") of them valid signatures"
CINCH_SHARED_CACHE="$CINCH_STAGE3_CACHE" "$CINCH_PROJECT" --stage "$CINCH_STAGE3" --root . \
  --out "$PORT_CACHE/programs" --opt 2 proofs/slh-dsa-spec.cinch 2>&1 | tail -5
/usr/bin/time -f "known answers took %e s, %M KB" "$(find "$PORT_CACHE/programs" -name slh-dsa-spec -type f | head -1)" "$PORT_CACHE/spec.lines"
