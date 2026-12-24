# World TV channels

A searchable map and directory of about 30,000 TV channels in 231 countries and territories, with a ranking of the companies that own them.

It is a static site: no build step, no server code. Open it through a web server (GitHub Pages, or `python3 -m http.server` in this folder), because the page loads its data files with `fetch`.

## Files

| File | Contents |
|---|---|
| `index.html` | The whole page: markup, styles and script |
| `channels.csv` | Channels, without closed or adult ones |
| `owners.csv` | Owner names merged into one company |
| `countries.csv`, `categories.csv`, `languages.csv`, `places.csv` | Lookup tables |
| `updated.json` | Date of the last data refresh |
| `scripts/build.py` | Rebuilds the data files |
| `map.json` | World map outlines |

## Data

Channel data comes from [iptv-org/database](https://github.com/iptv-org/database) (public domain). Map outlines come from [world-atlas](https://github.com/topojson/world-atlas), based on Natural Earth.

The site has no streams or schedules. Counts show what volunteers have catalogued, and some details may be out of date.

## Weekly refresh

The "Refresh channel data" workflow runs every Monday. It downloads the latest database, rebuilds the data files, commits them and republishes the site. If the channel count falls by more than 20%, it stops and leaves the site alone.

To run it by hand: Actions, Refresh channel data, Run workflow.

Company groups such as Skydance are a hand-checked list, `GROUPS` in `scripts/build.py`. Edit it when a company is bought, sold or renamed.
