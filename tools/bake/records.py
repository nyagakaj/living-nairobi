"""What the open map says about each building: its use, address, floors, year and the named places inside.
  records.py <region.osm.pbf> <OUT>     reads <OUT>/b/*.bin.gz, writes <OUT>/r/<tx>_<ty>.json.gz, r/meta.json and r/wiki.json

For any city made with world.sh; run it after. The card reads these (web/src/live/records.ts). Phone numbers, e-mail
addresses and the names of private homes' occupants are not taken. Short keys:
  a address · y year built · u use · f floors · k run by · z website · g [[name, what it is], ...] places inside · wk [id, title, 1, 0] article"""
import sys, os, re, glob, json, gzip, struct, time, hashlib, collections, numpy as np, shapely, osmium
from shapely import wkb
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from geo import *
pbf, OUT = sys.argv[1:3]
fab = osmium.geom.WKBFactory(); t0 = time.time()
KEYS = ('amenity', 'shop', 'office', 'healthcare', 'tourism', 'leisure', 'craft', 'historic')
say = lambda s: s.replace('_', ' ').replace(';', ', ').strip().capitalize()[:60]
WORDS = {'place_of_worship': 'Place of worship', 'fast_food': 'Fast food', 'yes': '', 'mobile_phone': 'Phone shop', 'mobile_money_agent': 'Mobile money', 'ngo': 'Charity', 'company': 'Company office', 'hairdresser': 'Hair salon', 'convenience': 'Shop', 'apartments': 'Flats', 'residential': 'Homes', 'house': 'House', 'detached': 'House', 'bank': 'Bank', 'atm': ''}
def what(t):
    for k in KEYS:
        v = t.get(k)
        if v and v not in ('atm', 'parking', 'parking_space', 'bench', 'toilets', 'waste_basket', 'waste_disposal', 'water_point', 'drinking_water', 'shelter', 'telephone', 'pitch', 'swimming_pool'):
            w = WORDS.get(v, say(v)); return w or {'shop': 'Shop', 'office': 'Office'}.get(k, '')
    return ''
def site(t):
    u = t.get('website') or t.get('contact:website') or ''
    if u and not re.match(r'https?://', u): u = 'https://' + u
    return u if re.fullmatch(r'https?://[\w.-]+\.[a-z]{2,}[^\s"<>]{0,150}', u) else ''
def about(t):
    r = {}; b = t.get('building', '')
    no, st = t.get('addr:housenumber', ''), t.get('addr:street', '')
    if st: r['a'] = f'{no} {st}'.strip()[:80]
    use = what(t) or (WORDS.get(b, say(b)) if b not in ('', 'yes') else '')
    if use: r['u'] = use
    m = re.match(r'\s*(\d{1,3})(\.0)?\s*$', t.get('building:levels', ''))
    if m and 0 < int(m[1]) < 90: r['f'] = int(m[1])
    m = re.search(r'(1[89]\d\d|20[0-4]\d)', t.get('start_date', '') or t.get('building:start_date', ''))
    if m: r['y'] = int(m[1])
    if t.get('operator'): r['k'] = t['operator'][:60]
    if site(t): r['z'] = site(t)
    if t.get('architect'): r['h'] = [None, None, None, t['architect'][:60], '', None]
    w = re.match(r'en:(.{2,120})$', t.get('wikipedia', ''))
    if w and re.fullmatch(r'Q\d+', t.get('wikidata', '')): r['wk'] = [t['wikidata'], w[1], 1, 0]
    return r
B, P = [], []   # buildings with something to say; named places
fp = osmium.FileProcessor(pbf).with_locations().with_areas().with_filter(osmium.filter.KeyFilter('building', *KEYS))
for o in fp:
    if o.is_node():
        x, y = o.location.lon, o.location.lat
        if not (W < x < E and S < y < N) or 'name' not in o.tags: continue
        t = dict((q.k, q.v) for q in o.tags); k = what(t)
        if k: P.append((*map(float, fwd(x, y)), t['name'][:70], k))
    elif o.is_area():
        t = dict((q.k, q.v) for q in o.tags)
        if 'building' not in t and 'name' not in t: continue
        r = about(t); nm = t.get('name', '')
        if not r and not nm: continue
        try: g = wkb.loads(fab.create_multipolygon(o), hex=True)
        except Exception: continue
        b = g.bounds
        if b[2] < W or b[0] > E or b[3] < S or b[1] > N: continue
        g = to_local(g)
        if 'building' in t:
            if r: B.append((g, r))
        elif what(t): c = g.representative_point(); P.append((c.x, c.y, nm[:70], what(t)))
