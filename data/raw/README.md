# Archived Agile prices

The included offline example is a recorded Octopus response obtained 2026-12-18 from:
https://api.octopus.energy/v1/products/AGILE-FLEX-22-11-25/electricity-tariffs/E-1R-AGILE-FLEX-22-11-25-C/standard-unit-rates/?period_from=2023-03-22T16:00Z&period_to=2023-03-23T16:00Z

Example product: AGILE-FLEX-22-11-25; tariff: E-1R-AGILE-FLEX-22-11-25-C; region code C (geographic name unverified). The final study product, region and dates remain open. Consumer VAT-inclusive rates are converted from pence to GBP per kWh.

`tests/fixtures/agile_recording.json` SHA-256: `581c5b2fafb7ad62f10d64297a32c5e918c2bebcaa032f9683d649463657977e`.

Reproduce the example CSV with:

```sh
python scripts/build_prices.py tests/fixtures/agile_recording.json 2023-03-22 prices.csv
```

The generated CSV uses UTF-8 and LF line endings; SHA-256: `db8a60075c5a434ec9f598e8215c728ad3f6fa36e9837c40e19e7bd011c346f3`. It is an example, not a selected study dataset. The builder requires IANA timezone data; Windows needs the `tzdata` package. Fetch other periods with `python scripts/fetch_agile.py URL cache.json`, then build each desired day from the cache.

To fetch and build the same period from the repository root:

```sh
python scripts/fetch_agile.py "https://api.octopus.energy/v1/products/AGILE-FLEX-22-11-25/electricity-tariffs/E-1R-AGILE-FLEX-22-11-25-C/standard-unit-rates/?period_from=2023-03-22T16:00Z&period_to=2023-03-23T16:00Z" data/raw/agile-cache.json
python scripts/build_prices.py data/raw/agile-cache.json 2023-03-22 data/raw/prices.csv
```
