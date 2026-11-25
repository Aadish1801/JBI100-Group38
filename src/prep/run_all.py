# Runs all preparation steps in order. Run from the project folder:
#   python src/prep/run_all.py

import subprocess
import sys

steps = ["01_load_clean.py", "02_recover.py", "03_fetch_wdi.py", "04_country_year.py", "quality_report.py"]

for step in steps:
    print("Running", step)
    subprocess.run([sys.executable, "src/prep/" + step], check=True)

# Acceptance checks
import pandas as pd
df = pd.read_parquet("data/processed/incidents.parquet")
assert len(df) == 5467, "row count changed"
assert df["row_id"].is_unique, "row_id not unique"
cy = pd.read_parquet("data/processed/country_year.parquet")
assert not cy.duplicated(["country_iso3", "year"]).any(), "country-year not unique"
assert cy["n_attacks"].sum() == (~df["year_is_range"]).sum(), "country-year counts do not add up"
print("All checks passed.")
