"""Top 50 trade areas per 7-Eleven real estate manager (Ross, Dec 15, 2026).
Same rating as the live model (v1.5 scores, land screen, viable-corner and option rules from 23_top50_options.py),
but each manager's territory is ranked on its own list instead of one statewide Top 150:
  Bauer (incl. Bradford, Leon, Jefferson), Golden (outside the Panhandle), Golden Panhandle, Antonacci, McDonald,
  Polk west of US-27 (no manager named on 7-Eleven's Feb 2026 map).
Trade areas are clustered within each list, so an area never straddles two managers.
Lists keep the approved bar (500+ new homes at one corner); a territory with fewer qualifying areas gets a shorter list.
Usage: python3 -I 25_manager_lists.py <options.csv> <corner_status.csv> <out.csv> [top_n=50]
<options.csv> = corner options with re_manager (e.g. models/snapshots/v1.5/top150_options.csv, plus any added counties).
"""
import sys, os, re, string
import numpy as np, pandas as pd, geopandas as gpd
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import pdist
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model import load_model

MI = 1609.344
M = load_model(); O = M['output']; OP = M['options']
PANHANDLE = set(O['regions']['Panhandle']['counties'])
key = lambda a, b: re.sub(r'[^A-Z0-9]', '', str(a).upper()) + re.sub(r'[^A-Z0-9]', '', str(b).upper())
DROP = ['k', 'status', 'status_reason', 'decided_by', 'viable', 'ta', 'area_growth_ok', 'region', 'area_rank', 'area_key',
        'road_pts', 'option', 'in_top', 'in_region_top', 'highway_rank', 'area_options', 'area_viable_corners']

def list_of(r):
    m = str(r.re_manager)
    if m.startswith('Bauer'): return 'Bauer'
    if m == 'Golden': return 'Golden Panhandle' if r.county in PANHANDLE else 'Golden'
    return {'Antonacci': 'Antonacci', 'McDonald': 'McDonald', 'Polk west (TBD)': 'Polk west'}.get(m)

def rank_list(v, top_n):
    """v = viable corners of one list. Returns v with area_rank, option label, in_list."""
    v = v.copy()
    g = gpd.GeoSeries(gpd.points_from_xy(v.lon, v.lat), crs=4326).to_crs(3086)
    xy = np.c_[g.x, g.y]
    v['x'], v['y'] = xy[:, 0], xy[:, 1]
    v['ta'] = fcluster(linkage(pdist(xy), method='complete'), O['trade_area_max_diameter_mi'] * MI, criterion='distance') if len(v) > 1 else 1
    v['area_growth_ok'] = v.ta.map(v.groupby('ta').new_rooftops_3mi.max() >= O['min_area_new_homes'])
    order = list(v[v.area_growth_ok].groupby('ta').score.max().sort_values(ascending=False).index)
    order += [t for t in v.groupby('ta').score.max().sort_values(ascending=False).index if t not in set(order)]
    v['area_rank'] = v.ta.map({t: i + 1 for i, t in enumerate(order)})
    v['road_pts'] = v.pts_traffic.fillna(0) + v.pts_signal.fillna(0)
    v = v.sort_values(['area_rank', 'road_pts', 'score'], ascending=[True, False, False])
    lab = {}
    for t, sub in v.groupby('area_rank'):
        floor = sub.score.max() * O['min_secondary_score_ratio']
        chosen = []
        for kind in ('Raw land', None):   # raw land first, then one-owner land fills open slots (as 23_top50_options.py)
            for i, r in sub.iterrows():
                if (kind and r.option_type != kind) or (not kind and r.option_type == 'Raw land'): continue
                if chosen and r.score < floor: continue
                if len(chosen) == O['max_options_per_area']: break
                chosen.append(i)
        chosen = sorted(chosen, key=lambda j: (-v.at[j, 'road_pts'], -v.at[j, 'score']))
        for n, i in enumerate(chosen):
            lab[i] = f'{int(t)}' if len(chosen) == 1 else f'{int(t)}{string.ascii_lowercase[n]}'
    v['option'] = pd.Series(lab)
    v['in_list'] = v.option.notna() & v.area_growth_ok & (v.area_rank <= top_n)
    v['area_viable_corners'] = v.groupby('area_rank').option.transform('size')
    return v.drop(columns=['x', 'y'])

def main(opt_csv, status_csv, out_csv, top_n=50):
    top_n = int(top_n)
    c = pd.read_csv(opt_csv, low_memory=False)
    c = c.drop(columns=[x for x in DROP if x in c.columns])
    st = pd.read_csv(status_csv)
    st['k'] = [key(a, b) for a, b in zip(st.intersection, st.county)]
    c['k'] = [key(a, b) for a, b in zip(c.intersection_name, c.county)]
    c = c.merge(st[['k', 'status', 'reason', 'decided_by']].rename(columns={'reason': 'status_reason'}), on='k', how='left')
    c['list'] = c.apply(list_of, axis=1)
    c['viable'] = c.option_type.notna() & c.status.isna() & c.list.notna()
    parts = [rank_list(c[c.viable & (c.list == L)], top_n) for L in sorted(c[c.viable].list.unique())]
    out = pd.concat(parts + [c[~c.viable]], ignore_index=True)
    out.to_csv(out_csv, index=False)
    for L, sub in out[out.viable == True].groupby('list'):
        q = sub[sub.area_growth_ok == True]
        print(f"{L:18s} viable corners {len(sub):5d} | areas {sub.area_rank.nunique():4d} | areas clearing the growth bar {q.area_rank.nunique():4d}"
              f" | in list: {int(sub[sub.in_list].area_rank.nunique())} areas, {int(sub.in_list.sum())} corners")

if __name__ == '__main__':
    main(*sys.argv[1:5])
