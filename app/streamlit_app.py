"""Snowflake usage review: read-only Streamlit in Snowflake app over SNOWFLAKE.ACCOUNT_USAGE."""

import os
import sys

import altair as alt
import pandas as pd
import streamlit as st
from snowflake.snowpark.context import get_active_session

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shared.sqltemplates import load  # noqa: E402

st.set_page_config(page_title="Snowflake usage review", layout="wide")
session = get_active_session()


@st.cache_data(ttl=1800, show_spinner="Querying usage history...")
def run(sql: str) -> pd.DataFrame:
    df = session.sql(sql).to_pandas()
    df.columns = df.columns.str.lower()
    return df


with st.sidebar:
    st.header("Window")
    days = st.selectbox("Look-back (days)", [30, 90, 365], index=0)
    top_n = st.slider("Top warehouses", 3, 10, 7)
    st.caption("ACCOUNT_USAGE views lag up to about 3 hours.")

now = pd.Timestamp.now(tz="UTC").floor("h").tz_localize(None)
end = now.strftime("%Y-%m-%d %H:%M:%S")
start = (now - pd.Timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")

top = run(load("top_warehouses", start, end, top_n=top_n))
warehouses = top["warehouse_name"].tolist()
if not warehouses:
    st.info("No warehouse activity in this window.")
    st.stop()

st.title("Snowflake usage review")
st.caption(f"Window: {start} to {end} (UTC). Warehouses: top {len(warehouses)} by compute credits.")

overview_tab, warehouse_tab, workload_tab, safety_tab = st.tabs(
    ["Overview", "Warehouses", "Workloads", "Safety net"]
)

with overview_tab:
    monthly = run(load("monthly_by_warehouse", start, end, warehouses))
    services = run(load("services_monthly", start, end))
    total = monthly["credits"].sum()
    top_share = top["credits"].iloc[0] / top["credits"].sum() * 100
    c1, c2, c3 = st.columns(3)
    c1.metric("Warehouse compute credits", f"{total:,.0f}")
    c2.metric("Top warehouse share", f"{top_share:.0f}%", top["warehouse_name"].iloc[0])
    c3.metric("Non-warehouse services (credits)", f"{services['credits'].sum():,.0f}")

    st.subheader("Monthly compute credits by warehouse")
    st.altair_chart(
        alt.Chart(monthly)
        .mark_bar()
        .encode(
            x=alt.X("month:T", title="Month"),
            y=alt.Y("credits:Q", title="Credits", stack=True),
            color=alt.Color("warehouse_name:N", title="Warehouse"),
            tooltip=["month:T", "warehouse_name:N", alt.Tooltip("credits:Q", format=",.1f")],
        )
        .properties(height=380),
        use_container_width=True,
    )

    st.subheader("Non-warehouse services by month")
    if services.empty:
        st.caption("No non-warehouse service credits in this window.")
    else:
        st.altair_chart(
            alt.Chart(services)
            .mark_bar()
            .encode(
                x=alt.X("month:T", title="Month"),
                y=alt.Y("credits:Q", stack=True),
                color="service_type:N",
                tooltip=["month:T", "service_type:N", alt.Tooltip("credits:Q", format=",.1f")],
            )
            .properties(height=300),
            use_container_width=True,
        )

with warehouse_tab:
    selected = st.selectbox("Warehouse", warehouses)
    heat = run(load("warehouse_heatmap", start, end, warehouses))
    heat = heat[heat["warehouse_name"] == selected].copy()
    heat["avg_credits"] = heat["credits"] / heat["days"].clip(lower=1)
    st.subheader("Average credits per hour, by weekday and hour (Eastern time)")
    st.caption("Weekday 1 = Monday. Darker means more credits on average for that hour.")
    st.altair_chart(
        alt.Chart(heat)
        .mark_rect()
        .encode(
            x=alt.X("hr:O", title="Hour of day (ET)"),
            y=alt.Y("dow:O", title="Weekday (ISO)"),
            color=alt.Color("avg_credits:Q", scale=alt.Scale(scheme="blues"), title="Credits"),
            tooltip=["dow", "hr", alt.Tooltip("avg_credits:Q", format=".2f")],
        )
        .properties(height=260),
        use_container_width=True,
    )

    load_df = run(load("warehouse_load", start, end, warehouses))
    load_df = load_df[load_df["warehouse_name"] == selected]
    st.subheader("Statements per hour and share that waited over 1 second for capacity")
    st.altair_chart(
        alt.Chart(load_df)
        .mark_bar(color="#29b5e8")
        .encode(
            x=alt.X("hr:O", title="Hour of day (ET)"),
            y=alt.Y("pct_queued_over_1s:Q", title="% waited over 1 second"),
            tooltip=["hr", "statements", "pct_queued_over_1s"],
        )
        .properties(height=240),
        use_container_width=True,
    )
    st.caption(
        "Waiting is a sizing signal: sustained waiting points to more capacity or clusters, "
        "while low waiting with low credits points to a smaller size or shorter auto-suspend."
    )

with workload_tab:
    wl = run(load("workload_patterns", start, end, warehouses))
    summary = (
        wl.groupby("workload", as_index=False)
        .agg(credits=("credits", "sum"), statements=("statements", "sum"), months=("month", "nunique"))
        .sort_values("credits", ascending=False)
    )
    st.subheader("Top workloads by attributed credits")
    st.caption(
        "Attributed credits exclude idle warehouse time, so they sum to less than the metered bill. "
        "Stored procedure and dbt credits sit on child statements."
    )
    st.dataframe(summary.head(25), use_container_width=True, hide_index=True)

    top_names = summary.head(10)["workload"].tolist()
    by_month = wl[wl["workload"].isin(top_names)].groupby(["month", "workload"], as_index=False)["credits"].sum()
    st.subheader("Top 10 workloads by month")
    st.altair_chart(
        alt.Chart(by_month)
        .mark_bar()
        .encode(
            x=alt.X("month:T", title="Month"),
            y=alt.Y("credits:Q", stack=True),
            color=alt.Color("workload:N", legend=alt.Legend(labelLimit=400)),
            tooltip=["month:T", "workload:N", alt.Tooltip("credits:Q", format=",.1f")],
        )
        .properties(height=380),
        use_container_width=True,
    )

with safety_tab:
    st.subheader("Set up a safety net")
    st.markdown(
        "This app is read-only. Run the statements below in your account when you are ready. "
        "Adjust the names, limits and recipients first."
    )
    st.markdown("**Resource monitor on a warehouse that should not run away**")
    st.code(
        """CREATE RESOURCE MONITOR rm_example
  WITH CREDIT_QUOTA = 500
  FREQUENCY = MONTHLY
  START_TIMESTAMP = IMMEDIATELY
  TRIGGERS ON 75 PERCENT DO NOTIFY
           ON 90 PERCENT DO NOTIFY
           ON 100 PERCENT DO SUSPEND;

ALTER WAREHOUSE <warehouse_name> SET RESOURCE_MONITOR = rm_example;""",
        language="sql",
    )
    st.markdown("**Custom budget for a team or pipeline**")
    st.code(
        """CREATE SNOWFLAKE.CORE.BUDGET team_budget();
CALL team_budget!SET_SPENDING_LIMIT(3000);
CALL team_budget!ADD_RESOURCE(
  SYSTEM$REFERENCE('WAREHOUSE', '<warehouse_name>', 'SESSION', 'APPLYBUDGET'));""",
        language="sql",
    )
    st.markdown(
        "Docs: [Budgets](https://docs.snowflake.com/en/user-guide/budgets), "
        "[Resource monitors](https://docs.snowflake.com/en/user-guide/resource-monitors), "
        "[Cost anomalies](https://docs.snowflake.com/en/user-guide/cost-anomalies), "
        "[Alerts](https://docs.snowflake.com/en/user-guide/alerts)."
    )
