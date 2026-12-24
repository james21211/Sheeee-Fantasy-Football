#!/usr/bin/env python3
"""Rebuild the data blocks inside index.html from the Sheeee knowledge base.

Usage:  python3 -I tools/make_site.py KB_DATA_DIR [--asof "Mon Dec 7, 11:12 PM ET"] [--label "..."] [--note "..."]
KB_DATA_DIR is the knowledge base's data/ folder (matchups.csv, lineups.csv, ... built by the KB's tools/build.py).
Rewrites, in place: const LEAGUE, TEAMDATA, RECAP, then runs tools/odds.js for ODDS, HISTORY and UPDATE_NOTES.
The page's code is never touched, only these data lines.
"""
import sys, os, csv, json, re, math, collections, subprocess, datetime

ARGS = sys.argv[1:]
KB = ARGS[0]
opt = {ARGS[i][2:]: ARGS[i + 1] for i in range(1, len(ARGS) - 1) if ARGS[i].startswith('--')}
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
HTML = os.path.join(ROOT, 'index.html')
rd = lambda f: list(csv.DictReader(open(os.path.join(KB, f))))
num = lambda x: float(x) if x not in ('', None) else None

LG = json.load(open(os.path.join(KB, 'league.json')))
teams = rd('teams.csv'); mgr = {m['mid']: m for m in rd('managers.csv')}
CODE = {}
for t in teams:
    c = re.sub(r'[^A-Z0-9]', '', t['abbr'].upper()) or 'T' + t['tid']
    while c in CODE.values(): c += t['tid']
    CODE[t['tid']] = c
MYTEAM = CODE['1']  # James's team (Bottom Turd Nugget)
DIVKEY = {'0': 'E', '1': 'W'}
DIVNAME = {DIVKEY[k]: v for k, v in LG['divisions'].items()}
nick = lambda mid: (mgr.get(mid, {}).get('nick') or mgr.get(mid, {}).get('first') or '').rstrip('?')
REG = LG['schedule']['matchupPeriodCount']; PO = LG['schedule']['playoffTeamCount']
rounds = LG['schedule']['matchupPeriods']
r1w = rounds[str(REG + 1)]; r2w = rounds[str(REG + 2)]
fmt = (f"Week {r1w[0]} semifinals (1 vs 4, 2 vs 3), then a two-week championship over Weeks {r2w[0]}–{r2w[-1]} (combined score). No reseeding."
       if PO == 4 and len(r2w) == 2 else f"{PO}-team bracket starting Week {r1w[0]}. No reseeding.")

M = rd('matchups.csv')
final, sched = collections.defaultdict(list), collections.defaultdict(list)
for m in M:
    if m['tier'] != 'NONE': continue
    a, b = CODE[m['h_tid']], CODE[m['a_tid']]
    if m['state'] in ('final', 'assumed_final'):
        ha, ab = float(m['h_pts']), float(m['a_pts'])
        if ha == ab:  # matchup tie -> bench points decide; nudge so the engine's sa>sb picks the right winner
            raise SystemExit('exact tie in week %s needs handling' % m['wk'])
        final[int(m['wk'])].append([a, ha, b, ab])
    else:
        sched[int(m['wk'])].append([a, b])
LAST = max(final)
playoffs = collections.defaultdict(list)  # all playoff tiers (winners bracket + consolation); the two-week final is one ESPN matchup under its first week
for m in M:
    if m['tier'] != 'NONE' and m['state'] != 'upcoming' and m['h_pts'] != '' and m['a_pts'] != '' and m['h_tid'] and m['a_tid']:
        hp, ap = float(m['h_pts']), float(m['a_pts'])
        # ESPN's current week reads as live with 0-0 scores before kickoff: that is still an upcoming game
        state = 'final' if m['state'] in ('final', 'assumed_final') else 'live' if hp or ap else 'upcoming'
        playoffs[str(m['wk'])].append([CODE[m['h_tid']], hp, CODE[m['a_tid']], ap, state, m['tier']])
