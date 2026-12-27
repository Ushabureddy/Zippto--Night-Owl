# Zippto Night Owl
Live app:  https://zippto--night-owl-pnbux68d4pyxbntvbs6lyw.streamlit.app/

This is my analysis for the Zippto Night Owl case. Zippto started midnight to 4 AM delivery in four cities on 28 Sep 2026 and gave free delivery to a random half of users. The CFO thinks night orders lose money, and Growth thinks they build a habit. I wanted to see who is right.

What I found:
- A night order makes about Rs 49 before the fixed store cost. After the store cost it loses Rs 21.5. A day order makes Rs 97.
- Free delivery got people to place about 15% more night orders, but the lift shrinks every week and is about zero by week 8.
- Bengaluru and Mumbai are close to break-even at night. Gurugram and Hyderabad are not.

The full write-up is in `REPORT.md` (also as a PDF in `report/`).

## Dashboard
The dashboard is a Streamlit app in `dashboard/app.py`. To run it on your machine:

```
pip install -r requirements.txt
streamlit run dashboard/app.py
```

You can filter by period, city, hour band, week and experiment group. The table at the bottom lets you go from city to store to hour to single orders.

## Re-running the analysis
The raw data is not in the repo (about 38 MB), so put the CSV files and `cost_sheet.json` from the assignment into a folder called `data/` first.

```
pip install -r requirements-analysis.txt
python3 run_sql.py                      # cleaning + questions 1 to 11 (needs duckdb)
python3 analysis/experiment.py          # question 12 and the experiment readout
python3 analysis/checks_and_margin.py   # randomisation checks, margin by hour band and city
python3 analysis/dq_and_crosscheck.py   # data quality log and a second check in pandas
python3 analysis/export_dashboard.py    # rebuilds dashboard/orders.parquet
```

## What is where
- `sql/00_clean.sql` cleans the data (time zones, city names, duplicates, test orders, refunds) and builds the cost columns
- `sql/01_questions.sql` has one query per question
- `analysis/` has the Python scripts for the experiment and the checks
- `out/` has the results those scripts wrote
- `dashboard/` has the app and the data it reads
- `REPORT.md` is the report

## Notes
- I used an AI assistant for some of the work, mainly to draft SQL and code and to speed up the dashboard. I checked the key answers (questions 1, 3, 5 and 6) with a separate pandas calculation, and the numbers matched.
- I did not do the bonus items (forecast, chat with the data).
