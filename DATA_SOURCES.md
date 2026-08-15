# Data sources, terms and attribution

**The MIT licence in [`LICENSE`](LICENSE) covers the code in this repository only.** None of the data described below is mine to relicense, and none of it is redistributable under MIT. Every input series here is fetched from a third party under that party's own terms, and any derived series or figure committed to this repo inherits those terms.

If you reuse anything downstream of these sources (including the committed CSV and PNG outputs), satisfying the upstream terms is your responsibility, not something the MIT licence discharges for you. Re-fetching from the source under your own account is almost always the right move. This file is a plain-language summary written in good faith, not legal advice; where terms are ambiguous it states the conservative reading.

## Yahoo Finance, via the unofficial `yfinance` scraper

Used by all four projects: project 01 (six ETFs plus volatility and macro series), project 02 (`GC=F` gold futures, plus 39 tickers in the notebook's multi-asset sweep), project 03 (`ZC=F` corn futures), project 04 (a live `AAPL` spot for the notebook demo).

- `yfinance` is **not an official Yahoo API**. It reads endpoints Yahoo does not document or support, which can change shape, start rate-limiting or disappear without notice. Breakage is expected over time, not a bug in this repo.
- Yahoo's Terms of Service allow personal, non-commercial use and **restrict redistribution of the data and of series derived from it**. Treat everything downstream of `yfinance` in this repo as non-redistributable, and do not build a commercial product on the committed outputs.
- Yahoo **revises history** (back-adjustments, dividend and split corrections, late fixes), so the same script run months apart can differ in the last decimal. That is why every project README records the date its numbers were computed.
- **Committed Yahoo-derived series:** [`projects/02_hmm_gold_regimes/walkforward_results.csv`](projects/02_hmm_gold_regimes/walkforward_results.csv) is a frozen daily position and net-return series computed from `GC=F` prices. It is retained **only as a verification reference**, so that a re-run of `hmm_walkforward.py` can be diffed against a known output and the drift discussed above can be seen rather than guessed at. It is not offered as redistributable market data and it is not covered by the MIT licence.

## Google Trends, via `pytrends` (project 01)

- `pytrends` drives an **undocumented internal endpoint**. Google publishes no public Trends API, so there is no supported contract behind this call.
- **Automated access is against Google's Terms of Service**, and the endpoint is aggressively rate-limited in practice: sustained scripted use returns HTTP 429 for long stretches. Project 01 documents a volatility-proxy fallback for exactly this case, and its 2026-07-21 re-run used that fallback because Trends was rate-limited.
- Trends returns a 0-100 index **normalised to the maximum within the requested window and geography**. Change the window and every value changes. Runs are therefore not bit-reproducible.

## NASA MODIS MOD13Q1 NDVI, via Google Earth Engine (project 03)

Earth Engine collection `MODIS/061/MOD13Q1` (16-day, 250 m vegetation-index composites), read through an authenticated Earth Engine project.

- Two sets of terms apply at once: **Google Earth Engine's** and **NASA LP DAAC's**.
- Earth Engine is provided for research, education and other non-commercial use **unless you hold a commercial Earth Engine licence**. This repository is a portfolio, not a product; anyone adapting the pipeline for commercial work needs their own licence and their own Earth Engine project.
- MODIS products themselves are freely available, but **NASA LP DAAC asks that the product be cited**. Citation for the version used here:

  > Didan, K. (2021). *MODIS/Terra Vegetation Indices 16-Day L3 Global 250m SIN Grid V061* [Data set]. NASA EOSDIS Land Processes Distributed Active Archive Center. https://doi.org/10.5067/MODIS/MOD13Q1.061

- **The raw NDVI feature table is not committed.** `semimonth_ndvi_market_dataset.csv` is written locally under your own Earth Engine session, which is why project 03's strategy leg is labelled unverified rather than recomputed. NDVI-derived plots are committed and carry the terms above.

## USDA NASS Cropland Data Layer (project 03)

Earth Engine collection `USDA/NASS/CDL`, used only as a **corn mask**: pixels classified as corn in the **2022** CDL layer, across five US states.

- **One fixed 2022 mask is used for every season.** The notebook hard-codes `cdl_year = '2022'` and builds the mask once, outside its per-year loop, then reuses it to place the sample points for all seasons 2020-2025. It does not match the mask year to the season.
- **For the 2020 and 2021 seasons that is lookahead.** Deciding which pixels to sample from a 2022 land-cover map uses information that did not exist while those seasons were growing, so the NDVI series for 2020 and 2021 is conditioned on later crop allocation. This sits on top of the lookahead bugs already enumerated in project 03's post-mortem, and is a further reason that project's strategy leg is labelled unverified rather than recomputed.
- The Cropland Data Layer is produced by the USDA National Agricultural Statistics Service and is **in the public domain in the United States**, with no restriction on use or redistribution.
- NASS nonetheless **asks that the product be acknowledged**. Suggested form:

  > USDA National Agricultural Statistics Service Cropland Data Layer. Published crop-specific data layer [Online]. USDA-NASS, Washington, DC. Available at https://nassgeodata.gmu.edu/CropScape/

## US Census TIGER state boundaries (project 03)

Earth Engine collection `TIGER/2018/States`, used only to draw the five-state geometry the sample points are placed in. A US Census Bureau product, **in the public domain in the United States**.

## Short version

| What | Licence | Reuse |
|---|---|---|
| Code in this repository (`harness/`, `tests/`, project scripts, notebook code) | MIT, see [`LICENSE`](LICENSE) | Take it, keep the notice |
| Yahoo-derived prices and any series computed from them, including `walkforward_results.csv` | Yahoo ToS | Re-fetch it yourself; do not redistribute |
| Google Trends series | Google ToS | Re-fetch it yourself; not reproducible run to run |
| MOD13Q1 NDVI via Earth Engine | Earth Engine ToS, NASA LP DAAC citation requested | Non-commercial without an EE licence; cite the product |
| USDA NASS CDL corn mask | Public domain (US) | Free to reuse; acknowledge NASS |
| US Census TIGER state boundaries | Public domain (US) | Free to reuse |
