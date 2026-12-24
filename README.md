# Sheeeeeee · League Central

ESPN-style league site for the Sheeee fantasy football league (ESPN league 1507602677), 2026 season.
Same design and features as The Praymakers League Central: standings, playoff race, path to playoffs,
teams and awards, matchups, odds tracker, power rankings, schedule, what-if and league office.

Everything is one file, `index.html`, served by GitHub Pages.

## Weekly update
1. Refresh the Sheeee knowledge base (kept privately in the Claude project, not in this repo) and rebuild its `data/` folder.
2. `python3 -I tools/make_site.py <knowledge-base>/data --asof "Mon Dec 14, 11:30 PM ET"`
   rewrites only the data lines in `index.html` (LEAGUE, TEAMDATA, RECAP, ODDS, HISTORY, UPDATE_NOTES), using the page's own engine for odds.
   Finished one-week playoff rounds feed the recaps, power rankings, team stats and awards; seeds and records stay regular season.
3. Open `index.html` in a browser, check every tab, then open a pull request. Merging to `main` publishes.

`tools/port_from_praymakers.py` is the one-time script that turned the Praymakers page into this league-agnostic version
(playoff size, divisions and lineup slots come from `LEAGUE` instead of being hard-coded).
