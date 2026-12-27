#!/usr/bin/env bash
# Replay the reviewed commit in a new temporary directory. See README.md for dependencies.
set -euo pipefail
audit=$(cd "$(dirname "$0")" && pwd)
orig=$(git -C "$audit" rev-parse --show-toplevel)
export NODE_PATH="$orig/node_modules${NODE_PATH:+:$NODE_PATH}"
export PYTHONOPTIMIZE=0
export PATH="$HOME/.local/bin:$PATH" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
run=$(mktemp -d /tmp/logger-g-check.XXXXXX)
echo "Test directory $run"
git -C "$orig" archive d2948412595bce38c9d3246c414e46b62b821c71 | tar -x -C "$run"
cd "$run"
mkdir -p .build
cp "$audit/"*.py .build/
sha256sum -c "$audit/checksums.txt" >.build/before.txt
(
    bash gen/check.sh
    bash gen/rebuild.sh
    kicad-python gen/quote.py
    python3 -B .build/release_check.py >.build/release_check.txt
    python3 -B mechanical/keying.py --check-only
    python3 -B gen/sheets.py
    node gen/proof_sheets.cjs --screenshots
) >.build/pcb.log 2>&1 &
pcb=$!
(
    python3 -B gen/input_screen.py
    python3 -B gen/load_screen.py
    "${IMPEDANCE_PYTHON:-python3}" -B gen/impedance.py
    python3 -B gen/cost.py
    python3 -B .build/handover.py >.build/handover.txt
    PYTHONPATH=gen python3 -B .build/passive.py >.build/passive.txt
) >.build/loads.log 2>&1 &
loads=$!
(
    kicad-python .build/pads.py >.build/pads.json
    export PYTHONPATH="gen${KIPI_PATH:+:$KIPI_PATH}${PYTHONPATH:+:$PYTHONPATH}"
    "${KIPI_PYTHON:-python3}" -Bu gen/copper_heat.py
    "${KIPI_PYTHON:-python3}" -Bu .build/usb_check.py >.build/usb_check.txt
) >.build/heat.log 2>&1 &
heat=$!
(
    export PYTHONPATH="${FIELD_PATH:-}${PYTHONPATH:+:$PYTHONPATH}"
    export OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=3 PCBQS_BLAS_THREADS=3
    rf="${FIELD_PYTHON:-python3}"
    workers=()
    for group in clocks silent usb card; do
        (for size in 0.45 0.3; do "$rf" -Bu gen/field_screen.py --group "$group" --mesh "$size"; done) &
        workers+=("$!")
    done
    for job in "${workers[@]}"; do wait "$job"; done
    PYTHONPATH="$PYTHONPATH:gen" "$rf" -Bc 'import field_screen; field_screen.combine()'
) >.build/field.log 2>&1 &
field=$!
error=0
for job in "$pcb" "$loads" "$heat" "$field"; do wait "$job" || error=1; done
if ((error)); then echo "See $run/.build/*.log"; exit 1; fi
for result in handover usb_check passive release_check; do
    diff -u "$audit/$result.txt" ".build/$result.txt"
done
sha256sum -c "$audit/checksums.txt" >.build/after.txt
tail -1 .build/field.log
echo 'Offline replay matched the reference files and sensitivity results.'