# single-week playoff rounds that are finished: player data, recaps and awards run through DLAST (seeds and records stop at LAST)
played_po = {int(w): [g[:4] for g in gs] for w, gs in playoffs.items() if len(rounds.get(w, [])) == 1 and all(g[4] == 'final' for g in gs)}
DLAST = max([LAST, *played_po])
allgames = {**final, **played_po}
assumed = sorted({int(m['wk']) for m in M if m['state'] == 'assumed_final'})
st = {r['tid']: r for r in rd('standings.csv')}
order = [CODE[r['tid']] for r in sorted(st.values(), key=lambda r: int(r['seed']))]
LEAGUE = {
    'name': LG['name'], 'leagueId': str(LG['leagueId']), 'myTeam': MYTEAM, 'storageKey': 'sh',
    'lineup': {'QB': LG['roster']['lineupSlotCounts']['0'], 'RB': LG['roster']['lineupSlotCounts']['2'], 'WR': LG['roster']['lineupSlotCounts']['4'], 'TE': LG['roster']['lineupSlotCounts']['6'], 'D/ST': LG['roster']['lineupSlotCounts']['16'], 'K': LG['roster']['lineupSlotCounts']['17'], 'FLEX': LG['roster']['lineupSlotCounts']['23']},
    'regularSeasonWeeks': REG, 'playoffTeams': PO, 'playoffFormat': fmt,
    'teams': {CODE[t['tid']]: {'name': t['name'].strip(), 'abbr': t['abbr'], 'div': DIVKEY[t['div']], 'owner': nick(t['mid'])} for t in teams},
    'divisions': DIVNAME,
    'final': {str(k): final[k] for k in sorted(final)},
    'schedule': {str(k): sched[k] for k in sorted(sched)},
    'playoffs': dict(sorted(playoffs.items(), key=lambda kv: int(kv[0]))),
    'espnStandings': {'asof': st['1']['asof'], 'order': order,
        'pf': {CODE[k]: float(v['pf']) for k, v in st.items()}, 'pa': {CODE[k]: float(v['pa']) for k, v in st.items()},
        'wl': {CODE[k]: [int(v['w']), int(v['l'])] for k, v in st.items()}, 'div': {CODE[k]: v['div_rec'].rsplit('-', 1)[0] for k, v in st.items()}},
}

# ---------- TEAMDATA ----------
P = {r['pid']: r for r in rd('players.csv')}
PRO = {r['pro']: r['abbr'] for r in rd('nfl_teams.csv')}
SLOTID = {'QB': 0, 'RB': 2, 'WR': 4, 'TE': 6, 'FLEX': 23, 'D/ST': 16, 'K': 17, 'BE': 20, 'IR': 21, 'RB/WR': 3, 'WR/TE': 5, 'OP': 7}
need = set()
def short(pid):
    p = P.get(str(pid)); n = p['name'] if p else 'Unknown'
    if p and p['pos'] == 'D/ST': return n
    parts = n.split(' ')
    return (parts[0][0] + '. ' + ' '.join(parts[1:])) if len(parts) > 1 else n
wk = collections.defaultdict(lambda: collections.defaultdict(list))
for r in rd('lineups.csv'):
    w = int(r['wk'])
    if w > DLAST: continue
    wk[CODE[r['tid']]][str(w)].append([int(r['pid']), SLOTID[r['slot']], num(r['pts']) or 0.0, round(num(r['proj']) or 0.0, 2)])
    need.add(r['pid'])
for r in rd('lineups.csv'):  # next week's rosters: their history is needed for the previews
    if int(r['wk']) == DLAST + 1: need.add(r['pid'])
proj = collections.defaultdict(dict)
for m in M:
    if int(m['wk']) <= DLAST and m['state'] in ('final', 'assumed_final') and m['h_tid'] and m['a_tid']:
        proj[CODE[m['h_tid']]][m['wk']] = float(m['h_proj']); proj[CODE[m['a_tid']]][m['wk']] = float(m['a_proj'])
draft = collections.defaultdict(list)
for d in rd('draft.csv'):
    draft[CODE[d['tid']]].append([int(d['rd']), int(d['pick']), int(d['pid'])]); need.add(d['pid'])

# events: W waiver, F free agent, D drop, X failed claim, T trade
ev = []
iso_ms = lambda s: int(datetime.datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)
XWHY = {'FAILED_INVALIDPLAYERSOURCE': 'I', 'FAILED_PLAYERALREADYDROPPED': 'A', 'FAILED_POSITIONLIMIT': 'L', 'FAILED_ROSTERLIMIT': 'M', 'FAILED_PENDINGTRADE': 'R'}
txdrops = set()
for l in open(os.path.join(KB, 'transactions.jsonl')):
    o = json.loads(l)
    when = o['proc'] or o['prop']
    if not when: continue
    ms = iso_ms(when)
    if o['ty'] in ('WAIVER', 'FREEAGENT') and o['st'] == 'EXECUTED':
        its = []
        for it in o['it']:
            if it[0] == 'ADD': its.append(['A', it[1], None, CODE[str(it[3])]])
            elif it[0] == 'DROP': its.append(['D', it[1], CODE[str(it[2])], None]); txdrops.add((it[1], str(it[2]), when[:13]))
            need.add(str(it[1]))
        if its: ev.append([ms, o['wk'], 'W' if o['ty'] == 'WAIVER' else 'F', CODE[str(o['tid'])], its, ''])
    elif o['ty'] == 'WAIVER' and o['st'] in XWHY:
        its = [['A' if it[0] == 'ADD' else 'D', it[1], None, None] for it in o['it'] if it[0] in ('ADD', 'DROP')]
        for it in o['it']: need.add(str(it[1]))
        if its: ev.append([ms, o['wk'], 'X', CODE[str(o['tid'])], its, XWHY[o['st']]])
