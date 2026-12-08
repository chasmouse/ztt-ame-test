#!/usr/bin/env bash
# P0.5: time the compilation of a few representative gem5 translation units
# with the flags of the existing gem5.opt build.  Read-only on the source tree
# and build directory: objects go to /tmp.  Run inside ztt-env as root.
#
#   bash tools/time_compile.sh [tu...]
set -u
cd "${AME_GEM5:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)/AME_gem5-ztt-v0.6-dev}" || exit 2
gen=build/RISCV/arch/riscv/generated
extinc=()
for d in ext/*/include ext/*/*/include; do [[ -d $d ]] && extinc+=("-I$d"); done
flags=(-c -std=c++20 -O3 -g -pipe -fno-strict-aliasing -w
       -DTRACING_ON=1 -DTHE_ISA=RISCV_ISA
       -Isrc -Iinclude -Ibuild/RISCV -I"$gen" "${extinc[@]}" -Iext -Iext/softfloat
       -I/usr/include/python3.12 -I/usr/include/hdf5/serial)
tus=("$@")
if [[ ${#tus[@]} -eq 0 ]]; then
    tus=(src/arch/riscv/isa.cc src/arch/riscv/faults.cc src/arch/riscv/pmp.cc)
fi
mkdir -p /tmp/ztt-timing
echo "generated decoder dir: $gen"
TIMEFORMAT='%R'
for tu in "${tus[@]}"; do
    [[ -f $tu ]] || { echo "missing $tu"; continue; }
    o=/tmp/ztt-timing/$(echo "$tu" | tr / _).o
    start=$SECONDS
    nice -n 10 g++ -o "$o" "${flags[@]}" "$tu" 2>/tmp/ztt-timing/err.txt
    rc=$?
    size=$(stat -c %s "$o" 2>/dev/null || echo 0)
    printf '%-45s rc=%d %4ss %6dKB\n' "$tu" "$rc" "$((SECONDS - start))" "$((size / 1024))"
    [[ $rc -ne 0 ]] && head -3 /tmp/ztt-timing/err.txt
done
echo "load: $(cut -d' ' -f1-3 /proc/loadavg)  cores: $(nproc)"
