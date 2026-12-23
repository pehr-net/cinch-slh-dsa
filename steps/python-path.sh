# Sourced by the steps that call pqcrypto: unpack the wheel the fetch step downloaded into
# PORT_CACHE/py (once per wheel) and put it on PYTHONPATH for the embedded CPython.
version=$(python3 -I -c 'import json; print(json.load(open("upstream.json"))["upstreams"]["pqcrypto"]["tag"].lstrip("v"))')
wheel=$(ls "$PORT_SRC"/wheels/pqcrypto-"$version"-*manylinux*x86_64.whl | head -1)
py="$PORT_CACHE/py/pqcrypto-$version"
[ -d "$py/pqcrypto" ] || { mkdir -p "$py" && python3 -I -m zipfile -e "$wheel" "$py"; }
export PYTHONPATH="$py"
