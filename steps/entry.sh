# A probe (README, "Layout"): the entry given after -- (compare.cinch by default) built by
# Stage 3 at --opt 2 with the crates and pypi routes, as the compare step builds it, and run
# bare with pqcrypto on the embedded CPython's path; its output is not a record and its times
# are not published (port.json, step "entry").
set -eo pipefail
. steps/python-path.sh
entry=${1:-compare.cinch}
out="$PORT_CACHE/programs"
CINCH_SHARED_CACHE="$CINCH_STAGE3_CACHE" "$CINCH_PROJECT" --stage "$CINCH_STAGE3" --root . \
  --out "$out" --opt 2 --route imports --crates crates "$entry" 2>&1 | tail -8
exe="$out/$(basename "$entry" .cinch)"
[ -x "$exe" ] || { echo "$entry: build failed"; exit 1; }
"$exe"
