# Dataset provenance — S.A.A.S.

## Intended historical forecasting dataset

**Air Quality Dataset: Indian Cities (2022–2025)**  
Kaggle: https://www.kaggle.com/datasets/bhautikvekariya21/air-quality-dataset-indian-cities-2022-2025  
Slug: `bhautikvekariya21/air-quality-dataset-indian-cities-2022-2025`

This is the dataset identified by the project author as the source used for the original TFT work. Download locally with the Kaggle CLI; do not commit the full dataset or credentials.

```bash
python -m pip install kaggle
kaggle datasets download -d bhautikvekariya21/air-quality-dataset-indian-cities-2022-2025 -p data/raw/kaggle --unzip
```

The public dataset description lists fields including `City`, `State`, `Datetime`, `PM2_5_ugm3`, `PM10_ugm3`, `US_AQI`, `EU_AQI`, meteorology, and calendar/event indicators. Verify the actual downloaded headers before training.

## Legacy synthetic file

`data/delhi_aqi_2022_2025.csv` and `generate_dataset()` in `data/data_pipeline.py` are synthetic/demo data generated from hand-authored ward profiles and seasonal multipliers. They are **not** the Kaggle source and must not be described as original TFT training data, real Delhi observations, or empirical evidence. Keep them only for isolated demos/regression tests; exclude them from historical training/evaluation.

## City and feature selection

The Kaggle dataset is multi-city and city-level. For Delhi-specific forecasting, filter the exact Delhi city label and sort by `Datetime`. Do not relabel city observations as Narela/Rohini/etc. without a defensible station-to-ward mapping.

Choose PM2.5 or PM10 as an explicit target for particulate forecasting. Do not silently substitute `US_AQI` for Indian AQI or particulate concentration. Record dataset version, filenames, row count, columns, city, target, units, missing-value treatment, feature engineering and chronological split boundaries.

## Important checked-in implementation caveat

The current tracked `data/data_pipeline.py` still trains GradientBoosting quantile models from `data/delhi_aqi_clean.csv`; its `--generate` path creates synthetic data. The tracked `_02_Intelligence/tft_engine.py` loads `quantile_models.pkl` for its active inference path (with a statistical fallback), while TFT checkpoint files are separate. Therefore, the Kaggle dataset is now documented as the intended/original TFT source, but the checked-in production training path has **not yet been migrated or proven to retrain the TFT from Kaggle**. Do not claim a new Kaggle-trained model or new metrics from these documentation/data-preparation changes alone. Reconcile the original TFT training script/checkpoint and the runtime backend before reporting model provenance.
