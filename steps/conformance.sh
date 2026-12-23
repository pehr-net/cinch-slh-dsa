# ACVP's SLH-DSA vectors against this library (README, "Conformance"): conformance/acvp.py
# flattens the pinned vectors in PORT_SRC to lines, Stage 3 builds conformance.cinch at --opt 2,
# and it judges each line. Optional argument: an extended regular expression a line must
# match to run, such as '^K ' (keyGen only) or 'SHAKE-128f' (port.json, step "conformance").
set -eo pipefail
commit=$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["upstreams"]["acvp-server"]["commit"])' upstream.json)
mkdir -p "$PORT_CACHE"
python3 -I conformance/acvp.py "$PORT_SRC/acvp/$commit" "$PORT_CACHE/acvp-all.lines"
grep -E "${1:-.}" "$PORT_CACHE/acvp-all.lines" > "$PORT_CACHE/acvp.lines" || true
echo "lines to judge: $(wc -l < "$PORT_CACHE/acvp.lines")"
CINCH_SHARED_CACHE="$CINCH_STAGE3_CACHE" "$CINCH_PROJECT" --stage "$CINCH_STAGE3" --root . \
  --out "$PORT_CACHE/programs" --opt 2 conformance.cinch 2>&1 | tail -5
/usr/bin/time -f "conformance took %e s, %M KB" "$PORT_CACHE/programs/conformance" "$PORT_CACHE/acvp.lines"
