# Living Nairobi

The whole of Nairobi County: all 17 constituencies, its suburbs and small towns, the national park and Jomo Kenyatta airport.

Live flights and weather, and trains placed on the real track by the timetable, on [Living Boston's](https://github.com/RealMithrandir/living-boston) engine.

## Build the map, once

1. On GitHub, open the **Actions** tab of this repository and enable workflows if asked.
2. Choose **Build the Nairobi map**, then **Run workflow**.

It publishes the map as a release and records it in this folder. The run's summary page lists any railway station it could not find. A train whose first or last station is missing is not drawn: fix the station's pattern under `stations` in `timetable.json` and run it again.

A map of this size can take well over the 10 minutes the original guide gives. The action allows up to four hours.

**Build it again after pulling a change to `city.json`, `bake.json` or `tools/bake`.** The heights of the ground and of the towers, and the details on building cards, are part of the map.

## See it

- **In the browser:** on GitHub, **Code → Codespaces → Create codespace on main**. In its terminal, run `sh cities/nairobi/start.sh`, then open port 8787 when offered.
- **On your computer:** with Node 22.12 or newer, run `sh cities/nairobi/start.sh` and open http://localhost:8787. On Windows, use WSL.

If the build stops because no map extract could be downloaded, choose **Re-run failed jobs**: it gets another machine.

After a new map build, run `git pull` first.

## Keep the trains right

Edit `timetable.json`. A running server rereads it.

- **Service stopped:** add an entry under `suspensions`. The one there now covers 21 December to 4 January.
- **Limuru:** held back by its `hold` line. Confirm the current times with Kenya Railways, correct them and delete that line.
- **Commuter days:** the timetable found does not state days of running, so trains run daily here. Add `"days": [1,2,3,4,5]` to a train to limit it to weekdays.

## Put it online

`render.yaml` in the top folder holds the settings for [Render](https://render.com). Sign in there with GitHub, choose **New → Blueprint**, pick this repository and apply. Every push to `main` then updates the site. The free plan sleeps after 15 quiet minutes. A first visit downloads about 20 MB, so check your plan's monthly bandwidth before sharing it widely. For a busy site, use a small server with Cloudflare in front: [docs/DEPLOY.md](../../docs/DEPLOY.md).

## Seasons

`previews` in `city.json` is the list under the moon button. It holds Kenya's own seasons, and there is no snow or autumn.

## Landmarks and building cards

- `landmarks.json` is the list behind the star button. Each has a name, kind, place, reach in metres (`r`), our own words and, if it has one, the title of its Wikipedia article. The article's opening and a free picture are fetched when a card opens, and only if the article is about the same spot.
- `heights` in `bake.json` gives towers their published height, because the open map has none for many of them. `parts` says how one rises when its footprint takes in lower blocks too.
- Everything else on a building's card comes from OpenStreetMap. Add a shop or an address there and it appears after the next map build.

## Matatus

They are simulated and say so: no operator publishes where they are. They follow the routes, headways and running times Digital Matatus surveyed in 2014, from 6:00 to 21:00, one vehicle in three. Switch them off under Layers.

## Places and constituencies

- `areas.geojson` holds the constituency outlines. They are simplified and are not a legal boundary.
- `places` in `city.json` is the list of views. Add a town as `["Name", { "x": metres east of KICC, "z": metres south, "dist": 3200, "az": 20, "tilt": 38 }]`.
- Other names, down to villages and estates, come from OpenStreetMap when the map is built and appear as you zoom in.

## Before making it public

- adsb.fi, the first aircraft source, is for personal and non-commercial use. Set `AIRCRAFT_PROVIDER=adsb.lol`, or ask adsb.fi for permission.
- Digital Matatus states no licence in its files. Credit it, and ask first.
- Kenya Railways states no licence for its timetable. Ask first.
- Keep the OpenStreetMap credit and the "Part of Living World" line.
- Hosting: [docs/DEPLOY.md](../../docs/DEPLOY.md).
