#!/bin/bash
# Run the game with the Chaos mod folder (make it with: ./package.py --into ./mods).
HERE=$(cd "$(dirname "$0")" && pwd)
export PSPRECOMP_MODS=${PSPRECOMP_MODS:-$HERE/mods}
export PSPRECOMP_ROSTER_EXPERIMENTAL=1
exec "${DISSIDIA_REPO:-$HOME/code/dissidia/psprecomp/games/dissidia}/tools/run.sh" "${WORK:-$HOME/Games/Dissidia012}" "$@"
