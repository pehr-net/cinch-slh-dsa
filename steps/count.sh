# The instructions one call costs in each library (README, "Speed"): compare.cinch, built as the
# compare step builds it, run under callgrind with one call and with two, and the difference
# printed as `count OP SET LIBRARY INSTRUCTIONS` (port.json, step "count"). The setup is the same
# in both runs, so it cancels. Callgrind models no SHA-NI, so a SHA2 count is of portable code.
set -eo pipefail
. steps/python-path.sh
out="$PORT_CACHE/programs"
CINCH_SHARED_CACHE="$CINCH_STAGE3_CACHE" "$CINCH_PROJECT" --stage "$CINCH_STAGE3" --root . \
  --out "$out" --opt 2 --route imports --crates crates compare.cinch 2>&1 | tail -3
export EXE="$out/compare" PYTHONHASHSEED=0
D=$(mktemp -d "$PORT_CACHE/count.XXXXXX"); export D
trap 'rm -rf "$D"' EXIT
one() {
  valgrind --tool=callgrind --callgrind-out-file=/dev/null "$EXE" calls "$1" "$3" "$2" "$4" \
    > "$D/$1.$2.$3.$4" 2>&1 || { echo "failed: $*"; tail -5 "$D/$1.$2.$3.$4"; exit 1; }
}
export -f one
for op in keygen sign verify; do for set in SHA2-128f SHAKE-128f; do
  for lib in cinch-slh-dsa slh-dsa-rs pqcrypto-py; do for n in 1 2; do echo "$op $set $lib $n"; done; done
done; done | xargs -P "${1:-2}" -L 1 bash -c 'one "$@"' _
ir() { awk '/Collected/ {print $NF}' "$D/$1"; }
for op in keygen sign verify; do for set in SHA2-128f SHAKE-128f; do
  for lib in cinch-slh-dsa slh-dsa-rs pqcrypto-py; do
    echo "count $op $set $lib $(( $(ir "$op.$set.$lib.2") - $(ir "$op.$set.$lib.1") ))"
  done
done; done
