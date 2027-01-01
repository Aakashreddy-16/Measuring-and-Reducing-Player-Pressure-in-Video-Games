#!/usr/bin/env bash
# Reproduce every result, then run the tests. Needs the dataset (set ESPORTS_DATA_ROOT) and `pip install -r requirements.txt`.
set -e
python3 loader.py            # player_match_index.csv
python3 quality_check.py     # quality_summary.csv
python3 analysis_day2.py     # pressure_table.csv, paired_comparison.csv, charts
python3 analysis_day4.py     # performance_table.csv, window12_comparison.csv, closeness_slopes.csv, mixed_models.csv
python3 effect_sizes.py      # effect_sizes.csv, robustness.csv, sample_size.csv, measure_agreement.csv
python3 -m pytest -q         # unit and integrity tests
echo "Done. Start the dashboard with: streamlit run app.py"
