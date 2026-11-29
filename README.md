# Human–Carnivore Conflict Explorer (JBI100)

Interactive exploration of reported large-carnivore attacks on humans
(data: Bombieri et al. 2023, PLoS Biol, doi:10.1371/journal.pbio.3001946).

## How to run

1. Install Python 3.11.
2. In the project folder, create a virtual environment and install the packages:
   ```
   py -3.11 -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Put the raw files in `data/raw/` (`carnivore_attacks_enriched.xlsx`, `pbio.3001946.s005.xlsx`, `pbio.3001946.s006.xlsx`).
4. Run the data preparation:
   ```
   python src/prep/run_all.py
   ```
   This writes `data/processed/incidents.parquet`, `data/processed/country_year.parquet` and `reports/data_quality.md`.
5. Start the app and open http://127.0.0.1:8050 in a browser:
   ```
   python src/app/app.py
   ```

## The app (`src/app/`)

| file | what it does |
|---|---|
| `app.py` | layout (filters left, pages 1-7, charts) and the callbacks that link the charts |
| `pages.py` | the seven pages in story order: question, tasks (T1-T8), intro text and the charts on each page |
| `views.py` | every chart (one function each, with a comment explaining its visual encoding) and what a click on it selects |
| `compare.py` | the Compare tab: scenario controls, ready-made examples and the A-vs-B charts |
| `investigate.py` | the Investigate tab: country-year table with context values and its charts |
| `data.py` | loads the data, attribute names/orders, filter and selection helpers, Wilson confidence interval |
| `assets/style.css` | page layout and look |

The **Explore** tab has seven pages in story order (who attacks and why → when it turns deadly → where →
what people were doing → who the victims are → when → rich and poor countries). Each page has 4-6 different charts.

Page 7 shows the socio-economic side, following Bombieri et al. (2023, Fig 3 and S1 File Figs F-G). Countries are
grouped by their World Bank income class in 2010 (gross national income per person: low ≤ $1,005,
lower-middle $1,006-3,975, upper-middle $3,976-12,275, high > $12,275). Our data reproduces the paper's main
findings: 86% of deaths happened in low and lower-middle income countries (paper: 85%), mostly caused by big
cats; 88% of victims there were working (paper: 89%), while in high-income countries 53% were on a recreational
trip (paper: 48% in "higher-income" countries, a grouping it does not define exactly); and the share of child victims is about the same in the poorest and the
richest countries. The income class belongs to the country, not to the victim. Clicking a bar,
dot, square, block or country adds it to the selection (clicking the same value again removes it), so clicks on
different charts combine, e.g. species = tiger and activity = work. Every chart updates. The selection is kept
across pages and cleared only with the "Clear selection" button. The filters on the left apply to all pages.

The **Compare scenarios** tab builds scenario A (panel on the left) and B (panel on the right) from species, country, income class, attack scenario,
activity and victim age (or starts from an example, e.g. leopards in India vs Iran). It shows how many attacks
each scenario is based on (with a warning under 30 attacks), the fatal share with a 95% Wilson interval,
a profile (aligned 100% stacked bars for A and B per attribute, Unknown in light grey), a bubble map, and for any attribute ("Compare by") the shares side by side and
their difference A − B. A difference is shown grey when its 95% interval includes 0. A is always blue, B pink.
The Explore filters do not apply here; A and B are built from all attacks.

The **Investigate context** tab puts attacks next to country context (forest, farmland, rural population,
population density, internet users, CO₂ per person). One row = one country in one exact year; attacks with a
year range have no context and are left out. Context values describe the whole country that year, not the
attack site, and a link is not a cause. Charts: a scatter per decade (context vs attacks or fatal share,
colour = income class), a map of the context value, a slopegraph of the fatal share per income class with and
without one species (default tiger: lower-middle income drops from 42% to 21%), parallel coordinates of all
context values, and attacks and context per year for one country. Dragging a box on the scatter or clicking a
country on the map selects countries in all charts (two-way linking).

## Data preparation steps

| script | what it does |
|---|---|
| `01_load_clean.py` | strip text, readable labels, split year/month ranges, fix coordinates (DMS, UTM), split country / admin-1, season, source type |
| `02_recover.py` | deterministic recoveries (age from party composition, activity macro-category from unambiguous activities), each flagged |
| `03_fetch_wdi.py` | downloads World Bank indicators once (slow, ~7 min) and caches them in `data/external/wdi.parquet`; needs internet the first time |
| `04_country_year.py` | builds `data/processed/country_year.parquet` (one row per country × year: attack counts, fatality share, species mix, context indicators) and adds `ctx_source` to the incidents |
| `quality_report.py` | before/after counts and context coverage in `reports/data_quality.md` |

Missing values are never imputed; they become the category `Unknown`.

## Code meanings

| column | codes | status |
|---|---|---|
| conflict_end | 1 injury, 2 fatal | verified |
| age_class | 1 child (<13), 2 adult | verified |
| scenario | see `01_load_clean.py` | verified (code 8 least certain) |
| hum_party_composition | 1 child alone, 2 adult alone, 3 child in group, 4 adult in group; 5 other (3 rows) | verified (S2 File Fig D + text percentages) |
| daytime | 1 twilight, 2 day, 3 night | verified (S2 File Fig B, lion counts) |
| sex_human | 1 male, 2 female | **inferred** |
| hum_activity numeric codes 1–16 | not documented, shown as "code N" | unknown |

## Assumptions

- Tanzania coordinates are UTM zone 37S (EPSG:32737).
- Coordinates like `14.45.817` are degrees.minutes.decimal-minutes.
- Season is a simple month grouping used for every country: winter Nov–Feb, summer Mar–Jun, rainy Jul–Oct. It fits South Asia (most of the data) best; the month itself is always available.
- A coordinate point shared by 10 or more records is an area centre, not an attack site (`coord_precision = area_centroid`).
- One exact duplicate row is kept and flagged (`is_exact_duplicate`), matching the paper's counts.
- Context indicators are **country-level values for one year**, not conditions at the attack site. They are matched by country + exact year only; attacks with a year range get no context. US states and Canadian provinces get their national values. `ctx_source` says where a value came from: `provided` (enriched file), `wdi` (World Bank), `none`.
- The Nunavik row in the enriched file carries USA context values (the source lists it under the U.S.); for Canada 2012 we use the values from the other Canadian rows.

## Own code vs library code

All scripts in `src/` are our own code. They use the libraries pandas, pyproj, Dash and Plotly.
