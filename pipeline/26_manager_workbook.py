"""Workbook of Top 50 trade areas per 7-Eleven real estate manager (from 25_manager_lists.py). Internal to ECP.
Usage: python3 -I 26_manager_workbook.py <manager_lists.csv> <live_options.csv> <corner_status.csv> <out.xlsx> [mcdonald_note]
<live_options.csv> = the live model's options file (models/snapshots/v1.5/top150_options.csv), used to show where each
corner sits on the live Top 150 / Panhandle list.
"""
import sys, os, re
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model import load_model
import importlib.util
_s = importlib.util.spec_from_file_location('wb20', os.path.join(os.path.dirname(os.path.abspath(__file__)), '20_review_workbook.py'))
wb20 = importlib.util.module_from_spec(_s); _s.loader.exec_module(wb20)
title, gmap, sheet, F = wb20.title, wb20.gmap, wb20.sheet, wb20.F
M = load_model(); O = M['output']; OP = M['options']
wb20.WIDTH.update({'#': 6, 'Option type': 15, 'Station at the corner': 24, 'Road side / positioning': 44, 'Land owner': 28, 'Parcel ID': 22,
                   'Earlier aerial check': 30, 'On the live tool': 16, 'Pursue? (Yes / Maybe / No)': 12, 'Notes': 40, 'Land warnings': 36})
TABS = [('Bauer', 'Jim Bauer', 'Nassau to Brevard incl. Jacksonville, Bradford, I-10 corridor to Tallahassee (Leon, Jefferson, Madison, Suwannee, Columbia)'),
        ('Golden', 'Richard Golden', 'Tampa Bay, Manatee, Pasco, Hernando, Citrus, Marion, Alachua, Gilchrist, Dixie, Levy'),
        ('Golden Panhandle', 'Richard Golden', 'Escambia east through Gadsden, Liberty and Franklin'),
        ('Antonacci', 'Chris Antonacci', 'Sarasota to Collier, Hardee, Highlands to Hendry, Indian River to Monroe (Miami-Dade, Broward and Palm Beach left out at ECP\'s request)'),
        ('McDonald', 'Jim McDonald', 'Lake, Seminole, Sumter, Orange, Osceola, Okeechobee, Polk east of US-27'),
        ('Polk west', 'Not named on 7-Eleven\'s Feb 2026 map', 'Polk County west of US-27 (Lakeland, Winter Haven, Auburndale, Bartow)')]
FEED = ('Pursue? (Yes / Maybe / No)', 'Notes')

