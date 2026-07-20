# Raw Data

The raw CSV files are generated locally and intentionally not committed to Git because they are large and reproducible.

Generate them from the project root:

```powershell
python src\generate_enterprise_ecommerce_data.py --profile portfolio --clean
powershell -ExecutionPolicy Bypass -File scripts\run_pipeline.ps1
```

The committed `data/gold` datasets are enough to run the Streamlit dashboard immediately after installing dependencies.
