#!/usr/bin/env python3
"""One-time port of the Praymakers 'League Central' page into a league-agnostic template.
Replaces hard-coded Praymakers format numbers (8 playoff teams, 3 divisions, 18 teams, 3 one-week rounds)
with values read from LEAGUE (playoffTeams, divisions, playoffRounds). Usage: port_from_praymakers.py index.html"""
import sys
p = sys.argv[1]; s = open(p).read()
def R(old, new, n=1):
    global s
    c = s.count(old)
    assert c == n, (c, old[:80])
    s = s.replace(old, new)
# ---- engine ----
R("""          const lim = kind === "clinch" || kind === "elim" ? 8 : 3;""", """          const lim = kind === "clinch" || kind === "elim" ? PO_N : DV_N;""")
R("""    const sameDiv = (i, j) => divOf[i] === divOf[j];""", """    const sameDiv = (i, j) => divOf[i] === divOf[j];
    const PO_N = LEAGUE.playoffTeams, DV_N = divKeys.length;""")
R("""      ids, N, idx, divOf, divKeys, divMembers,""", """      ids, N, idx, divOf, divKeys, divMembers, PO: PO_N, DV: DV_N,""")
# ---- analysis ----
R("""      if (target.type === "playoffs") return seed <= 8;
      if (target.type === "division") return seed <= 3;""", """      if (target.type === "playoffs") return seed <= E.PO;
      if (target.type === "division") return seed <= E.DV;""")
R("""        clinchedPlayoffs: worstEver <= 8, eliminated: bestEver > 8,
        clinchedDivision: worstEver <= 3, divisionAlive: bestEver <= 3,""", """        clinchedPlayoffs: worstEver <= E.PO, eliminated: bestEver > E.PO,
        clinchedDivision: worstEver <= E.DV, divisionAlive: bestEver <= E.DV,""")