print(f'[{time.time() - t0:5.0f}] buildings with details {len(B)}, named places {len(P)}', flush=True)

def boxes(f):
    """The buildings of a tile, in its own order, as boxes in metres. The inverse of codec.py for one section."""
    d = gzip.open(f).read(); n = struct.unpack_from('<I', d, 4)[0]; h = json.loads(d[8:8 + n])
    if 'info' not in h['s']: return None
    off, c, _, w = h['s']['info']; m = c // w; z = np.frombuffer(d, 'u1', c * 2, 8 + n + off).reshape(w, 2, m).astype('i4'); z = z[:, 0] | z[:, 1] << 8
    a = np.cumsum((z >> 1) ^ -(z & 1), axis=1).astype('i2').T; tx, ty = map(int, os.path.basename(f).split('.')[0].split('_'))
    return a[:, :4] / 4 + np.array([tx, ty, tx, ty]) * TILE + 500
BT = shapely.STRtree([g for g, _ in B]); PT = shapely.STRtree(shapely.points([(p[0], p[1]) for p in P] or np.zeros((0, 2))))
os.makedirs(OUT + '/r', exist_ok=True)
for f in glob.glob(OUT + '/r/*'): os.remove(f)
H, WIKI, total, got, held = hashlib.sha256(), {}, 0, 0, set()
for f in sorted(glob.glob(OUT + '/b/*.bin.gz')):
    b = boxes(f)
    if b is None: continue
    total += len(b); recs = [{} for _ in b]
    if len(B):
        bi, gi = BT.query(shapely.points((b[:, 0] + b[:, 2]) / 2, (b[:, 1] + b[:, 3]) / 2), predicate='within')
        for i, k in zip(bi, gi): recs[i] = {**B[k][1], **recs[i]}
    if len(P):
        bi, pi = PT.query(shapely.box(b[:, 0], b[:, 1], b[:, 2], b[:, 3])), None
        bi, pi = bi[0], bi[1]; small = {}
        for i, k in zip(bi, pi):   # boxes overlap: a place belongs to the smallest one it is in
            a = (b[i, 2] - b[i, 0]) * (b[i, 3] - b[i, 1])
            if k not in small or a < small[k][0]: small[k] = (a, i)
        for k, (_, i) in small.items():
            if k in held: continue
            held.add(k); g = recs[i].setdefault('g', [])
            if len(g) < 12 and [P[k][2], P[k][3]] not in g: g.append([P[k][2], P[k][3]])
    keep = [r for r in recs if r]
    if not keep: continue
    got += len(keep); n = -1; idx = []
    for r in recs:
        if r: n += 1
        idx.append(n if r else -1)
        if 'wk' in r: WIKI[r['wk'][0]] = [r['wk'][1], None]
    body = gzip.compress(json.dumps({'p': keep, 'b': idx}, separators=(',', ':'), ensure_ascii=False).encode(), 9, mtime=0); H.update(body)
    open(f"{OUT}/r/{os.path.basename(f).split('.')[0]}.json.gz", 'wb').write(body)
json.dump(dict(v=H.hexdigest()[:10], built=time.strftime('%Y-%m-%d'), sources={'y': 'OpenStreetMap contributors, ODbL'}), open(OUT + '/r/meta.json', 'w'))
json.dump(WIKI, open(OUT + '/r/wiki.json', 'w'), ensure_ascii=False)
print(f'RECORDS: {got} of {total} buildings have details, {len(held)} named places are inside one, {len(WIKI)} with an article', flush=True)
