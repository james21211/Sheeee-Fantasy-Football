// Computes ODDS (playoff/division odds after every week), the HISTORY entry and UPDATE_NOTES
// with the page's own engine, and writes them into index.html.
// Usage: node tools/odds.js index.html '{"asof":"...","label":"...","note":"...","assumed":[13]}'
"use strict";
const fs = require("fs");
const file = process.argv[2], opt = JSON.parse(process.argv[3] || "{}");
let html = fs.readFileSync(file, "utf8");
const grab = (start) => { const i = html.indexOf(start); if (i < 0) throw new Error("missing " + start); const j = html.indexOf("</script>", i); return html.slice(i + "<script>".length, j); };
const load = (code) => { const m = { exports: {} }; new Function("module", code)(m); return m.exports; };
const LEAGUE = JSON.parse(html.match(/const LEAGUE=(\{.*?\});\n/)[1]);
const ENGINE = load(grab("<script>// League Central playoff engine"));
const ANALYSIS = load(grab("<script>// Analysis layer on top of ENGINE"));
const SIMS = 20000, SEED = 20261130;
const LAST = Math.max(...Object.keys(LEAGUE.final).map(Number));
const allGames = {};
for (const [w, gs] of Object.entries(LEAGUE.final)) allGames[w] = gs.map(([a, , b]) => [a, b]);
for (const [w, gs] of Object.entries(LEAGUE.schedule)) allGames[w] = gs;
function leagueAfter(k) {
  const L = JSON.parse(JSON.stringify(LEAGUE)); L.final = {}; L.schedule = {};
  for (const w of Object.keys(allGames).map(Number).sort((a, b) => a - b)) {
    if (w <= k) L.final[w] = LEAGUE.final[w]; else L.schedule[w] = allGames[w];
  }
  return L;
}
const r1 = (x) => Math.round(x * 1000) / 10, r4 = (x) => Math.round(x * 1e5) / 1e5;
function run(k) {
  const L = leagueAfter(k), E = ENGINE.build(L), A = ANALYSIS.make(E);
  const conf = { choices: E.defaultChoices(), custom: {}, divRule: "division" };
  const mc = E.monteCarlo(conf, SIMS, SEED), agg = A.mcAgg(mc);
  return { L, E, A, conf, agg };
}
const points = [];
let cur = null, prev = null;
for (let k = 0; k <= LAST; k++) {
  const x = run(k), po = {}, div = {}, rec = {};
  x.E.ids.forEach((c, t) => { po[c] = r1(x.agg[t].playoff); div[c] = r1(x.agg[t].div); rec[c] = x.E.base.w[t] + "-" + x.E.base.l[t]; });
  points.push({ after: k, po, div, rec });
  if (k === LAST - 1) prev = x; if (k === LAST) cur = x;
}
const ODDS = { sims: SIMS, points };
// exact clinch/elimination after the latest week
const E = cur.E, A = cur.A, en = E.enumerate(cur.conf); en.run();
const sums = E.ids.map((_, t) => A.summary(en, t));
sums.forEach((S, t) => { if (S.clinchedPlayoffs) S.strictPO = en.verify(t, "clinch"); if (S.eliminated) S.strictEl = en.verify(t, "elim"); if (S.clinchedDivision) S.strictDiv = en.verify(t, "clinchDiv"); });
const name = (c) => LEAGUE.teams[c].name;
const teams = {};
E.ids.forEach((c, t) => { const a = cur.agg[t]; teams[c] = { po: r4(a.playoff), div: r4(a.div), top: r4(a.top), seeds: Array.from({ length: E.PO }, (_, s) => r4(a.p[s + 1])) }; });
// notes
const f2 = (x) => x.toFixed(2);
const games = LEAGUE.final[LAST].map(([a, sa, b, sb]) => sa > sb ? `${name(a)} beat ${name(b)} ${f2(sa)}–${f2(sb)}` : `${name(b)} beat ${name(a)} ${f2(sb)}–${f2(sa)}`);
const assumed = (opt.assumed || []).includes(LAST);
const standings = `Week ${LAST} is ${assumed ? "final (Monday night is over; ESPN hadn't stamped the results yet)" : "final"}. ` + games.join(". ") + ".";
const clin = E.ids.filter((c, t) => sums[t].clinchedPlayoffs), elim = E.ids.filter((c, t) => sums[t].eliminated);
const divc = E.ids.filter((c, t) => sums[t].clinchedDivision), topc = E.ids.filter((c, t) => sums[t].clinchedSeed === 1);
const moves = E.ids.map((c, t) => ({ c, d: cur.agg[t].playoff - prev.agg[t].playoff, a: cur.agg[t].playoff, b: prev.agg[t].playoff }))
  .filter((m) => Math.abs(m.d) >= 0.05 && !(m.a === 1 && m.b === 1)).sort((x, y) => Math.abs(y.d) - Math.abs(x.d)).slice(0, 5);
