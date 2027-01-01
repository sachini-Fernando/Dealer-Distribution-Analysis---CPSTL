# CPC Agro Distribution Intelligence — Streamlit

## Run locally

Requires Python 3.10 or newer. From this folder in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

Streamlit prints a local address, usually `http://localhost:8501`.

## Google Sheets connection

The app discovers the workbook’s tab names automatically and combines every tab that contains the expected 17 data columns. Adding another yearly tab with the same column layout will include it on the next refresh without a code change. It refreshes every five minutes and includes a **Refresh Google Sheet** button. The sheet must be shared as **Anyone with the link — Viewer**. No Google credentials or local copy of the sales data are stored.

## Data handling

The source groups data across rows with blank repeated fields; the app fills down the grouping columns. The all-time and yearly views use `Yearly` records, while seasonal analysis uses `Seasonal` records, avoiding addition of annual summaries to their seasonal components. The source currently has no monthly `Record_Type`, so monthly values are not estimated from annual totals.

The Monthly analysis compares selected year and month combinations when monthly records are available. Executive and yearly views show month-by-month sales changes from those monthly records. The app counts distinct `Sold_to_Party_ID` and `Material_Code` values. It does not deduplicate sales rows because the sheet does not provide an invoice or transaction key to establish which rows are duplicates. The map shades Sri Lankan administrative districts only when `Sales_District` exactly matches a district name. Business `Region` values remain as provided, and unmatched districts are reported rather than assigned to a polygon.

The bundled district boundaries are from the Survey Department of Sri Lanka, published through OCHA/geoBoundaries (CC BY 3.0 IGO).
