import os
import streamlit as st
import pandas as pd
from sqlalchemy import create_engine, inspect

# 1. Page configuration
st.set_page_config(page_title="TikTok Executive Dashboard", page_icon="📊", layout="wide")
st.title("📊 TikTok Shop Executive Sales & Target Dashboard")
st.caption("Live interactive dashboard powered by SQLite (`database/company.db`) + Streamlit")

# Ensure 'database' folder exists on Streamlit Cloud and auto-seed if empty
os.makedirs('database', exist_ok=True)
engine = create_engine('sqlite:///database/company.db')

if not inspect(engine).has_table('tiktok_orders') and os.path.exists('tiktok_sales_practice.xlsx'):
    seed_orders = pd.read_excel('tiktok_sales_practice.xlsx', sheet_name='Orders')
    seed_orders.columns = seed_orders.columns.str.strip().str.lower().str.replace(' ', '_')
    seed_orders = seed_orders.drop_duplicates(subset=['order_id']).copy()
    seed_orders['revenue'] = pd.to_numeric(seed_orders['revenue'], errors='coerce').fillna(0)
    seed_orders['order_date'] = pd.to_datetime(seed_orders['order_date'], format='mixed', errors='coerce').dt.strftime('%Y-%m-%d')
    for col in ['region', 'category', 'traffic_source', 'status']:
        if col in seed_orders.columns:
            seed_orders[col] = seed_orders[col].fillna('Unknown').astype(str).str.strip().str.title()
    seed_orders.to_sql('tiktok_orders', con=engine, if_exists='replace', index=False)

    seed_targets = pd.read_excel('tiktok_sales_practice.xlsx', sheet_name='Targets')
    seed_targets.columns = seed_targets.columns.str.strip().str.lower().str.replace(' ', '_')
    seed_targets['category'] = seed_targets['category'].str.strip().str.title()
    seed_targets.to_sql('category_targets', con=engine, if_exists='replace', index=False)

st.sidebar.header("📤 Upload New Excel File")
upload_mode = st.sidebar.radio(
    "Upload Mode",
    options=["Append (Add to existing months)", "Replace (Overwrite database)"],
    index=0
)

uploaded_file = st.sidebar.file_uploader(
    "Drop a TikTok Excel file (.xlsx) to update the database",
    type=["xlsx"]
)

if uploaded_file is not None:
    try:
        raw_orders = pd.read_excel(uploaded_file, sheet_name='Orders')
        raw_orders.columns = raw_orders.columns.str.strip().str.lower().str.replace(' ', '_')
        raw_orders = raw_orders.drop_duplicates(subset=['order_id']).copy()
        raw_orders['revenue'] = pd.to_numeric(raw_orders['revenue'], errors='coerce').fillna(0)
        raw_orders['order_date'] = pd.to_datetime(raw_orders['order_date'], format='mixed', errors='coerce')
        raw_orders = raw_orders.dropna(subset=['order_date']).copy()
        raw_orders['order_date'] = raw_orders['order_date'].dt.strftime('%Y-%m-%d')

        numeric_cols = raw_orders.select_dtypes(include=['number']).columns.tolist()
        skip_cols = set(numeric_cols + ['order_id', 'order_date'])
        for col in raw_orders.columns:
            if col not in skip_cols:
                raw_orders[col] = raw_orders[col].fillna('Unknown').astype(str).str.strip().str.title()

        if upload_mode.startswith("Append"):
            # Combine with existing database rows and remove any duplicate Order_IDs
            existing_df = pd.read_sql_query("SELECT * FROM tiktok_orders", con=engine)
            combined_df = pd.concat([existing_df, raw_orders], ignore_index=True)
            combined_df = combined_df.drop_duplicates(subset=['order_id'], keep='last')
            combined_df.to_sql('tiktok_orders', con=engine, if_exists='replace', index=False)
            st.sidebar.success(f"✅ Appended! Total database orders: {len(combined_df)}")
        else:
            raw_orders.to_sql('tiktok_orders', con=engine, if_exists='replace', index=False)
            st.sidebar.success(f"✅ Replaced! Loaded {len(raw_orders)} clean orders.")

    except Exception as e:
        st.sidebar.error(f"❌ Error processing file: {e}")

# ==========================================
# 3. LOAD DATA & SIDEBAR FILTERS
# ==========================================
orders_df = pd.read_sql_query("SELECT * FROM tiktok_orders", con=engine)
orders_df['order_date'] = pd.to_datetime(orders_df['order_date'])

st.sidebar.header("🔍 Filter Your Data")

