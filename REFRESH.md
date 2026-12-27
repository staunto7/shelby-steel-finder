# Shelby Steel Tournament Finder — refresh

Live site: https://staunto7.github.io/shelby-steel-finder/  (repo: github.com/staunto7/shelby-steel-finder)
The old Claude artifact (https://claude.ai/artifact/3F2qMoF5P6zoHBVfZ1FhQn) is only a "moved" pointer now. Never publish to it.

## Main refresh: GitHub Actions (no Mac needed)

`.github/workflows/refresh.yml` runs at 6 AM / 6 PM Central and on every push: `fetch.py` (USSSA, Perfect Game,
Grand Slam, NSA, USA Softball AL/FL, PGF, MVP + cached sources), then `teams.py` (who's coming + Shelby Steel registrations),
commits the data, and publishes `site/` to GitHub Pages.

Manual registrations: edit `registrations.json` (on github.com or locally) and push; the site updates in a few minutes.

## Mac background job: USSSA and NSA (no Claude usage)

USSSA's state sites and NSA answer 403 to GitHub's servers, so the Mac runs `local/refresh.sh` under launchd
(`~/Library/LaunchAgents/com.shelbysteel.refresh.plist`, every 15 minutes while awake): a full refresh
(fetch.py, teams.py, games.py) every 6 hours, and pool play/brackets only, Thursday to Monday morning. It commits
"Mac refresh (...)" and pushes; GitHub then just republishes. When the Mac is asleep, USSSA and NSA keep their last copy.

- Log: `~/Library/Logs/shelby-steel-refresh.log`
- Install: `cp local/com.shelbysteel.refresh.plist ~/Library/LaunchAgents/ && launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.shelbysteel.refresh.plist`
- Remove: `launchctl bootout gui/$(id -u)/com.shelbysteel.refresh && rm ~/Library/LaunchAgents/com.shelbysteel.refresh.plist`
- Force a full refresh on the next run: delete `~/Library/Application Support/shelby-steel-finder/last-full`

## Mac job: browser-only sources (runs when the Mac is on)

USFA (SincSports / usfaevents.com) and USA Softball FL/TN/MS/GA (registerplay.com) block servers, so the
Mac's scheduled task refreshes them through a browser: the built-in browser for USFA, Stephen's Chrome for USA Softball:

1. `cd /Users/stephentaunton/Claude/shelby-steel-finder && git pull --rebase -X theirs origin main`
2. Refresh each source below with the browser and run the matching ingest step.
3. `git add cache/ && git commit -m "Refresh browser-only sources" && git push origin main`
   (the push triggers GitHub to rebuild and republish the site). If nothing changed, skip the commit.

## USA Softball FL, TN, MS, GA (registerplay.com is behind Cloudflare, so use Chrome)

Use Claude in Chrome (`mcp__claude-in-chrome__*`), not the built-in browser: Cloudflare often stops the built-in
browser at a "Verify you are human" box. Stephen approved using his Chrome for these four registerplay.com sites only.

- Open one new tab, use it for all four states, and close it at the end. Leave his other tabs alone.
- The Cloudflare page may show "Verifying..." for about 20 seconds. Wait up to 60 seconds for the page title to read
  "USA Softball of <ST>" before running the script.
- Never click a "Verify you are human" box. If one stays up, skip that state, keep its existing cache file, and say so.
- If Chrome isn't connected, try the built-in browser once under the same rules.
- If the script fails or returns HTML, keep the existing cache file. Only a real `[]` from the site means no events.
- Chrome cuts script output at about 800 characters. Store the JSON in `window.__us`, return its length and a checksum,
  read it with `window.__us.slice(...)` 700 characters at a time, and check the saved file's length and checksum match.

For each of `fl`, `tn`, `ms`, `ga`: navigate Chrome to `https://<st>.registerplay.com/`, wait as above,
run this JavaScript in the page (replace `<st>`), and save the returned JSON to
`cache/usa_softball_raw_<st>.json`. An empty list `[]` is a valid result (no events posted).

```js
const d=await (await fetch('/api/v1/Event/display/active')).json();JSON.stringify(d.map(e=>({_key:e._key,host:location.host,sport:e.sport,cancelled:e.cancelled,name:e.name,location:e.location,starts:e.starts,ends:e.ends,entryFee:e.entryFee,teamCnt:e.teamCnt,competitionClassesList:(e.competitionClassesList||[]).map(c=>({name:c.name}))})))
```

fetch.py reads these files on its next run; no ingest step is needed.

## USFA (usfaevents.com blocks scripts, so use the browser)

Navigate the built-in browser to `https://usfaevents.com/eventlist.aspx?tid=USFA&state=GA&show=F`, then run this JavaScript
in the page. The site shows about 20 events per page, so the script reads every page for each state and stops with an
error unless it has as many events as the page's own total ("Showing 21 of 126 events").

```js
function row(st,c){const chip=c.querySelector('.ev-datechip');const pops=[...c.querySelectorAll('.ev-pop')];const fees=pops[1]?[...pops[1].querySelectorAll('div')].map(x=>x.textContent.match(/\$\d+/)?.[0]).filter(Boolean).map(x=>+x.slice(1)).filter(x=>x>0):[];return [st,chip.querySelector('.ev-mo').textContent+' '+chip.querySelector('.ev-d').textContent,(chip.textContent.match(/to\s*(\d\d\/\d\d)/)||[])[1]||'',c.querySelector('.ev-name').textContent.trim().replace(/\s+/g,' '),pops[0]?pops[0].textContent.replace('Age divisions','').trim():'',c.querySelector('.ev-loc')?.textContent.trim()||'',fees.length?('$'+Math.min(...fees)+(Math.max(...fees)>Math.min(...fees)?' - $'+Math.max(...fees):'')):'',c.dataset.tid]}
async function grab(st){const got=new Map();let total=null;for(let n=1;n<=40&&(total===null||got.size<total);n++){const r=await fetch(`/eventlist.aspx?tid=USFA&state=${st}&show=F&page=${n}`);if(!r.ok)throw new Error(`${st} page ${n}: HTTP ${r.status}, read ${got.size} of ${total}`);const d=new DOMParser().parseFromString(await r.text(),'text/html');if(n===1){const m=d.body.textContent.replace(/\s+/g,' ').match(/(\d+) events? From/);if(!m)throw new Error(`${st}: no event total on the page`);total=+m[1]}const cards=[...d.querySelectorAll('.ev-card')];if(!cards.length)break;for(const c of cards)if(!got.has(c.dataset.tid))got.set(c.dataset.tid,row(st,c))}if(got.size!==total)throw new Error(`${st}: read ${got.size} of ${total} events`);return [...got.values()]}
const seen=new Set(),out=[],counts={};for(const st of ['AL','GA','MS','TN','FL']){const rows=await grab(st);counts[st]=rows.length;for(const r of rows)if(!seen.has(r[7])){seen.add(r[7]);out.push(r)}}
window.__usfa=JSON.stringify(out);const sha=[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(window.__usfa)))].map(b=>b.toString(16).padStart(2,'0')).join('');({events:out.length,counts,length:window.__usfa.length,sha})
```

- If it throws, do not ingest. Keep the existing cache files and report the error.
- Compare `sha` with `shasum -a 256 cache/usfa_raw.json`. If they match, nothing changed, so don't copy the data out.
- If they differ, read `window.__usfa`, save it to `cache/usfa_raw.json` with no trailing newline, and check the file's
  SHA-256 equals `sha` before going on.

Then, either way: `python3 -I ingest.py usfa cache/usfa_raw.json` (this also updates the "last checked" time).

## USFA team lists ("Who's Playing")

Navigate the browser to `https://usfaevents.com/details.aspx?tid=USFA45895` (any USFA event page works) and run this (it reads the tournament ids from cache/usfa.json's links, so pass them in:
`python3 -c "import json,re;print(json.dumps(sorted({re.search(r'tid=(\w+)',e['url']).group(1) for e in json.load(open('cache/usfa.json'))['events']})))"`),
replacing `TIDS` with that list. Save the returned text to `cache/usfa_teams_raw.txt`, then run
`python3 -I ingest.py usfa_teams cache/usfa_teams_raw.txt`.

```js
const tids=TIDS;const L=[];for(const tid of tids){try{const h=await (await fetch(`/teamlist.aspx?tid=${tid}&tab=4&sub=0`)).text();const d=new DOMParser().parseFromString(h,'text/html');const ven=[];for(const card of d.querySelectorAll('.tl-div-card')){const name=card.querySelector('h2')?.textContent.trim()||'';card.querySelectorAll('.tl-venues a').forEach(a=>{ven.push([a.textContent.trim(),decodeURIComponent((a.getAttribute('href').split('q=')[1]||'').replace(/\+/g,' ')),name])});for(const r of card.querySelectorAll('tr')){const c=[...r.cells].map(x=>x.textContent.trim().replace(/\s+/g,' '));if(c.length>=3&&c[0]&&c[0]!=='Team')L.push(['T',tid.slice(4),name,c[0],c[2]].join('|'))}}for(const [n,a,dv] of ven)L.push(['V',tid.slice(4),n,a,dv].join('|'))}catch(e){}}L.join('\n')
```

## MVP (mvpsports.net)

No browser step. mvp.py reads the Our Tournaments table, each tournament page (complex, address, "Teams Currently
Registered") and, once posted, the per-age iTournamentBrackets pool schedule and elimination bracket links.

## PGF

No browser step. fetch.py and teams.py read TournamentConnect's own API (pgf.py), so PGF refreshes on GitHub.

## Home-screen icon

The SS app icons in site/icons/ are drawn by `python3 local/make_icons.py` (standard library only). Re-run it after changing the design; site/manifest.webmanifest and the apple-touch-icon tag in index.html point at them.

## Setting the finder up for another team

Everything team-specific is in `site/team.json`: the name shown on the page, the name(s) to look for in the sanctions'
team lists (`match`, lowercase), the teams/ages parents can follow, and the states to cover. The scripts and the page
both read it, and the tournament data itself is the same for every team. For a copy branded for someone else, also:

- Logo: swap the SS paths in the `<svg>` tags in site/index.html (header, watermark, tab bar) and in local/make_icons.py,
  then re-run `python3 local/make_icons.py`.
- Home-screen name: `name`/`short_name` in site/manifest.webmanifest.
- Manual registrations: registrations.json.
- New states: most sanctions follow `states` automatically. USA Softball needs that state's site added in fetch.py,
  and the Claude browser task covers only the states it lists.

## Following teams

Nobody follows anything by default. Parents tap "+ Find your team", search every team registered in any sanction
(site/coming.json), and follow exact teams or every team with a name (all ages or one age). They can follow several
and switch each on or off; it's saved on their phone. "Share these teams" makes a link (#teams=...) that offers the
same teams to whoever opens it. games.py pulls pool play for every USSSA/MVP tournament in our states from two days
before it starts (every 15 minutes for the teams in site/team.json, hourly for the rest), and games/index.json lists
each tournament's team names (roster) so the app knows which ones a parent's teams are in.

## GameChanger links

GameChanger has no public API, so live scores aren't pulled in. Instead each followed team can carry a link to its
GameChanger team page, and every schedule card and Pool & bracket entry for that team gets a "GameChanger ↗" button.
- A parent's own link: pasted under the team in "Your teams". Saved on that phone only; "Share these teams" includes
  it, and opening a shared link adds it to teams the parent already follows.
- Club-wide links everyone sees: add `{"match": "shelby steel 2034", "url": "https://web.gc.com/teams/..."}` to
  `gamechanger` in site/team.json (match = part of the registered team name, lowercase) and push.
Only https links on gc.com / gamechanger.com / gamechanger.io are accepted.

## Saved data on phones (never lose it on an update)

Each phone keeps its choices in localStorage under `ssf:` keys: `myteams` (followed teams and GameChanger links),
`stars` (Saved), `filters`, `view`, `installTip`; `following` is the pre-December-2026 list of ages, carried into
`myteams` once by initMyTeams(). Rules for every update:
- Never rename, reshape or stop reading a key without code that converts the old value on first load.
- Never delete an old key; leave it in place so a later fix can still recover from it.
- Before pushing a change that touches saved data, test in the browser with the old value saved and confirm the
  parent's choices are still there after reload.