# standalone drops (activity log msg 179/181/239 with no matching add/drop transaction)
act = rd('activity.csv')
seen_drop = set()
for a in act:
    if a['msg'] not in ('179', '239'): continue
    team = a['v_to'] if a['msg'] == '179' else a['v_for']
    if not team or team not in CODE: continue
    key = (int(a['pid']), team, a['utc'][:13])
    if key in txdrops or key in seen_drop: continue
    # skip drops that are part of a FREEAGENT/WAIVER move logged within the same minute
    seen_drop.add(key)
    ev.append([int(a['ms']), None, 'D', CODE[team], [['D', int(a['pid']), CODE[team], None]], ''])
    need.add(a['pid'])
# week for activity drops = week of the nearest preceding transaction (scoring period by time)
games = rd('nfl_games.csv'); pend = collections.defaultdict(str)
for g in games: pend[int(g['wk'])] = max(pend[int(g['wk'])], g['kick_utc'])
ends = sorted((w, iso_ms(v) + 4 * 3600 * 1000) for w, v in pend.items())
wk_of = lambda ms: 1 + sum(1 for w, e in ends if e < ms)
for e in ev:
    if e[1] is None: e[1] = wk_of(e[0])
for l in open(os.path.join(KB, 'trades.jsonl')):
    tr = json.loads(l); ms = iso_ms(tr['utc'])
    its = [['T', pid, CODE[str(f)], CODE[str(t)]] for pid, f, t in tr['moves']] + [['D', pid, CODE[str(f)], None] for pid, f, t in tr['drops']]
    for it in its: need.add(str(it[1]))
    ev.append([ms, wk_of(ms), 'T', '/'.join(CODE[str(x)] for x in tr['teams']), its, ''])
ev.sort(key=lambda e: e[0])

pw = collections.defaultdict(dict)
for r in rd('player_weeks.csv'):
    if r['src'] == '0' and r['pid'] in need and int(r['wk']) <= DLAST:
        pw[r['pid']][r['wk']] = round(float(r['pts']), 2)
for pid in need:
    for w in range(1, DLAST + 1): pw[pid].setdefault(str(w), 0)
# dnp[pid] = weeks the player's NFL team played but he didn't (no game played, stat 210) -> injuries / inactive
played, prow = collections.defaultdict(set), {}
for r in rd('player_weeks.csv'):
    if r['src'] == '0' and r['pid'] in need:
        prow[(r['pid'], r['wk'])] = r['pro']
        if any(kv.split(':')[0] == '210' and float(kv.split(':')[1]) >= 1 for kv in r['s'].split(';') if kv): played[r['pid']].add(int(r['wk']))
lpro = {(r['pid'], r['wk']): r['pro'] for r in rd('lineups.csv')}
gwk = collections.defaultdict(set)
for g in games: gwk[int(g['wk'])].update([g['home'], g['away']])
dnp = {}
for pid in need:
    miss = []
    for w in range(1, DLAST + 1):
        pro = prow.get((pid, str(w))) or lpro.get((pid, str(w))) or (P[pid]['pro'] if pid in P else '')
        if pro in ('', '0') or pro not in gwk[w]: continue
        if w not in played[pid]: miss.append(w)
    if miss: dnp[pid] = miss
# next week's lineups as set right now: [pid, slot, ESPN projection, following week's projection, injury status, NFL opponent]
NEXT = DLAST + 1
opp = {}
for g in games:
    if int(g['wk']) == NEXT: opp[g['home']] = 'vs ' + PRO.get(g['away'], '?'); opp[g['away']] = '@ ' + PRO.get(g['home'], '?')
pj2 = {r['pid']: round(float(r['pts']), 1) for r in rd('player_weeks.csv') if r['src'] == '1' and int(r['wk']) == NEXT + 1}
INJ = {'QUESTIONABLE': 'Q', 'DOUBTFUL': 'D', 'OUT': 'O', 'INJURY_RESERVE': 'IR', 'SUSPENSION': 'SUSP', 'DAY_TO_DAY': 'DTD'}
nxt = collections.defaultdict(list)
for r in rd('lineups.csv'):
    if int(r['wk']) != NEXT: continue
    tag = (P.get(r['pid']) or {}).get('inj') or r['inj']
    nxt[CODE[r['tid']]].append([int(r['pid']), SLOTID[r['slot']], round(num(r['proj']) or 0.0, 1), pj2.get(r['pid'], 0), INJ.get(tag, ''), opp.get(r['pro'], 'BYE')])
