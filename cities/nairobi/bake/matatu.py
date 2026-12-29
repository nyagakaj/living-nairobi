"""Digital Matatus' survey (GTFS) -> matatu.json, the routes and pace the simulated matatus follow.  matatu.py <gtfs folder>
Run by hand when there is a newer survey; the result is kept in the repository."""
import sys, csv, json, math, os, collections, numpy as np, shapely
D = sys.argv[1]; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda f: list(csv.DictReader(open(f'{D}/{f}.txt', encoding='utf-8-sig')))
sec = lambda h: sum(int(x) * m for x, m in zip(h.split(':'), (3600, 60, 1)))
KX, KY = 111291.5, 110574.9; xy = lambda la, lo: (float(lo) * KX, float(la) * KY)
B = json.load(open(HERE + '/city.json'))['bounds']; frame = shapely.box(*xy(B['south'], B['west']), *xy(B['north'], B['east']))
stop = {s['stop_id']: (s['stop_name'], xy(s['stop_lat'], s['stop_lon'])) for s in R('stops')}
route = {r['route_id']: r for r in R('routes')}
shp, times, freq = (collections.defaultdict(list) for _ in range(3))
for s in R('shapes'): shp[s['shape_id']].append((int(s['shape_pt_sequence']), xy(s['shape_pt_lat'], s['shape_pt_lon'])))
for s in R('stop_times'): times[s['trip_id']].append((int(s['stop_sequence']), sec(s['arrival_time']), s['stop_id']))
for f in R('frequencies'): freq[f['trip_id']].append([sec(f['start_time']), sec(f['end_time']), int(f['headway_secs'])])
lines, trips, seen, left = {}, [], set(), collections.Counter()
for t in R('trips'):
    pts = [p for _, p in sorted(shp[t['shape_id']])]; st = sorted(times[t['trip_id']])
    if len(pts) < 2 or len(st) < 2 or not freq[t['trip_id']]: left['no line, stops or headway'] += 1; continue
    g = shapely.LineString(pts); a, b = stop[st[0][2]], stop[st[-1][2]]
    fa, fb = (g.project(shapely.Point(q[1])) for q in (a, b)); fwd = fb >= fa
    if abs(fb - fa) < 800: left['ends too close'] += 1; continue
    at = [[round(g.project(shapely.Point(stop[s][1]))), sec_ - st[0][1]] for _, sec_, s in st]
    keep = [at[0]]                                            # onward only: a stop the line passes twice can land on the wrong pass
    for m, s in at[1:]:
        if (m - keep[-1][0]) * (1 if fwd else -1) > 30 and s > keep[-1][1] and abs(m - keep[-1][0]) / (s - keep[-1][1]) < 17: keep.append([m, s])
    dur = st[-1][1] - st[0][1]
    if len(keep) < 2 or abs(keep[-1][0] - fb) > 500:          # a loop or a doubled-back stretch: end to end at an even pace instead
        keep = [[round(fa), 0], [round(fb), dur]]
    if not dur or not 1.2 < abs(keep[-1][0] - keep[0][0]) / dur < 14: left['ends and running time do not agree'] += 1; continue
    keep[-1][1] = max(keep[-1][1], 1); r = route[t['route_id']]
    if t['shape_id'] not in lines:
        s = g.simplify(6); c = shapely.get_coordinates(s); m = [round(g.project(shapely.Point(p))) for p in c]
        m = np.maximum.accumulate(m).tolist(); lines[t['shape_id']] = [[round(p[1] / KY, 5), round(p[0] / KX, 5), k] for p, k in zip(c, m)]
    trips.append(dict(id=t['trip_id'], n=r['route_short_name'], name=r['route_long_name'], via=r['route_desc'], to=b[0].title(), line=t['shape_id'], at=keep, freq=sorted(freq[t['trip_id']])))
json.dump(dict(source='Digital Matatus (University of Nairobi C4DLab, MIT and partners), survey of 2014', lines=lines, trips=trips), open(HERE + '/matatu.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print(len(trips), 'trips on', len(lines), 'lines kept; left out:', dict(left)); sp = [abs(t['at'][-1][0] - t['at'][0][0]) / (t['at'][-1][1]) * 3.6 for t in trips]; print('km/h', round(min(sp)), round(np.median(sp)), round(max(sp)))