def main(lists_csv, live_csv, status_csv, out, mcd_note=''):
    t = pd.read_csv(lists_csv, low_memory=False)
    live = pd.read_csv(live_csv, low_memory=False)
    lv = {}
    for _, r in live[(live.in_top == True) | (live.in_region_top == True)].iterrows():
        lv[r.id] = (f"Top 150 #{r.option}" if r.in_top == True else f"Panhandle #{r.option}")
    L = t[t.in_list == True].copy()
    L['n'] = L.option.str.extract(r'^(\d+)')[0].astype(int)
    L = L.sort_values(['list', 'n', 'option'])
    counts = {k: (int(g.n.nunique()), len(g)) for k, g in L.groupby('list')}
    growth = {k: int(g[g.area_growth_ok == True].area_rank.nunique()) for k, g in t[t.viable == True].groupby('list')}

    wb = Workbook(); ws = wb.active; ws.title = 'Read Me'
    lines = [('7-Eleven Target Area Finder: Top 50 trade areas by 7-Eleven real estate manager', True),
             ('ECP Partners · Confidential · Internal only. Do not share outside ECP (land owners, parcel IDs and our notes are on every tab).', False),
             (f"Built {pd.Timestamp.today():%Y-%m-%d} from the live scoring model ({M['version']}, approved by Ross {M['approved_on']}). Same scores, land screen "
              'and corner options as the live tool; only the ranking is split by manager.', False), ('', False),
             ('What each tab is', True)]
    for tab, who, terr in TABS:
        a, c = counts.get(tab, (0, 0))
        lines.append((f"• {tab} ({who}): {terr}. {a} trade areas, {c} corner options.", False))
    lines += [('', False), ('How to read a tab', True),
              (f"Each number is a trade area: viable corners within {O['trade_area_max_diameter_mi']:g} miles of each other, 2+ miles from any 7-Eleven fuel store, "
               f"with at least one corner that has {O['min_area_new_homes']:,}+ new homes (built 2023-25) within 3 miles. Areas are ranked by their best corner's score. "
               f"An area with more than one viable corner lists them as 2a, 2b, 2c (up to {O['max_options_per_area']}), ordered by the best roads; each scores at least "
               f"{int(O['min_secondary_score_ratio'] * 100)}% of the area's best.", False),
              ('Viable corner = raw land at the corner that passes the land screen (problems shown as warnings), or one owner with '
               f"{OP['redev_min_acres']}+ acres of vacant lots, farm land or a house on acreage. Corners the deal makers marked taken or pass are left out.", False),
              ('"On the live tool" shows where the corner sits on the tool\'s Top 150 or Panhandle list. Trade areas are grouped within each manager\'s '
               'territory here, so area numbers differ from the tool, and an area never straddles two managers.', False),
              ('Yellow columns are for your notes.', False), ('', False),
              ('Why some tabs have fewer than 50', True),
              ('We kept the approved growth bar instead of lowering it to fill lists (Ross, Dec 15). Trade areas that clear it, by territory: '
               + '; '.join(f"{k} {growth.get(k, 0)}" for k, _, _ in TABS) + '. Below the bar there are more viable corners, but in areas without '
               f"{O['min_area_new_homes']:,}+ new homes at any corner.", False), ('', False),
              ('Data and judgment (what is fact vs. our call)', True),
              ('Hard data: FL Dept. of Revenue 2026 tax roll and parcel maps; FDOT 2025 traffic counts, signals, road classes and rail; USFWS wetlands; '
               'FDEP registered fuel tanks (7-Elevens and competitors, pulled Nov 23, 2026); AllThePlaces store runs (Oct 2026).', False),
              ('ECP data/criteria: 2-mile spacing, 1.3 ac minimum, raw land first, growth bar, weights (traffic 35, new homes 25, grocery 10, retail node 10, '
               'signal 10, pipeline lots 5, gap 5), 7-Eleven sales tracker 11/11/26, corner status from Luke and Ross.', False),
              ('Inference: manager territories by county are read from 7-Eleven\'s Feb 2026 team map (Bradford included whole; Polk split at US-27); '
               '"new homes" proxies demand; one-owner land and positioning notes are screens, not title or survey work.', False), ('', False),
              ('Known limits', True),
              ('• Stores that opened or got permits after Nov 23, 2026 are not in the spacing check; check for a new 7-Eleven before calling a corner in. '
               '• Tax roll is as of Jan 1, 2026, so a raw corner may have been built on since. "Earlier aerial check" shows the corners we already looked at. '
               '• DeSoto (no 2026 tax roll posted on Nov 23) and Wakulla, Taylor, Union, Hamilton and Lafayette (not named on the map) are not scored.'
               + (f" • {mcd_note}" if mcd_note else ''), False)]
    for txt, b in lines:
        ws.append([txt]); c = ws.cell(ws.max_row, 1)
        c.font = Font(name=F, bold=b, size=12 if b else 10); c.alignment = Alignment(wrap_text=True, vertical='top')
    ws.column_dimensions['A'].width = 140

    def row(r):
        raw = r.option_type == 'Raw land'
        s = lambda x: x if isinstance(x, str) and x else None
        return {'#': r.option, 'County': r.county, 'Intersection': title(r.intersection_name), 'Option type': r.option_type,
                'Score': r.score, 'Tier': r.tier, 'New homes 2023-25 (3 mi)': int(r.new_rooftops_3mi),
                'Combined AADT (FDOT 2025)': None if pd.isna(r.combined_aadt) else int(r.combined_aadt), 'Signal': r.signal,
                'Nearest 7-Eleven (mi)': round(r.dist_to_7eleven_mi, 1), 'Nearest 7-Eleven': r.nearest_7eleven,
                'New market (10+ mi)': 'Yes' if r.dist_to_7eleven_mi >= O['new_market_mi'] else None,
                'Station at the corner': s(r.stations_at_corner), 'Road side / positioning': s(r.positioning),
                'Land owner': r.land_owner if raw else r.redev_owner, 'Land acres': r.land_acres if raw else r.redev_acres,
                'Parcel ID': s(r.land_parcel) if raw else None,
                'Land warnings': s(r.land_warnings) if raw else (f"{int(r.redev_buildings)} building(s) on the land" if r.redev_buildings else None),
                'Owner flag': s(r.land_flags) if raw else None, 'Earlier aerial check': s(r.aerial_qa),
                'On the live tool': lv.get(r.id), 'Why here': r.why_here, 'Google Maps': gmap(r.lat, r.lon),
                **{h: None for h in FEED}}

    GRY = PatternFill('solid', start_color='EDEDED'); BAND = PatternFill('solid', start_color='F3F7FC')
    thick = Side(style='medium', color='1F3864')
    for tab, who, terr in TABS:
        sub = L[L.list == tab]
        if sub.empty:
            ws_ = wb.create_sheet(tab); ws_['A1'] = f"{tab}: no trade areas yet. {mcd_note if tab == 'McDonald' else ''}"
            ws_['A1'].font = Font(name=F, size=11, bold=True); continue
        df = pd.DataFrame([row(r) for _, r in sub.iterrows()])
        w = sheet(wb, tab, df, yellow=FEED, links=('Google Maps',))
        prev = None
        for rr in w.iter_rows(min_row=2):
            n = re.match(r'\d+', str(rr[0].value)).group()
            for c in rr:
                if df.columns[c.column - 1] not in FEED and int(n) % 2 == 0: c.fill = BAND
                if prev is not None and n != prev: c.border = Border(top=thick)
            rr[0].font = Font(name=F, size=10, bold=True); prev = n
        w.freeze_panes = 'D2'
        w.auto_filter.ref = w.dimensions
        dv = DataValidation(type='list', formula1='"Yes,Maybe,No"', allow_blank=True); w.add_data_validation(dv)
        col = list(df.columns).index(FEED[0]) + 1
        dv.add(f"{w.cell(2, col).column_letter}2:{w.cell(len(df) + 1, col).column_letter}{len(df) + 1}")

    summ = []
    for tab, who, terr in TABS:
        sub = L[L.list == tab]
        for cty, g in sub.groupby('county'):
            summ.append({'Tab': tab, '7-Eleven RE manager': who, 'County': cty, 'Trade areas': g.n.nunique(), 'Corner options': len(g),
                         'Best area #': int(g.n.min()), 'Raw-land options': int((g.option_type == 'Raw land').sum())})
    sheet(wb, 'By County', pd.DataFrame(summ))
    st = pd.read_csv(status_csv)
    sheet(wb, 'Passed & Taken', pd.DataFrame([{'Intersection': title(r.intersection), 'County': r.county, 'Status': r.status, 'Reason': r.reason,
                                              'Decided by': r.decided_by, 'Decided on': r.decided_on} for _, r in st.iterrows()]))
    wb.move_sheet('Read Me', -len(wb.sheetnames))
    wb.save(out); print('saved', out, counts)

if __name__ == '__main__':
    main(*sys.argv[1:6])