R("""controlsPlayoffs: wOutWorst <= 8, controlsDivision: wOutWorst <= 3,""", """controlsPlayoffs: wOutWorst <= E.PO, controlsDivision: wOutWorst <= E.DV,""")
R("""let po = 0; for (let s = 1; s <= 8; s++) po += p[s]; return { p, playoff: po, div: p[1] + p[2] + p[3], top: p[1],""", """let po = 0, dv = 0; for (let s = 1; s <= E.PO; s++) po += p[s]; for (let s = 1; s <= E.DV; s++) dv += p[s]; return { p, playoff: po, div: dv, top: p[1],""")
R("""if (v <= 8) po[o][t]++; if (v <= 3) dv[o][t]++;""", """if (v <= E.PO) po[o][t]++; if (v <= E.DV) dv[o][t]++;""")
R("""tg.type === "po" ? s <= 8 : tg.type === "div" ? s <= 3 :""", """tg.type === "po" ? s <= E.PO : tg.type === "div" ? s <= E.DV :""")
# ---- UI ----
R("""const ids = E.ids, N = E.N, games = E.games, ME = E.idx[L.myTeam];""", """const ids = E.ids, N = E.N, games = E.games, ME = E.idx[L.myTeam];
const POT = E.PO, DVN = E.DV, SEEDS = Array.from({ length: POT }, (_, i) => i + 1);
const NUMW = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"];
const capw = (n) => { const w = NUMW[n] || String(n); return w[0].toUpperCase() + w.slice(1); };
const seedRange = (a, b) => (a === b ? `#${a}` : `#${a}–#${b}`);
// first-round pairs (1 vs N, 2 vs N-1, ...) for a bracket with no byes
const BRACKET = Array.from({ length: POT / 2 }, (_, i) => [i + 1, POT - i]);""")
R("""if (!S) return seed <= 8 ?""", """if (!S) return seed <= POT ?""")
R("""  if (seed <= 8) return a.playoff < 0.75""", """  if (seed <= POT) return a.playoff < 0.75""")
R("""  if (s <= 8) { const n = o[8];""", """  if (s <= POT) { const n = o[POT];""")
R("""seed <= 8 ? `${Y("You're", "They're")} holding the #${seed} seed${seed === 8 ? ", the last spot" : ""}.`""", """seed <= POT ? `${Y("You're", "They're")} holding the #${seed} seed${seed === POT ? ", the last spot" : ""}.`""")
R("""  if (seed <= 8) {
""", """  if (seed <= POT) {
""", 2)
R("""holding the #${seed} seed${seed === 8 ? ", the last spot" : ""}. Win every""", """holding the #${seed} seed${seed === POT ? ", the last spot" : ""}. Win every""")
R("""head: seed === 8 ? Y(""", """head: seed === POT ? Y(""")
R("""  const e = o[7]; return""", """  const e = o[POT - 1]; return""")
R("""      const target = o[7];""", """      const target = o[POT - 1];""")
R("""Holding the last spot (#8) at""", """Holding the last spot (#${POT}) at""")
R("""  for (let s = 1; s <= 8; s++) { const reach = !S || S.possible[s]; h += `<div class="lrow ${s <= 3 ? "dv" : ""}">""", """  for (let s = 1; s <= POT; s++) { const reach = !S || S.possible[s]; h += `<div class="lrow ${s <= DVN ? "dv" : ""}">""")
R("""(S.bestEver > 8 ? "Out" : `#${S.bestEver}–${S.worstEver > 8 ? "Out" """, """(S.bestEver > POT ? "Out" : `#${S.bestEver}–${S.worstEver > POT ? "Out" """)
R("""    if (i === 8) h += `<tr class="cutlbl"><td colspan="3">""", """    if (i === POT) h += `<tr class="cutlbl"><td colspan="3">""")
R("""<span class="muted">Seeds 1–3 go to division leaders</span>""", """<span class="muted">Seeds ${seedRange(1, DVN).replace(/#/g, "")} go to division leaders</span>""")
R("""o.forEach((t, i) => { if (i === 8) h += `<tr class="cutlbl"><td colspan="12">Playoff line · outside looking in</td></tr>`; h += row(t, i + 1, i === 7 ? "cut" : ""); });""", """o.forEach((t, i) => { if (i === POT) h += `<tr class="cutlbl"><td colspan="12">Playoff line · outside looking in</td></tr>`; h += row(t, i + 1, i === POT - 1 ? "cut" : ""); });""")
R(""""Eight teams get in. The three division winners are seeds #1–#3; the next five best records are wild cards.")""", """`${capw(POT)} teams get in. The ${NUMW[DVN]} division winners are seeds ${seedRange(1, DVN)}; the next ${NUMW[POT - DVN]} best records are wild cards.`)""")
R("""${o.slice(0, 8).map((t, i) => `<div class="seed ${i < 3 ? "dv" : ""} ${t === focus ? "me" : ""}"><div class="n">${i + 1}<small>${i < 3 ? "Div" : "WC"}</small>""", """${o.slice(0, POT).map((t, i) => `<div class="seed ${i < DVN ? "dv" : ""} ${t === focus ? "me" : ""}"><div class="n">${i + 1}<small>${i < DVN ? "Div" : "WC"}</small>""")
R("""const hunt = o.slice(8).filter((t) => !r.done || !r.sums[t].eliminated), dead = o.slice(8).filter(""", """const hunt = o.slice(POT).filter((t) => !r.done || !r.sums[t].eliminated), dead = o.slice(POT).filter(""")
R("""${[[1, 8], [4, 5], [3, 6], [2, 7]].map(([x, y]) =>""", """${BRACKET.map(([x, y]) =>""")
R("""<p class="note">Weeks 15–17, one-week rounds, no reseeding.</p>`);""", """<p class="note">${esc(L.playoffFormat)}</p>`);""")
R("""${[1, 2, 3, 4, 5, 6, 7, 8].map((s) => `<th class="c">#${s}</th>`).join("")}""", """${SEEDS.map((s) => `<th class="c">#${s}</th>`).join("")}""")
R(""""What has to happen for each possible finish. Seeds #1–#3 only go to division winners.")""", """`What has to happen for each possible finish. Seeds ${seedRange(1, DVN)} only go to division winners.`)""")
R("""  for (let s = 1; s <= 8; s++) h += seedCard(""", """  for (let s = 1; s <= POT; s++) h += seedCard(""")
R("""odds by week for all 18 teams.""", """odds by week for all ${N} teams.""")
R("""<li>8 of 18 teams make the playoffs. The 3 division winners are seeds #1–#3; the next 5 best records are #4–#8. Weeks 15–17, one-week rounds, no reseeding.</li>""", """<li>${POT} of ${N} teams make the playoffs. The ${DVN} division winners are seeds ${seedRange(1, DVN)}; the next ${POT - DVN} best records are ${seedRange(DVN + 1, POT)}. ${esc(L.playoffFormat)}</li>""")
R("""All 18 records and division places match ESPN.""", """All ${N} records and division places match ESPN.""")
R("""Most likely seeds: ${[1, 2, 3, 4, 5, 6, 7, 8].map((s) =>""", """Most likely seeds: ${SEEDS.map((s) =>""")
R("""if (S.best <= 8) out.push(c("alive", `Seed range #${S.best}–${S.worst > 8 ? "out" """, """if (S.best <= POT) out.push(c("alive", `Seed range #${S.best}–${S.worst > POT ? "out" """)
R("""  for (let s = 1; s <= 8; s++) if (S.possible[s] && S.best""", """  for (let s = 1; s <= POT; s++) if (S.possible[s] && S.best""")
R("""<li>Seeds #1–#3 go to the division winners. All 8 playoff teams play in Week 15; there are no byes.</li>""", """<li>Seeds ${seedRange(1, DVN)} go to the division winners. All ${POT} playoff teams play in Week ${L.regularSeasonWeeks + 1}; there are no byes.</li>""")
R("""     navy          = division-winner seeds (#1–#3)""", """     navy          = division-winner seeds""")
# localStorage keys: same github.io origin as Praymakers, so use a league-specific prefix
s = s.replace('"pm-team"', 'LSK + "team"').replace('"pm-cmp"', 'LSK + "cmp"')
R("""const store = {""", """const LSK = (L.storageKey || "lc") + "-";
const store = {""")
# no classic view for this league
R("""  <a class="classic" id="classicLink" href="https://claude.ai/artifact/PVGgQuszdwNmbsWtv5VfUq" target="_blank" rel="noopener">Classic view</a>
""", "")
R("""
  ${mod("Classic view", `<p style="margin:0">The original Command Center is still live and unchanged. <a href="https://claude.ai/artifact/PVGgQuszdwNmbsWtv5VfUq" target="_blank" rel="noopener">Open the classic view ›</a></p>`)}</aside></div>`;""", """</aside></div>`;""")