const pctS = (p) => Math.round(p * 100) + "%";
let changes = "";
changes += clin.length ? `Clinched a playoff spot: ${clin.map((c) => name(c) + (sums[E.idx[c]].strictPO ? "" : " (virtually)")).join(", ")}` + (divc.length ? `; division titles locked: ${divc.map((c) => `${name(c)} (${LEAGUE.divisions[LEAGUE.teams[c].div]})`).join(", ")}` : "") + (topc.length ? `; #1 seed: ${name(topc[0])}` : "") + ". " : "Nobody has clinched a playoff spot yet. ";
changes += elim.length ? `Eliminated: ${elim.map(name).join(", ")}. ` : "";
changes += moves.length ? "Biggest moves this week: " + moves.map((m) => `${name(m.c)} ${pctS(m.b)} to ${pctS(m.a)}`).join(", ") + ". " : "";
const seedOf = (t) => { for (let s = 1; s <= E.PO; s++) if (cur.agg[t].p[s] === 1) return s; return 0; };
const fin = LAST >= LEAGUE.regularSeasonWeeks ? E.ids.map((c, t) => ({ c, s: seedOf(t) })).filter((x) => x.s).sort((x, y) => x.s - y.s) : [];
changes += fin.length === E.PO ? `Final seeds: ${fin.map((x) => `${x.s}. ${name(x.c)}`).join(", ")}. ${LEAGUE.playoffFormat}` : "See Path to Playoffs for every final-week scenario.";
// once playoff rounds are finished the notes lead with them; the regular-season summary stays underneath
const PO = LEAGUE.playoffs || {}, poWeeks = Object.keys(PO).map(Number).sort((a, b) => a - b);
const poDone = poWeeks.filter((w) => PO[w].every((g) => g[4] === "final")), PW = poDone.length ? poDone[poDone.length - 1] : null;
const DATAWK = PW || LAST;
let UPDATE_NOTES = { standings, changes };
if (PW) {
  const beat = ([a, sa, b, sb]) => sa > sb ? `${name(a)} beat ${name(b)} ${f2(sa)}–${f2(sb)}` : `${name(b)} beat ${name(a)} ${f2(sb)}–${f2(sa)}`;
  const win = PO[PW].filter((g) => g[5] === "WINNERS_BRACKET"), con = PO[PW].filter((g) => g[5] !== "WINNERS_BRACKET");
  const nextW = poWeeks.find((w) => w > PW), fin2 = nextW ? PO[nextW].find((g) => g[5] === "WINNERS_BRACKET") : null;
  UPDATE_NOTES = {
    standings: `Week ${PW} is final. ${PW === LEAGUE.regularSeasonWeeks + 1 ? "Semifinals: " : "Championship: "}${win.map(beat).join(". ")}. Consolation: ${con.map(beat).join(". ")}.`,
    changes: (fin2 ? `The championship is set: ${name(fin2[0])} vs ${name(fin2[2])}, combined score over Weeks ${nextW} and ${nextW + 1}. ` : "") + `Out in the semifinals: ${win.map(([a, sa, b, sb]) => name(sa > sb ? b : a)).join(", ")}. ` +
      (fin.length === E.PO ? `Playoff seeds were ${fin.map((x) => `${x.s}. ${name(x.c)}`).join(", ")}.` : ""),
  };
}
const HISTORY = [{
  short: `Wk${DATAWK} final`, asof: opt.asof || "", label: opt.label || `Week ${DATAWK} final`,
  when: `ESPN data from ${opt.asof || "?"}` + ((opt.assumed || []).includes(DATAWK) ? " (Monday night done; ESPN hadn't stamped the results final yet)" : ""),
  note: opt.note || `Weeks 1–${DATAWK} final.`, teams,
}];
const put = (n, obj) => { const re = new RegExp("const " + n + "=(\\{|\\[).*?(\\}|\\]);(?=\\n|const |</script>)", "s"); if (!re.test(html)) throw new Error("no " + n); html = html.replace(re, () => "const " + n + "=" + JSON.stringify(obj) + ";"); };
put("HISTORY", HISTORY); put("UPDATE_NOTES", UPDATE_NOTES); put("ODDS", ODDS);
fs.writeFileSync(file, html);
console.log("odds ok; clinched", clin, "eliminated", elim, "div", divc, "combos", en.M);
