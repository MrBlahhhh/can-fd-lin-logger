#!/usr/bin/env bash
# Run the generators in a temporary directory to preserve existing board edits.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"
export PYTHONDONTWRITEBYTECODE=1
export JAVA="${JAVA:-$HOME/Applications/java17-desktop/java-17-openjdk-amd64/bin/java}"
export ROUTER="${ROUTER:-$HOME/Applications/freerouting-1.9.0.jar}"
dir=$(mktemp -d)
echo "Rebuilding in $dir"
source_board="$PWD/bus-logger.kicad_pcb"
cp -r gen LoggerEdge.pretty bus-logger.kicad_pro "$dir/"
cd "$dir"
mkdir -p .build review
python3 gen/design.py
kicad-python gen/edge.py
python3 gen/schematic.py --check
python3 gen/sheets.py
kicad-cli sch export netlist --format kicadxml -o .build/netlist.xml bus-logger.kicad_sch
kicad-python gen/board.py
case "${1:-replay}" in
  replay) cp gen/rev-i.ses .build/board.ses ;;
  reroute)
    DSN_SEED=13 kicad-python gen/routing.py export
    xvfb-run -a "$JAVA" -Djava.awt.headless=false -Xmx2g -jar "$ROUTER" \
        -de .build/board.dsn -do .build/board.ses -mp 12 -mt 0 -oit 1 -dct 1 -da
    ;;
  *) echo 'Use replay or reroute' >&2; exit 2 ;;
esac
test -s .build/board.ses
kicad-python gen/routing.py import
kicad-python gen/routing.py tidy
bash gen/check.sh
if [[ ${1:-replay} == replay ]]; then
  kicad-python gen/compare.py "$source_board" bus-logger.kicad_pcb
fi
echo "Checked files in $dir"
