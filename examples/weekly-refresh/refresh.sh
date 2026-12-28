#!/bin/bash
# Weekly refresh for a Claimcheck project folder (the one that holds config.json).
# Usage: refresh.sh /path/to/project   (set CLAIMCHECK_HOME to the claimcheck repo if it is not next to the project)
set -u
PROJECT="${1:-$(cd "$(dirname "$0")" && pwd)}"
HOME_DIR="${CLAIMCHECK_HOME:-$PROJECT/../claimcheck}"
cd "$PROJECT" || exit 1
mkdir -p out
PYTHONPATH="$HOME_DIR" python3 -m claimcheck refresh config.json > out/last-refresh.log 2>&1
code=$?
if [ "$code" -eq 3 ]; then
  n=$(grep -m1 "Claims waiting" out/recheck.md | grep -o '[0-9]*$')
  osascript -e "display notification \"${n:-Some} claim(s) need a recheck. Open out/recheck.md\" with title \"Claimcheck\"" 2>/dev/null || true
fi
exit 0
