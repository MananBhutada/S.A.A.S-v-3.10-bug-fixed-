# Environmental data provenance

## Confirmed original source

Kaggle: [Air Quality Dataset: Indian Cities (2022–2025)](https://www.kaggle.com/datasets/bhautikvekariya21/air-quality-dataset-indian-cities-2022-2025)

This is the dataset the user confirms was used in the original S.A.A.S. TFT work. Public documentation describes hourly records for 29 Indian cities, roughly 842,160 rows and 63 pollutant, weather, geographic and temporal fields. Validate the downloaded version rather than hard-coding these counts as guaranteed.

Download from Kaggle and place the extracted source file(s) under:

```
data/raw/indian_air_quality_2022_2025/
```

Keep the source files unchanged. Record filename, Kaggle version, download date, license, SHA-256, row count, columns, city coverage and actual timestamp range before preprocessing. Do not commit the raw dataset unless its license permits redistribution.

## Legacy synthetic generator

`data/data_pipeline.py --generate` creates a synthetic Delhi-ward-shaped fixture. It is retained for legacy development/testing only. It is **not** the confirmed Kaggle dataset and must not be cited as measured Delhi pollution or as the original TFT training data.

The current training function in `data/data_pipeline.py` expects that legacy synthetic schema (`ward`, `timestamp`, `pm25`, etc.). It is not yet a verified loader for the Kaggle file. Do not run `--all` expecting it to train on Kaggle data.

## Geographic and model limitations

The Kaggle source is city-level across India, not a Delhi ward-monitor dataset. Do not map a city row directly to a named Delhi ward. A ward-level model requires actual ward/station observations or an explicit, validated spatial downscaling method.

Before retraining the TFT, recover the original feature engineering, target, temporal split, model configuration and checkpoint. Confirm that inference uses the same feature order and units. Do not silently substitute the existing GradientBoosting quantile models for TFT or claim the active production engine is TFT without verifying the loaded backend.

## Other data sources

- CAQM official GRAP directions/orders: policy schedule and event chronology; store source PDFs and a verified event table separately.
- Synthetic Monte Carlo panels in the research repository: known-ground-truth causal experiments only; never real-world outcome data.