pl = {}
for pid in need:
    p = P.get(pid)
    pl[pid] = [short(pid), p['pos'] if p else '?', PRO.get(p['pro'], 'FA') if p and p['pro'] not in ('0', '') else 'FA', p['name'] if p else 'Unknown']
TEAMDATA = {'pl': pl, 'wk': wk, 'proj': proj, 'pw': {k: dict(sorted(v.items(), key=lambda kv: int(kv[0]))) for k, v in pw.items()}, 'ev': ev, 'draft': draft, 'dnp': dnp,
            'logo': {CODE[t['tid']]: t['logo'] for t in teams if t['logo']}, 'last': DLAST, 'next': {'wk': NEXT, 'rows': nxt}}

# ---------- RECAP: pre-game odds (same model as the engine, weeks before the game only) + top performers ----------
def model(upto):
    sc = collections.defaultdict(list)
    for w in range(1, upto):
        for a, sa, b, sb in allgames[w]: sc[a].append(sa); sc[b].append(sb)
    allv = [x for v in sc.values() for x in v]
    if not allv: return None
    lm = sum(allv) / len(allv); N = len(CODE)
    tm = {t: (sum(v) / len(v) if v else lm) for t, v in sc.items()}
    ss = sum((x - tm[t]) ** 2 for t, v in sc.items() for x in v); cnt = len(allv)
    sig = math.sqrt((ss + 23 * 23 * 2 * N) / max(1, cnt - N + 2 * N))
    n = upto - 1; k = n / (n + 6.5)
    return {t: k * tm.get(t, lm) + (1 - k) * lm for t in CODE.values()}, sig
phi = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
pregame = {}
for w in sorted(allgames):
    mm = model(w)
    if not mm: pregame[str(w)] = [0.5] * len(allgames[w]); continue
    mu, sig = mm
    pregame[str(w)] = [round(phi((mu[a] - mu[b]) / (sig * math.sqrt(2))), 3) for a, _, b, _ in allgames[w]]
top = collections.defaultdict(dict)
for c, weeks in wk.items():
    for w, rows in weeks.items():
        s = sorted([r for r in rows if r[1] not in (20, 21)], key=lambda r: -r[2])[:3]
        top[w][c] = [[short(r[0]), r[2]] for r in s]
RECAP = {'pregame': pregame, 'top': top, 'preMNF': {}}

# ---------- write blocks ----------
html = open(HTML).read()
def put(name, obj, js_tail=''):
    global html
    line = f'const {name}={json.dumps(obj, separators=(",", ":"), ensure_ascii=False)};'
    pat = re.compile(r'const ' + name + r'\s*=\s*\{.*?\};\n' if name != 'LEAGUE' else r'const LEAGUE = \{.*?\n\};\n', re.S)
    if name == 'LEAGUE':
        html, n = re.subn(r'const LEAGUE\s*=\s*\{.*?\n\};\n|const LEAGUE=\{.*?\};\n', lambda m: line + '\n', html, count=1, flags=re.S)
    else:
        html, n = re.subn(r'const ' + name + r'\s*=\s*(\{|\[).*?(\}|\]);(?=\n|const |</script>)', lambda m: line, html, count=1, flags=re.S)
    assert n == 1, name
put('LEAGUE', LEAGUE)
put('TEAMDATA', TEAMDATA)
put('RECAP', RECAP)
src = f'Sheeee league database, built from the Sheeee knowledge base (ESPN league {LG["leagueId"]}). Final scores Weeks 1–{LAST}' + (f', playoffs through Week {DLAST}' if DLAST > LAST else '') + (f' (Week {", ".join(map(str, assumed))} treated as final before ESPN stamped it)' if assumed else '') + '.'
html = re.sub(r'<script>// The Praymakers — league database\.[^\n]*|<script>// Sheeee league database[^\n]*', '<script>// ' + src.replace('\\', ''), html, count=1)
open(HTML, 'w').write(html)
# ---------- odds, history, notes (node, using the page's own engine) ----------
cmd = ['node', os.path.join(HERE, 'odds.js'), HTML, json.dumps({'asof': opt.get('asof', ''), 'label': opt.get('label', ''), 'note': opt.get('note', ''), 'assumed': assumed})]
subprocess.run(cmd, check=True)
print('teams', len(CODE), 'weeks final', LAST, 'data through', DLAST, 'events', len(ev), 'players', len(pl))
