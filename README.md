# TikTok Sales Reporting Pipeline (Excel → SQL → Python)

An automated business reporting workflow that ingests raw multi-tab Excel exports, cleans inconsistent fields, stores historical records in a local SQLite database, runs SQL KPI aggregations and multi-table `JOIN`s, and exports executive Excel summaries and charts.

---

## Project Structure

```text
SQL Practice/
├── tiktok_sales_practice.xlsx       # Input workbook ('Orders' and 'Targets' tabs)
├── master_template.py               # Cleans raw orders, updates SQL, exports KPI summary & chart
├── target_report.py                 # Joins 'Orders' with 'Targets' and builds Target vs. Actual chart
├── README.md                        # Project documentation and business rules
├── database/
│   └── company.db                   # SQLite database ('tiktok_orders' and 'category_targets' tables)
└── output/
    ├── Final_Report.xlsx            # Summary KPIs by Traffic Source / Region / Category
    ├── Final_Chart.png              # Bar chart of completed revenue by group
    ├── Target_Achievement_Report.xlsx # Account Manager target achievement report
    └── Target_vs_Actual_Chart.png   # Side-by-side grouped bar chart (Target vs. Actual)
```

---

## Data Cleaning & Business Rules

1. **Deduplication:** Duplicate `Order_ID` rows are removed (`keep='first'`) before loading into SQL.
2. **Text Standardization:** Leading/trailing whitespace is stripped and title casing is applied across text fields (`Region`, `Category`, `Traffic_Source`, `Status`). Missing text values are labeled `'Unknown'`.
3. **Numeric & Date Formatting:** Blank revenue cells default to `0`. Mixed date formats (`YYYY-MM-DD`, `MM/DD/YYYY`, `Nov 08, 2026`) are standardized to ISO `YYYY-MM-DD`.
4. **Revenue Recognition:** Only orders with `Status = 'Completed'` are counted toward net revenue and target achievement; `Pending`, `Refunded`, and `Cancelled` orders are excluded in SQL.

---

## Prerequisites & Setup

Install the required Python libraries once in your terminal:

```bash
pip3 install pandas sqlalchemy matplotlib openpyxl
```

---

## How to Run

1. Place your updated Excel file in the project folder and verify the `SETTINGS` block at the top of `master_template.py`.
2. Run the main cleaning and KPI pipeline:
   ```bash
   python3 master_template.py
   ```
3. Run the target comparison report (`JOIN`s `tiktok_orders` with `category_targets`):
   ```bash
   python3 target_report.py
   ```
4. Collect all updated Excel reports and PNG charts from the `output/` folder, or inspect `database/company.db` in VS Code using **SQLite Viewer**.
