# Step 3: download World Bank (WDI) indicators for our countries, 1950-2019.
# Own code. Libraries used: pandas, json/urllib (Python standard library).
# The World Bank API is slow (~1 min per indicator), so the result is cached:
# if data/external/wdi.parquet already exists, this step does nothing.
# Output: data/external/wdi.parquet  (columns: country_iso3, year, one column per indicator)

import json
import os
import urllib.request
import pandas as pd

OUT = "data/external/wdi.parquet"

indicators = {
    "AG.LND.AGRI.ZS": "agricultural_land_pct",
    "AG.LND.FRST.ZS": "forest_area_pct",
    "IT.NET.USER.ZS": "internet_users_pct",
    "EN.GHG.CO2.PC.CE.AR5": "co2_per_capita_wdi",  # new WDI code; the old EN.ATM.CO2E.PC was removed
    "EN.POP.DNST": "population_density",
    "SP.RUR.TOTL.ZS": "rural_population_pct",
}

if os.path.exists(OUT):
    print("Step 3: using cached", OUT)
else:
    countries = pd.read_parquet("data/processed/incidents.parquet")["country_iso3"].unique()
    rows = []
    for code, name in indicators.items():
        url = (f"https://api.worldbank.org/v2/country/{';'.join(countries)}/indicator/{code}"
               f"?format=json&date=1950:2019&per_page=20000")
        print("Downloading", code, flush=True)
        data = json.load(urllib.request.urlopen(url, timeout=600))[1]
        for d in data:
            rows.append({"country_iso3": d["countryiso3code"], "year": int(d["date"]),
                         "indicator": name, "value": d["value"]})

    wdi = pd.DataFrame(rows).pivot_table(index=["country_iso3", "year"], columns="indicator",
                                         values="value").reset_index()
    wdi.to_parquet(OUT, index=False)
    print("Step 3 done:", wdi.shape)

# A CSV copy, so the downloaded data can be opened in Excel.
pd.read_parquet(OUT).to_csv("data/external/wdi.csv", index=False)