R(""" Odds are simulations; clinches and eliminations are exact. <a href="https://claude.ai/artifact/PVGgQuszdwNmbsWtv5VfUq" target="_blank" rel="noopener">Classic view</a>`;""", """ Odds are simulations; clinches and eliminations are exact.`;""")
# league name in title and masthead
R("""<title>The Praymakers · League Central</title>""", """<title>Sheeeeeee · League Central</title>""")
R("""<b>The Praymakers</b><span>League Central""", """<b>Sheeeeeee</b><span>League Central""")
R("""<script>// Praymakers playoff engine""", """<script>// League Central playoff engine""")
R('<script>// Praymakers "Path to the Playoffs"', '<script>// League Central "Path to the Playoffs"')
# optimal lineup uses the league's starting slots (Sheeee starts 2 QB)
R("""  let s = take("QB", 1) + take("RB", 2) + take("WR", 2) + take("TE", 1) + take("D/ST", 1) + take("K", 1);
  const fl = pool.find((p) => !p.used && ["RB", "WR", "TE"].includes(p.pos)); if (fl) s += fl.pts;""", """  const LU = L.lineup || { QB: 1, RB: 2, WR: 2, TE: 1, "D/ST": 1, K: 1, FLEX: 1 };
  let s = take("QB", LU.QB) + take("RB", LU.RB) + take("WR", LU.WR) + take("TE", LU.TE) + take("D/ST", LU["D/ST"]) + take("K", LU.K);
  for (let f = 0; f < (LU.FLEX || 0); f++) { const fl = pool.find((p) => !p.used && ["RB", "WR", "TE"].includes(p.pos)); if (fl) { fl.used = 1; s += fl.pts; } }""")
open(p, 'w').write(s); print("ported")
