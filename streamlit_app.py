import streamlit as st
import pandas as pd
import altair as alt
from snowflake.snowpark.context import get_active_session

session = get_active_session()

st.title("Auto Parts Predictive Analytics")

tab1, tab2 = st.tabs([":material/trending_up: Demand Forecasting", ":material/warning: Parts Failure Risk"])

with tab1:
    @st.cache_data(ttl=300)
    def load_forecasts():
        return session.sql("SELECT * FROM AUTO_PARTS_DEMO.ML.DEMAND_FORECASTS ORDER BY FORECAST_WEEK").to_pandas()

    @st.cache_data(ttl=300)
    def load_orders():
        return session.sql("""
            SELECT DATE_TRUNC('week', ORDER_DATE)::DATE AS WEEK, CATEGORY, REGION,
                   SUM(QUANTITY) AS WEEKLY_DEMAND
            FROM AUTO_PARTS_DEMO.ML.ORDERS
            WHERE ORDER_STATUS = 'Completed'
            GROUP BY 1, 2, 3
            ORDER BY 1
        """).to_pandas()

    try:
        forecasts = load_forecasts()
        orders = load_orders()
    except Exception as e:
        st.warning("Forecast data is not yet available. Please run the **Demand Forecasting** notebook first to generate predictions.")
        st.info("The notebook will create the `AUTO_PARTS_DEMO.ML.DEMAND_FORECASTS` table.")
        st.stop()

    col1, col2 = st.columns(2)
    categories = sorted(forecasts['CATEGORY'].unique())
    regions = sorted(forecasts['REGION'].unique())
    selected_cat = col1.selectbox("Category", ["All"] + categories, key="fc_cat")
    selected_reg = col2.selectbox("Region", ["All"] + regions, key="fc_reg")

    ff = forecasts.copy()
    of = orders.copy()
    if selected_cat != "All":
        ff = ff[ff['CATEGORY'] == selected_cat]
        of = of[of['CATEGORY'] == selected_cat]
    if selected_reg != "All":
        ff = ff[ff['REGION'] == selected_reg]
        of = of[of['REGION'] == selected_reg]

    weekly_fc = ff.groupby('FORECAST_WEEK').agg(
        ACTUAL=('ACTUAL_DEMAND', 'sum'), PREDICTED=('PREDICTED_DEMAND', 'sum')
    ).reset_index()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Avg weekly demand", f"{weekly_fc['ACTUAL'].mean():,.0f}")
    c2.metric("Avg predicted", f"{weekly_fc['PREDICTED'].mean():,.0f}")
    mape = ff['ABS_PCT_ERROR'].median()
    c3.metric("Median error %", f"{mape:.1f}%")
    c4.metric("Forecast rows", f"{len(ff):,}")

    st.subheader("Actual vs predicted demand")
    melted = weekly_fc.melt(id_vars='FORECAST_WEEK', value_vars=['ACTUAL', 'PREDICTED'],
                            var_name='Type', value_name='Demand')
    chart = alt.Chart(melted).mark_line(strokeWidth=2).encode(
        x=alt.X('FORECAST_WEEK:T', title='Week'),
        y=alt.Y('Demand:Q', title='Units'),
        color=alt.Color('Type:N', scale=alt.Scale(domain=['ACTUAL', 'PREDICTED'],
                         range=['#4682B4', '#FF6B6B']))
    ).properties(height=350)
    st.altair_chart(chart, use_container_width=True)

    st.subheader("Forecast accuracy by category")
    cat_acc = ff.groupby('CATEGORY').agg(
        AVG_ACTUAL=('ACTUAL_DEMAND', 'mean'),
        AVG_PREDICTED=('PREDICTED_DEMAND', 'mean'),
        MEDIAN_ERROR=('ABS_PCT_ERROR', 'median')
    ).reset_index()
    cat_melted = cat_acc.melt(id_vars='CATEGORY', value_vars=['AVG_ACTUAL', 'AVG_PREDICTED'],
                               var_name='Metric', value_name='Value')
    bar = alt.Chart(cat_melted).mark_bar().encode(
        x=alt.X('CATEGORY:N', title='Category'),
        y=alt.Y('Value:Q', title='Avg Weekly Demand'),
        color=alt.Color('Metric:N', scale=alt.Scale(domain=['AVG_ACTUAL', 'AVG_PREDICTED'],
                         range=['#4682B4', '#FF6B6B'])),
        xOffset='Metric:N'
    ).properties(height=300)
    st.altair_chart(bar, use_container_width=True)

    st.subheader("What-if: demand surge scenario")
    surge_pct = st.slider("Demand increase %", 0, 100, 20, key="surge")
    surge_cat = st.selectbox("Apply to category", categories, key="surge_cat")
    surge_df = ff.copy()
    mask = surge_df['CATEGORY'] == surge_cat
    surge_df.loc[mask, 'PREDICTED_DEMAND'] = (surge_df.loc[mask, 'PREDICTED_DEMAND'] * (1 + surge_pct/100)).round(0)
    surge_weekly = surge_df.groupby('FORECAST_WEEK').agg(
        BASELINE=('ACTUAL_DEMAND', 'sum'), SURGE_PREDICTED=('PREDICTED_DEMAND', 'sum')
    ).reset_index()
    surge_melted = surge_weekly.melt(id_vars='FORECAST_WEEK', value_vars=['BASELINE', 'SURGE_PREDICTED'],
                                      var_name='Scenario', value_name='Demand')
    surge_chart = alt.Chart(surge_melted).mark_line(strokeWidth=2).encode(
        x=alt.X('FORECAST_WEEK:T', title='Week'),
        y=alt.Y('Demand:Q', title='Units'),
        color=alt.Color('Scenario:N', scale=alt.Scale(domain=['BASELINE', 'SURGE_PREDICTED'],
                         range=['#4682B4', '#FF6B6B'])),
        strokeDash=alt.StrokeDash('Scenario:N', scale=alt.Scale(domain=['BASELINE', 'SURGE_PREDICTED'],
                                   range=[[0], [5, 5]]))
    ).properties(height=300)
    st.altair_chart(surge_chart, use_container_width=True)
    st.caption(f"Showing +{surge_pct}% demand increase on {surge_cat}")

