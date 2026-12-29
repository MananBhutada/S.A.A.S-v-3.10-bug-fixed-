# Forecast model artifacts

The active inference implementation is documented in `../tft_engine.py`.
It currently loads `quantile_models.pkl` (GradientBoosting quantile
models), not a Temporal Fusion Transformer checkpoint.

Do not infer that files in this directory are active merely because they are
present. Verify the loaded artifact, model type, training provenance and
feature schema.

The confirmed original environmental source is the Kaggle
[Air Quality Dataset: Indian Cities (2022–2025)](https://www.kaggle.com/datasets/bhautikvekariya21/air-quality-dataset-indian-cities-2022-2025).
See `../../data/README.md`. The legacy `data/data_pipeline.py` generator
creates synthetic data and is not a Kaggle loader.
