# ACVP's SLH-DSA vectors against this library (README, "Conformance"): conformance/acvp.py
# flattens the pinned vectors in PORT_SRC to lines, Stage 3 builds conformance.cinch at --opt 2,
# and it judges each line. Optional arguments (port.json, step "conformance"): an extended regular
# expression a line must match to run, such as '^K ' (keyGen only) or 'SHAKE-128f'; and a share
# I/N, every Nth of those lines from the Ith, in a folder of its own that ends with the run, so
# that shares run side by side (conformance/split.py).
set -eo pipefail
share=${2:-1/1}
[[ $share =~ ^([1-9][0-9]*)/([1-9][0-9]*)$ ]] && i=${BASH_REMATCH[1]} n=${BASH_REMATCH[2]} && [ "$i" -le "$n" ] \
  || { echo "a share is I/N, I from 1 to N: $share" >&2; exit 2; }
D="$PORT_CACHE"
if [ "$n" -gt 1 ]; then D="$PORT_CACHE/share-$i-of-$n"; trap 'rm -rf "$D"' EXIT; fi
commit=$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["upstreams"]["acvp-server"]["commit"])' upstream.json)
mkdir -p "$D"
python3 -I conformance/acvp.py "$PORT_SRC/acvp/$commit" "$D/acvp-all.lines"
grep -E "${1:-.}" "$D/acvp-all.lines" > "$D/acvp-chosen.lines" || true
awk -v i="$i" -v n="$n" 'NR % n == i % n' "$D/acvp-chosen.lines" > "$D/acvp.lines"
[ -z "${PORT_COMMIT:-}" ] || echo "port commit: $PORT_COMMIT"
echo "lines to judge: $(wc -l < "$D/acvp.lines") of $(wc -l < "$D/acvp-chosen.lines"), share $i/$n"
CINCH_SHARED_CACHE="$CINCH_STAGE3_CACHE" "$CINCH_PROJECT" --stage "$CINCH_STAGE3" --root . \
  --out "$D/programs" --opt 2 conformance.cinch 2>&1 | tail -5
/usr/bin/time -f "conformance took %e s, %M KB" "$D/programs/conformance" "$D/acvp.lines"