with tab2:
    @st.cache_data(ttl=300)
    def load_risk():
        return session.sql("SELECT * FROM AUTO_PARTS_DEMO.ML.VEHICLE_RISK_SCORES").to_pandas()

    try:
        risk = load_risk()
    except Exception as e:
        st.warning("Risk score data is not yet available. Please run the **Parts Failure Prediction** notebook first to generate risk scores.")
        st.info("The notebook will create the `AUTO_PARTS_DEMO.ML.VEHICLE_RISK_SCORES` table.")
        st.stop()

    r1, r2, r3, r4 = st.columns(4)
    high = len(risk[risk['RISK_TIER'] == 'High'])
    med = len(risk[risk['RISK_TIER'] == 'Medium'])
    low = len(risk[risk['RISK_TIER'] == 'Low'])
    r1.metric("Total vehicles", f"{len(risk):,}")
    r2.metric("High risk", f"{high:,}", delta=f"{high/len(risk)*100:.1f}%", delta_color="inverse")
    r3.metric("Medium risk", f"{med:,}")
    r4.metric("Low risk", f"{low:,}")

    col_a, col_b = st.columns(2)
    risk_reg = col_a.selectbox("Region", ["All"] + sorted(risk['REGION'].unique()), key="risk_reg")
    risk_model = col_b.selectbox("Vehicle model", ["All"] + sorted(risk['VEHICLE_MODEL'].unique()), key="risk_model")

    rf = risk.copy()
    if risk_reg != "All":
        rf = rf[rf['REGION'] == risk_reg]
    if risk_model != "All":
        rf = rf[rf['VEHICLE_MODEL'] == risk_model]

    st.subheader("Risk distribution")
    tier_chart = alt.Chart(rf).mark_bar().encode(
        x=alt.X('RISK_TIER:N', title='Risk tier', sort=['Low', 'Medium', 'High']),
        y=alt.Y('count():Q', title='Vehicles'),
        color=alt.Color('RISK_TIER:N', scale=alt.Scale(
            domain=['Low', 'Medium', 'High'], range=['#2ecc71', '#f39c12', '#e74c3c']
        ))
    ).properties(height=250)
    st.altair_chart(tier_chart, use_container_width=True)

    st.subheader("Failure probability by category")
    cat_risk = rf.groupby('LIKELY_FAILURE_CATEGORY')['FAILURE_PROBABILITY'].mean().reset_index()
    cat_bar = alt.Chart(cat_risk).mark_bar(color='#e74c3c').encode(
        x=alt.X('LIKELY_FAILURE_CATEGORY:N', title='Category', sort='-y'),
        y=alt.Y('FAILURE_PROBABILITY:Q', title='Avg failure probability %')
    ).properties(height=250)
    st.altair_chart(cat_bar, use_container_width=True)

    st.subheader("High-risk vehicles requiring attention")
    high_risk = rf[rf['RISK_TIER'] == 'High'].nlargest(20, 'FAILURE_PROBABILITY')
    st.dataframe(
        high_risk[['VEHICLE_ID', 'VEHICLE_MODEL', 'MODEL_YEAR', 'CURRENT_MILEAGE',
                    'REGION', 'BRAKE_WEAR_PCT', 'BATTERY_VOLTAGE',
                    'FAILURE_PROBABILITY', 'LIKELY_FAILURE_CATEGORY']],
        column_config={
            "FAILURE_PROBABILITY": st.column_config.ProgressColumn(
                "Failure prob %", min_value=0, max_value=100, format="%.1f%%"
            ),
            "BRAKE_WEAR_PCT": st.column_config.ProgressColumn(
                "Brake wear", min_value=0, max_value=1, format="%.0f%%"
            ),
        },
        hide_index=True,
        use_container_width=True
    )

    st.subheader("Mileage vs failure probability")
    scatter = alt.Chart(rf.sample(min(1000, len(rf)))).mark_circle(size=30, opacity=0.5).encode(
        x=alt.X('CURRENT_MILEAGE:Q', title='Mileage'),
        y=alt.Y('FAILURE_PROBABILITY:Q', title='Failure probability %'),
        color=alt.Color('RISK_TIER:N', scale=alt.Scale(
            domain=['Low', 'Medium', 'High'], range=['#2ecc71', '#f39c12', '#e74c3c']
        )),
        tooltip=['VEHICLE_ID', 'VEHICLE_MODEL', 'CURRENT_MILEAGE', 'FAILURE_PROBABILITY']
    ).properties(height=350)
    st.altair_chart(scatter, use_container_width=True)
