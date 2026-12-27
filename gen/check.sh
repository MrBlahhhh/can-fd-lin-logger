#!/usr/bin/env bash
# Check the saved fabrication geometry, including a fresh zone fill.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"
mkdir -p .build review
kicad-cli sch erc --severity-all --exit-code-violations -o .build/erc.txt bus-logger.kicad_sch
for arg in '' --refill-zones; do
    kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations $arg \
        -o ".build/drc${arg}.txt" bus-logger.kicad_pcb
done
kicad-python gen/verify.py
kicad-python gen/signals.py
kicad-python gen/fault_screen.py
python3 -B gen/check_sheets.py