min_date = orders_df['order_date'].min().date()
max_date = orders_df['order_date'].max().date()
date_range = st.sidebar.date_input(
    "Order Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

all_statuses = sorted(orders_df['status'].unique().tolist())
selected_statuses = st.sidebar.multiselect(
    "Order Status",
    options=all_statuses,
    default=['Completed'] if 'Completed' in all_statuses else all_statuses
)

all_regions = sorted(orders_df['region'].unique().tolist())
selected_regions = st.sidebar.multiselect(
    "Region",
    options=all_regions,
    default=all_regions
)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_raw, end_raw = date_range
    start_dt = pd.to_datetime(start_raw)
    end_dt = pd.to_datetime(end_raw)
    date_mask = (orders_df['order_date'] >= start_dt) & (orders_df['order_date'] <= end_dt)
else:
    date_mask = True

filtered_df = orders_df[
    date_mask &
    (orders_df['status'].isin(selected_statuses)) &
    (orders_df['region'].isin(selected_regions))
].copy()

# ==========================================
# 4. TOP KPI CARDS & ACCOUNT MANAGER TARGETS
# ==========================================
col1, col2, col3, col4 = st.columns(4)
total_rev = filtered_df['revenue'].sum()
total_orders = len(filtered_df)
avg_order = filtered_df['revenue'].mean() if total_orders > 0 else 0
top_source = (
    filtered_df.groupby('traffic_source')['revenue'].sum().idxmax()
    if total_orders > 0 else "N/A"
)

col1.metric("Total Revenue", f"RM {total_rev:,.2f}")
col2.metric("Total Orders", f"{total_orders:,}")
col3.metric("Avg Order Value", f"RM {avg_order:,.2f}")
col4.metric("Top Traffic Source", top_source)

st.divider()

st.subheader("🎯 Account Manager Monthly Target Progress (Completed Orders)")
target_query = """
SELECT 
    t.category,
    t.account_manager,
    t.monthly_target,
    COALESCE(SUM(o.revenue), 0) AS actual_revenue
FROM category_targets t
LEFT JOIN tiktok_orders o 
    ON t.category = o.category AND o.status = 'Completed'
GROUP BY t.category, t.account_manager, t.monthly_target
ORDER BY (COALESCE(SUM(o.revenue), 0) / t.monthly_target) DESC
"""
targets_df = pd.read_sql_query(target_query, con=engine)

target_cols = st.columns(len(targets_df))
for idx, row in targets_df.iterrows():
    pct = min(row['actual_revenue'] / row['monthly_target'], 1.0)
    raw_pct = (row['actual_revenue'] / row['monthly_target']) * 100
    with target_cols[idx]:
        st.markdown(f"**{row['account_manager']}** ({row['category']})")
        st.progress(pct)
        st.caption(f"RM {row['actual_revenue']:,.2f} / RM {row['monthly_target']:,.2f} (**{raw_pct:.1f}%**)")

st.divider()

# ==========================================
# 5. DAILY REVENUE TREND BY TRAFFIC SOURCE
# ==========================================
st.subheader("📈 Daily Revenue Trend by Traffic Source")
if not filtered_df.empty:
    daily_source_trend = (
        filtered_df.pivot_table(
            index='order_date',
            columns='traffic_source',
            values='revenue',
            aggfunc='sum',
            fill_value=0
        )
        .sort_index()
    )
    st.line_chart(daily_source_trend)
else:
    st.info("No orders match the current filter selection.")

st.divider()

# ==========================================
# 6. BREAKDOWN CHARTS & RAW DATA TABLE
# ==========================================
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.subheader("Revenue by Traffic Source")
    traffic_summary = (
        filtered_df.groupby('traffic_source')['revenue']
        .sum()
        .sort_values(ascending=False)
    )
    st.bar_chart(traffic_summary, color="#1f77b4")

with chart_col2:
    st.subheader("Revenue by Region")
    region_summary = (
        filtered_df.groupby('region')['revenue']
        .sum()
        .sort_values(ascending=False)
    )
    st.bar_chart(region_summary, color="#2ca02c")

st.subheader("Filtered Order Records")
display_df = filtered_df.copy()
display_df['order_date'] = display_df['order_date'].dt.strftime('%Y-%m-%d')
st.dataframe(display_df, use_container_width=True)

csv_data = display_df.to_csv(index=False).encode('utf-8')
st.download_button(
    label="📥 Download Filtered Data as CSV",
    data=csv_data,
    file_name="filtered_tiktok_orders.csv",
    mime="text/csv"
)
