# ekatanalotis

Daily supermarket prices, scraped by the workflows in `.github/workflows/` (see CI) and
committed to `smdata/<store>-<YYYY-MM-DD>.csv` as `date,code,name,price`
rows, sorted by code.

Product details for matching products across stores are kept in
`catalog/<store>.csv` as `code,name,brand,category,size,unit,unit_price,ean`
rows: one per product code ever seen, updated in place by every run.
`unit` is `kg`, `l`, `piece`, `wash` or `m`, the unit `unit_price` is
per. Stores may add their own fields after these (efresh's `slug`). Only
kritikos and galaxias list barcodes (`ean`, `;` separated, old and
multipack ones included); ab and mymarket find products by EAN in their
site search.

## Layout

- `sm.py` - runs every store in `STORES`, drops failed scrapes (no rows,
  or under half of the previous run), writes the csv files and prints a
  summary. Exits non-zero if any store failed or had a section with no
  products (a renamed or blocked one; the other sections are still saved).
- `<store>.py` - one module per store: `discover_sections()`, which reads
  the top level categories from the site so new and renamed ones are
  scraped, `SECTIONS` (its fallback; a warning says when it is out of
  date), `fetch_page(section, page)` and `parse()`. masoutis' api takes POSTs with an anonymous visitor's
  credentials (`GetCred`) and the site's fixed `PassKey`. galaxias is
  Magento: its public GraphQL api (`/api/graphql`), and its product
  codes (skus) are the barcodes.
- `slow.py` - stores whose bot protection only allows a trickle of
  requests (xalkiadakis). `.github/workflows/slow.yml` runs hourly and
  scrapes the next 2 sections into `pending/` on a `data/<store>-<day>`
  branch (the day's sections are read from the site by its first run); the first run of the next day folds it into one commit on main
  (`smdata/<store>-<day>.csv`) and deletes the branch
  (`scripts/slow_store.sh`).
- `catalog.py` - reads, merges and writes `catalog/`; fetchers return
  `[code, name, price, details]` rows and the price csv uses the first
  three.
- `match.py` - matches kritikos products to ab and mymarket by EAN, and
  to galaxias by the barcodes in its catalog (offline, `CATALOG_EAN`).
  `python match.py search [--limit N]` searches the store sites for EANs
  not searched before (live, one search per 1.5 s per store) and appends
  the results to `matches/ean_search.csv`; `python match.py accept`
  (offline) checks the hits by size and brand and writes
  `matches/ean_matches.csv` and `matches/ean_candidates.csv` for review.
- `fuzzy.py` - matches products of all stores by name, brand and size,
  offline. `python fuzzy.py match` adds them to the EAN matches and writes
  `matches/matches.csv` (`product_id,store,code,method,score`, one code
  per store per product, `method` is `ean` or `fuzzy`). The scorer is a
  logistic regression trained on the EAN matches: `python fuzzy.py train`
  fits it, reports precision and recall on held-out EAN matches and writes
  `matches/fuzzy_weights.json`. efresh names are in English, so efresh's
  catalog also keeps the product's `slug`, its Greek name in Latin letters.
- `publish.py` - `python publish.py build` writes the browser extension's
  files under `site/`: `latest/<store>.json` (every code in the store's
  latest price file: price, unit price, unit), `products.json` (the
  matched products: name, brand, size and the code in each store) and
  `index.json` (build time, each store's price date) and
  `history/<product_id>.json` (each store's price changes of a matched
  product). `python publish.py history` adds the price files not seen
  before to `history/<store>.csv` (`code,date,price`, one row per price
  change; `history/dates.json` has the last date added per store), so
  the build doesn't need all of `smdata/`.
- `packs.py` - cheaper pack sizes of the same product in the same store
  (same name once sizes are taken out, unit price from price and pack
  size), published by `publish.py build` as `packs/<store>.json`.
- `extension/` - Chrome extension (Manifest V3). On a sklavenitis, ab,
  masoutis or galaxias product page it shows a panel with the product's latest price
  in every store it is matched in, the store's cheaper pack sizes of it,
  and on request its price history graph, read from the GitHub Pages
  files. On the sklavenitis (`/basket/`), ab (`/checkout`) or masoutis
  (`/basket`, read from the site's `UserBasket` in `localStorage`) cart
  page it shows what the same cart costs in every other store: each
  store's total of the items matched there, how many of them, and the
  difference to this store on the items both have (weighed items by
  their price per kg). galaxias has no online cart. The panel is in Greek or English (Greek by default); the language
  and whether the graph is open are kept in `chrome.storage`, so they
  apply on every store's site. The files are kept in the browser's Cache
  Storage per build (`index.json`'s `updated`), so they are downloaded
  once a build, and the newest build there is is used offline. Install
  with chrome://extensions, Developer mode, "Load unpacked", and pick
  `extension/`.
- `net.py` - shared HTTP session (retries, timeouts, user agent), the
  `paginate`/`crawl` helpers that fetch pages and sections concurrently,
  and `discover()`, the fallback and warnings for `discover_sections()`.

## CI

- `hosted.yml` (daily, github's `schedule:`): all stores on github
  runners, except the ones whose sites block github IPs.
- `schedule.yml` (daily, dispatched by mikestuff): sklavenitis on the
  self-hosted runner, as its site blocks github IPs.
- `slow.yml` (hourly, dispatched by mikestuff): xalkiadakis on the
  self-hosted runner.
- `publish.yml` (after `hosted.yml` and after `schedule.yml`): searches the EANs of new kritikos
  products, re-runs the matching, commits `matches/` and `history/` and
  publishes
  `publish.py build`'s files on GitHub Pages
  (https://mhristof.github.io/ekatanalotis/).
- `test.yml`: tests on branches and pull requests, github runners only.
- `release.yml`: semantic-release (`.releaserc.json`) releases the
  extension from the commit messages since the last version tag:
  `feat(extension): ...` makes a minor version, `fix(extension): ...` or
  `perf(extension): ...` a patch, a breaking change a major; other commits
  don't release. It sets `extension/manifest.json`'s `version`, tags it,
  makes a GitHub release with the zip (`make extension-zip`),
  `store/screenshot-*.png`, the 128px icon and `store/listing.md`, and
  uploads the zip to the Chrome Web Store for review
  (`scripts/cws_upload.py`, API v2); it is published as soon as it passes. The upload needs a Google Cloud service account with the Chrome
  Web Store API enabled and no roles, added in the Developer Dashboard's
  Account page; its JSON key in the `CWS_SERVICE_ACCOUNT_KEY` secret
  (`gh secret set CWS_SERVICE_ACCOUNT_KEY < key.json`), and the
  `CWS_PUBLISHER_ID` and `CWS_ITEM_ID` variables. Without them the upload
  step is skipped.

Both scrape jobs commit `smdata/` and `catalog/` through
`scripts/commit_push.sh`.

`hosted.yml` runs on github's `schedule:`, which can be late but doesn't
need mikestuff to be up. The self-hosted workflows have no `schedule:`
trigger, as github ran them hours late or not at all, and they need the
self-hosted runner anyway. A cron on `mikestuff` (user `mike`, `gh` logged in with
a fine-grained token with Actions: read and write on this repo) dispatches
them instead:

```
7 * * * *   /usr/bin/gh workflow run slow.yml     -R mhristof/ekatanalotis --ref main >> $HOME/.cache/ekatanalotis/cron.log 2>&1
12 12 * * * /usr/bin/gh workflow run schedule.yml -R mhristof/ekatanalotis --ref main >> $HOME/.cache/ekatanalotis/cron.log 2>&1
```

## Running

```
pip install -r requirements-dev.txt
make run            # scrape everything into smdata/
make test           # smoke-test every store: one section, one page
make test-offline   # only the tests that don't hit the network
```

## License

Free to use, share and build on, including in other free and open
source projects, but not to sell or charge others for:

- the data (`smdata/`, `catalog/`, `history/`, `matches/`, `pending/`
  and the GitHub Pages files) is under
  [CC BY-NC-SA 4.0](LICENSE-DATA): credit this repository, don't use it
  commercially, and share what you make from it under the same license;
- the code (scrapers, matching, the extension) is under the
  [PolyForm Noncommercial License 1.0.0](LICENSE): use, change and share
  it for any non-commercial purpose.

For commercial use, ask for a separate license.
