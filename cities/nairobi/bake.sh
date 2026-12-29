#!/bin/sh
# Nairobi's recipe: trace the railway from the OpenStreetMap extract, then build the city the usual way.
# Run through `npm run bake`, which sets CITY, ROOT, G (downloads) and OUT (tiles).
set -e
: "${ROOT:?run this with: npm run bake}"; cd "$ROOT"
V=$ROOT/.geo/venv-world; mkdir -p "$G/osm" "$G/misc"
[ -x "$V/bin/python" ] || { uv venv -q --python 3.12 "$V"; uv pip install -q --python "$V/bin/python" -r tools/bake/requirements.txt; }
P=$G/osm/region.osm.pbf
# Geofabrik turns away networks that ask too often, and GitHub's machines share theirs with many others. So a refusal
# is not waited out: the next address in bake.json is tried. An extract over 90 days old is passed over.
if [ ! -s "$P" ]; then
  for U in $("$V/bin/python" -c "import json; b=json.load(open('cities/$CITY/bake.json')); print(*[b['osm'], *b.get('osmMirrors', [])])"); do
    echo "downloading $U"
    if curl -fsSL --connect-timeout 20 --retry 2 --retry-delay 5 --speed-limit 1000 --speed-time 60 -o "$P.part" "$U" && "$V/bin/python" "cities/$CITY/bake/fresh.py" "$P.part"; then mv "$P.part" "$P"; break; fi
    echo "not usable: $U"; rm -f "$P.part"
  done
  [ -s "$P" ] || { echo 'No map extract could be downloaded. On GitHub, choose "Re-run failed jobs": it gets another machine.'; exit 1; }
fi
"$V/bin/python" "cities/$CITY/bake/rail.py" "$P" "cities/$CITY" "$G/misc"
sh tools/bake/world.sh
"$V/bin/python" tools/bake/records.py "$P" "$OUT"
