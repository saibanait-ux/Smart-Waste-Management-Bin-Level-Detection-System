import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import math

# ============================================================
# SMART WASTE MANAGEMENT & BIN LEVEL DETECTION SYSTEM
# Educational software prototype with simulated IoT data.
# No physical ESP32, MQTT broker, GPS, email, or SMS connection.
# ============================================================

st.set_page_config(
    page_title="Smart Waste Management System",
    page_icon="♻️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ------------------------- CONFIG ----------------------------

st.markdown("""
<style>
    .block-container {padding-top: 1.3rem; padding-bottom: 2rem;}
    [data-testid="stMetric"] {
        background: rgba(128,128,128,0.08);
        border: 1px solid rgba(128,128,128,0.18);
        padding: 14px 16px;
        border-radius: 12px;
    }
    .small-muted {color: #808080; font-size: 0.86rem;}
    .status-normal {color: #15965c; font-weight: 700;}
    .status-filling {color: #c58b18; font-weight: 700;}
    .status-alert {color: #d64b4b; font-weight: 700;}
    div[data-testid="stProgressBar"] > div > div > div > div {
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

st.title("♻️ Smart Waste Management & Bin Level Detection System")
st.caption(
    "IoT-inspired monitoring, predictive collection planning and waste analytics | "
    "Educational software prototype using simulated sensor data"
)

# ---------------------- SESSION STATE -----------------------

if "bins" not in st.session_state:
    st.session_state.bins = pd.DataFrame([
        {"Bin ID": "BIN-01", "Location": "Main Gate", "Area": "North Campus",
         "Latitude": 18.5204, "Longitude": 73.8567, "Fill Level (%)": 35.0,
         "Temperature (°C)": 29.0, "Humidity (%)": 58.0, "Battery (%)": 92,
         "Last Updated": datetime.now() - timedelta(minutes=2)},
        {"Bin ID": "BIN-02", "Location": "Cafeteria", "Area": "Central Campus",
         "Latitude": 18.5210, "Longitude": 73.8575, "Fill Level (%)": 86.0,
         "Temperature (°C)": 31.0, "Humidity (%)": 64.0, "Battery (%)": 81,
         "Last Updated": datetime.now() - timedelta(minutes=4)},
        {"Bin ID": "BIN-03", "Location": "Library", "Area": "East Campus",
         "Latitude": 18.5218, "Longitude": 73.8584, "Fill Level (%)": 62.0,
         "Temperature (°C)": 28.0, "Humidity (%)": 55.0, "Battery (%)": 88,
         "Last Updated": datetime.now() - timedelta(minutes=1)},
        {"Bin ID": "BIN-04", "Location": "Sports Ground", "Area": "South Campus",
         "Latitude": 18.5195, "Longitude": 73.8570, "Fill Level (%)": 95.0,
         "Temperature (°C)": 30.0, "Humidity (%)": 61.0, "Battery (%)": 76,
         "Last Updated": datetime.now() - timedelta(minutes=3)},
        {"Bin ID": "BIN-05", "Location": "Parking Area", "Area": "West Campus",
         "Latitude": 18.5199, "Longitude": 73.8558, "Fill Level (%)": 42.0,
         "Temperature (°C)": 27.0, "Humidity (%)": 53.0, "Battery (%)": 95,
         "Last Updated": datetime.now() - timedelta(minutes=5)},
        {"Bin ID": "BIN-06", "Location": "Admin Block", "Area": "Central Campus",
         "Latitude": 18.5208, "Longitude": 73.8562, "Fill Level (%)": 78.0,
         "Temperature (°C)": 29.5, "Humidity (%)": 60.0, "Battery (%)": 84,
         "Last Updated": datetime.now() - timedelta(minutes=6)},
    ])

if "history" not in st.session_state:
    rows = []
    now = datetime.now()
    rng = np.random.default_rng(42)
    for bin_row in st.session_state.bins.to_dict("records"):
        base = float(bin_row["Fill Level (%)"])
        for i in range(24, -1, -1):
            stamp = now - timedelta(hours=i)
            level = float(np.clip(base - (24-i) * rng.uniform(0.3, 1.0), 0, 100))
            rows.append({
                "Timestamp": stamp,
                "Bin ID": bin_row["Bin ID"],
                "Fill Level (%)": level,
                "Temperature (°C)": float(bin_row["Temperature (°C)"]) + rng.normal(0, 0.8),
                "Humidity (%)": float(bin_row["Humidity (%)"]) + rng.normal(0, 2.0)
            })
    st.session_state.history = pd.DataFrame(rows)

if "acknowledged" not in st.session_state:
    st.session_state.acknowledged = set()

if "collected" not in st.session_state:
    st.session_state.collected = set()

# ----------------------- HELPERS -----------------------------

def get_status(level):
    if level > 80:
        return "Collection Required"
    if level >= 50:
        return "Filling"
    return "Normal"

def status_color(level):
    if level > 80:
        return "#d94848"
    if level >= 50:
        return "#d6a12b"
    return "#15965c"

def estimate_time_to_full(bin_id, current_level):
    hist = st.session_state.history
    data = hist[hist["Bin ID"] == bin_id].sort_values("Timestamp").tail(8)
    if len(data) < 2:
        return None, None
    first = data.iloc[0]
    last = data.iloc[-1]
    elapsed = (last["Timestamp"] - first["Timestamp"]).total_seconds() / 3600
    if elapsed <= 0:
        return None, None
    rate = (float(last["Fill Level (%)"]) - float(first["Fill Level (%)"])) / elapsed
    if rate <= 0.05:
        return rate, None
    hours = max(0, (100 - current_level) / rate)
    return rate, hours

def add_history_snapshot():
    now = datetime.now()
    records = []
    for row in st.session_state.bins.to_dict("records"):
        records.append({
            "Timestamp": now,
            "Bin ID": row["Bin ID"],
            "Fill Level (%)": float(row["Fill Level (%)"]),
            "Temperature (°C)": float(row["Temperature (°C)"]),
            "Humidity (%)": float(row["Humidity (%)"])
        })
    st.session_state.history = pd.concat(
        [st.session_state.history, pd.DataFrame(records)],
        ignore_index=True
    )

def simulate_update():
    df = st.session_state.bins.copy()
    rng = np.random.default_rng()
    for idx in df.index:
        df.loc[idx, "Fill Level (%)"] = float(np.clip(
            df.loc[idx, "Fill Level (%)"] + rng.uniform(-1.5, 4.0), 0, 100
        ))
        df.loc[idx, "Temperature (°C)"] = round(float(np.clip(
            df.loc[idx, "Temperature (°C)"] + rng.normal(0, 0.6), 18, 45
        )), 1)
        df.loc[idx, "Humidity (%)"] = round(float(np.clip(
            df.loc[idx, "Humidity (%)"] + rng.normal(0, 1.5), 20, 95
        )), 1)
        df.loc[idx, "Battery (%)"] = int(np.clip(
            df.loc[idx, "Battery (%)"] - rng.choice([0, 0, 0, 1]), 5, 100
        ))
        df.loc[idx, "Last Updated"] = datetime.now()
    st.session_state.bins = df
    add_history_snapshot()

def reset_bin(bin_id):
    df = st.session_state.bins.copy()
    idx = df.index[df["Bin ID"] == bin_id]
    if len(idx):
        df.loc[idx[0], "Fill Level (%)"] = 0.0
        df.loc[idx[0], "Last Updated"] = datetime.now()
        st.session_state.bins = df
        st.session_state.collected.discard(bin_id)
        st.session_state.acknowledged.discard(bin_id)
        add_history_snapshot()

# ------------------------- SIDEBAR ---------------------------

st.sidebar.title("♻️ Smart Waste")
st.sidebar.caption("Prototype navigation")
page = st.sidebar.radio(
    "Choose a section",
    [
        "Home Dashboard",
        "Live Bin Monitoring",
        "Bin Map & Locations",
        "Alerts & Acknowledgment",
        "Collection Route Planning",
        "Waste Analytics",
        "Historical Monitoring",
        "IoT & MQTT Monitoring",
        "Testing & Validation",
        "System Configuration & About"
    ]
)

st.sidebar.divider()
st.sidebar.markdown("**Prototype controls**")
if st.sidebar.button("🔄 Simulate New Sensor Readings", use_container_width=True):
    simulate_update()
    st.sidebar.success("Simulated readings updated.")

if st.sidebar.button("↩️ Reset Sample Data", use_container_width=True):
    st.session_state.clear()
    st.rerun()

st.sidebar.caption("Data is simulated. No live ESP32 or cloud connection is active.")

# ----------------------- DERIVED DATA -------------------------

bins = st.session_state.bins.copy()
bins["Status"] = bins["Fill Level (%)"].apply(get_status)
bins["Status Color"] = bins["Fill Level (%)"].apply(status_color)
bins["Alert"] = bins["Fill Level (%)"].apply(lambda x: "Yes" if x > 80 else "No")

total_bins = len(bins)
normal_count = int((bins["Fill Level (%)"] < 50).sum())
filling_count = int(((bins["Fill Level (%)"] >= 50) & (bins["Fill Level (%)"] <= 80)).sum())
alert_count = int((bins["Fill Level (%)"] > 80).sum())
avg_fill = float(bins["Fill Level (%)"].mean()) if total_bins else 0
low_battery = int((bins["Battery (%)"] < 25).sum())

# ----------------------- PAGE: HOME ---------------------------

if page == "Home Dashboard":
    st.subheader("Campus Waste Monitoring Overview")
    st.write("Monitor bin conditions, collection requirements and system health from one place.")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Bins", total_bins)
    c2.metric("Average Fill Level", f"{avg_fill:.1f}%")
    c3.metric("Collection Required", alert_count)
    c4.metric("Low Battery Bins", low_battery)

    st.markdown("### Bin Status Summary")
    a, b, c = st.columns(3)
    a.metric("Normal", normal_count)
    b.metric("Filling", filling_count)
    c.metric("Above 80%", alert_count)

    left, right = st.columns([1.3, 1])
    with left:
        fig = px.bar(
            bins.sort_values("Fill Level (%)", ascending=False),
            x="Bin ID", y="Fill Level (%)", color="Status",
            color_discrete_map={
                "Normal": "#15965c",
                "Filling": "#d6a12b",
                "Collection Required": "#d94848"
            },
            title="Current Fill Level by Bin",
            hover_data=["Location", "Area"]
        )
        fig.add_hline(y=80, line_dash="dash", line_color="red",
                      annotation_text="80% alert threshold")
        fig.update_layout(yaxis_range=[0, 105], height=370)
        st.plotly_chart(fig, use_container_width=True)
    with right:
        status_df = pd.DataFrame({
            "Status": ["Normal", "Filling", "Collection Required"],
            "Bins": [normal_count, filling_count, alert_count]
        })
        fig2 = px.pie(
            status_df, names="Status", values="Bins", hole=0.55,
            color="Status",
            color_discrete_map={
                "Normal": "#15965c",
                "Filling": "#d6a12b",
                "Collection Required": "#d94848"
            },
            title="Bin Status Distribution"
        )
        fig2.update_layout(height=370)
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("### Priority Bins")
    priority = bins[bins["Fill Level (%)"] > 80].sort_values(
        "Fill Level (%)", ascending=False
    )
    if priority.empty:
        st.success("No bins currently exceed the 80% collection threshold.")
    else:
        st.dataframe(
            priority[["Bin ID", "Location", "Fill Level (%)", "Status", "Battery (%)"]],
            use_container_width=True, hide_index=True
        )

    st.caption("Sample campus records and readings are simulated for demonstration.")

# ----------------------- PAGE: LIVE MONITORING ----------------

elif page == "Live Bin Monitoring":
    st.subheader("Live Bin Level Monitoring")
    st.write("Review the latest simulated sensor readings for each registered bin.")

    selected = st.selectbox("Select a bin", bins["Bin ID"].tolist())
    row = bins[bins["Bin ID"] == selected].iloc[0]

    x1, x2, x3, x4 = st.columns(4)
    x1.metric("Fill Level", f"{row['Fill Level (%)']:.1f}%")
    x2.metric("Temperature", f"{row['Temperature (°C)']:.1f} °C")
    x3.metric("Humidity", f"{row['Humidity (%)']:.1f}%")
    x4.metric("Battery", f"{row['Battery (%)']}%")

    gauge = go.Figure(go.Indicator(
        mode="gauge+number",
        value=float(row["Fill Level (%)"]),
        number={"suffix": "%"},
        title={"text": f"{selected} — {row['Location']}"},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": status_color(row["Fill Level (%)"])},
            "steps": [
                {"range": [0, 50], "color": "rgba(21,150,92,0.18)"},
                {"range": [50, 80], "color": "rgba(214,161,43,0.20)"},
                {"range": [80, 100], "color": "rgba(217,72,72,0.20)"}
            ],
            "threshold": {
                "line": {"color": "red", "width": 4},
                "thickness": 0.8, "value": 80
            }
        }
    ))
    gauge.update_layout(height=330, margin=dict(l=25, r=25, t=65, b=15))
    st.plotly_chart(gauge, use_container_width=True)

    st.markdown("### Bin Details")
    st.write(f"**Location:** {row['Location']} | **Area:** {row['Area']}")
    st.write(f"**Status:** {row['Status']}")
    st.write(f"**Last updated:** {row['Last Updated'].strftime('%d %b %Y, %I:%M:%S %p')}")

    rate, hours = estimate_time_to_full(selected, float(row["Fill Level (%)"]))
    if hours is not None:
        st.info(f"Estimated time to full: approximately {hours:.1f} hours, based on recent simulated readings.")
    else:
        st.caption("Time-to-full estimate is unavailable until a positive fill trend is available.")

    st.markdown("### All Bin Readings")
    st.dataframe(
        bins[["Bin ID", "Location", "Fill Level (%)", "Temperature (°C)",
              "Humidity (%)", "Battery (%)", "Status", "Last Updated"]],
        use_container_width=True, hide_index=True
    )

# ----------------------- PAGE: MAP ----------------------------

elif page == "Bin Map & Locations":
    st.subheader("Campus Bin Location Map")
    st.write("Map markers represent the sample coordinates assigned to each simulated bin.")

    map_df = bins.copy()
    map_df["Marker Size"] = 18
    map_df["Map Status"] = map_df["Status"]
    fig = px.scatter_mapbox(
        map_df,
        lat="Latitude", lon="Longitude",
        color="Status",
        size="Marker Size",
        hover_name="Bin ID",
        hover_data={
            "Location": True, "Fill Level (%)": ":.1f",
            "Area": True, "Latitude": False, "Longitude": False,
            "Marker Size": False, "Map Status": False
        },
        color_discrete_map={
            "Normal": "#15965c",
            "Filling": "#d6a12b",
            "Collection Required": "#d94848"
        },
        zoom=14,
        height=560,
        mapbox_style="open-street-map"
    )
    fig.update_layout(
        mapbox_center={
            "lat": float(map_df["Latitude"].mean()),
            "lon": float(map_df["Longitude"].mean())
        },
        margin=dict(l=0, r=0, t=10, b=0),
        legend_title_text="Bin Status"
    )
    st.plotly_chart(fig, use_container_width=True)
    st.caption("The map uses illustrative Pune-area coordinates for the prototype. They are not verified installation locations.")

    st.markdown("### Location Register")
    st.dataframe(
        bins[["Bin ID", "Location", "Area", "Latitude", "Longitude",
              "Fill Level (%)", "Status"]],
        use_container_width=True, hide_index=True
    )

# ----------------------- PAGE: ALERTS -------------------------

elif page == "Alerts & Acknowledgment":
    st.subheader("Waste Collection Alerts")
    st.write("Bins above the configured threshold are listed for staff attention.")

    threshold = st.slider("Alert threshold (%)", 50, 100, 80)
    alert_bins = bins[bins["Fill Level (%)"] > threshold].sort_values(
        "Fill Level (%)", ascending=False
    )

    st.metric("Active alerts", len(alert_bins))
    if alert_bins.empty:
        st.success("No active alerts at the selected threshold.")
    else:
        for _, row in alert_bins.iterrows():
            bid = row["Bin ID"]
            with st.container(border=True):
                col1, col2, col3 = st.columns([2, 1, 1])
                col1.markdown(f"**⚠️ {bid} — {row['Location']}**")
                col1.write(f"Fill level: **{row['Fill Level (%)']:.1f}%**")
                col2.metric("Priority", "Urgent" if row["Fill Level (%)"] >= 95 else "High")
                if bid in st.session_state.acknowledged:
                    col3.success("Acknowledged")
                elif col3.button("Acknowledge", key=f"ack_{bid}"):
                    st.session_state.acknowledged.add(bid)
                    st.rerun()

    st.markdown("### Alert Rules")
    st.write("- Below 50%: Normal monitoring.")
    st.write("- 50–80%: Filling; display status on dashboard.")
    st.write("- Above 80%: Collection alert.")
    st.write("- Acknowledgment records staff action in this browser session.")

    st.warning("Email, SMS, MQTT notifications and physical buzzer/LED actions are not connected in this prototype.")

# ----------------------- PAGE: ROUTE PLANNING -----------------

elif page == "Collection Route Planning":
    st.subheader("Collection Route Planning")
    st.write("Create a collection list from bins that exceed the selected fill threshold.")

    threshold = st.slider("Collection threshold (%)", 50, 100, 80, key="route_threshold")
    route_df = bins[bins["Fill Level (%)"] > threshold].copy()
    route_df = route_df.sort_values("Fill Level (%)", ascending=False)

    st.metric("Bins selected for collection", len(route_df))
    if route_df.empty:
        st.success("No bins currently require collection at this threshold.")
    else:
        route_df.insert(0, "Stop", range(1, len(route_df) + 1))
        st.dataframe(
            route_df[["Stop", "Bin ID", "Location", "Area", "Fill Level (%)",
                      "Latitude", "Longitude"]],
            use_container_width=True, hide_index=True
        )
        st.info("This is a priority-ordered stop list, not a road-network optimized route. Real route optimization requires routing data and vehicle constraints.")

        route_map = px.scatter_mapbox(
            route_df,
            lat="Latitude", lon="Longitude",
            color="Fill Level (%)",
            size="Fill Level (%)",
            hover_name="Bin ID",
            hover_data=["Location", "Stop"],
            color_continuous_scale=["#d6a12b", "#d94848"],
            zoom=14, height=430,
            mapbox_style="open-street-map"
        )
        route_map.update_layout(
            mapbox_center={
                "lat": float(route_df["Latitude"].mean()),
                "lon": float(route_df["Longitude"].mean())
            },
            margin=dict(l=0, r=0, t=10, b=0)
        )
        st.plotly_chart(route_map, use_container_width=True)

        csv = route_df[["Stop", "Bin ID", "Location", "Area", "Fill Level (%)",
                        "Latitude", "Longitude"]].to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download Collection List (CSV)",
            data=csv,
            file_name="smart_waste_collection_route.csv",
            mime="text/csv"
        )

# ----------------------- PAGE: ANALYTICS ----------------------

elif page == "Waste Analytics":
    st.subheader("Waste Generation & Predictive Analytics")
    st.write("Analyze fill-level patterns and estimate when bins may reach capacity.")

    hist = st.session_state.history.copy()
    selected_bin = st.selectbox("Choose bin for analysis", bins["Bin ID"].tolist(), key="analytics_bin")
    data = hist[hist["Bin ID"] == selected_bin].sort_values("Timestamp")

    fig = px.line(
        data, x="Timestamp", y="Fill Level (%)",
        markers=True, title=f"Fill-Level Trend — {selected_bin}"
    )
    fig.add_hline(y=80, line_dash="dash", line_color="orange",
                  annotation_text="Collection alert threshold")
    fig.update_layout(height=370, yaxis_range=[0, 105])
    st.plotly_chart(fig, use_container_width=True)

    current = bins[bins["Bin ID"] == selected_bin].iloc[0]
    rate, hours = estimate_time_to_full(selected_bin, float(current["Fill Level (%)"]))
    col1, col2, col3 = st.columns(3)
    col1.metric("Current Fill", f"{current['Fill Level (%)']:.1f}%")
    col2.metric("Recent Fill Rate", f"{rate:.2f}%/hour" if rate is not None else "Unavailable")
    col3.metric("Estimated Time to Full", f"{hours:.1f} hrs" if hours is not None else "Unavailable")

    st.markdown("### Comparative Bin Analytics")
    comp = bins[["Bin ID", "Fill Level (%)", "Temperature (°C)", "Humidity (%)"]]
    fig2 = px.bar(
        comp, x="Bin ID", y="Fill Level (%)",
        color="Fill Level (%)", color_continuous_scale=["#15965c", "#d6a12b", "#d94848"],
        title="Fill Level Comparison"
    )
    fig2.update_layout(height=350, yaxis_range=[0, 105])
    st.plotly_chart(fig2, use_container_width=True)

    st.markdown("### Environmental Readings")
    env = bins.melt(
        id_vars=["Bin ID"],
        value_vars=["Temperature (°C)", "Humidity (%)"],
        var_name="Measurement", value_name="Value"
    )
    fig3 = px.bar(env, x="Bin ID", y="Value", color="Measurement",
                  barmode="group", title="Temperature and Humidity by Bin")
    fig3.update_layout(height=350)
    st.plotly_chart(fig3, use_container_width=True)

    st.caption("Predictions use a simple recent linear trend and are illustrative, not guaranteed collection forecasts.")

# ----------------------- PAGE: HISTORY ------------------------

elif page == "Historical Monitoring":
    st.subheader("Historical Sensor Monitoring")
    hist = st.session_state.history.copy()
    if hist.empty:
        st.info("No history is available yet.")
    else:
        choices = ["All Bins"] + bins["Bin ID"].tolist()
        chosen = st.selectbox("Select bin history", choices)
        if chosen != "All Bins":
            hist = hist[hist["Bin ID"] == chosen]
        fig = px.line(
            hist, x="Timestamp", y="Fill Level (%)",
            color="Bin ID", markers=True,
            title="Historical Bin Fill-Level Readings"
        )
        fig.update_layout(height=430, yaxis_range=[0, 105])
        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(
            hist.sort_values("Timestamp", ascending=False),
            use_container_width=True, hide_index=True
        )
        hist_csv = hist.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download Sensor History (CSV)",
            data=hist_csv,
            file_name="smart_waste_sensor_history.csv",
            mime="text/csv"
        )

# ----------------------- PAGE: IOT MQTT -----------------------

elif page == "IoT & MQTT Monitoring":
    st.subheader("IoT Sensor & MQTT Monitoring")
    st.write("This page documents the planned ESP32-to-cloud communication structure.")

    st.markdown("### Proposed MQTT topics")
    topics = pd.DataFrame([
        {"Bin ID": bid, "Data Topic": f"smartbin/{bid.lower()}/data",
         "Alert Topic": f"smartbin/{bid.lower()}/alert"}
        for bid in bins["Bin ID"]
    ])
    st.dataframe(topics, use_container_width=True, hide_index=True)

    st.markdown("### Example MQTT JSON payload")
    sample = {
        "bin_id": "bin01",
        "level": 85.0,
        "temp": 29.5,
        "hum": 62.0,
        "latitude": 18.5204,
        "longitude": 73.8567
    }
    st.code(pd.Series(sample).to_json(indent=2), language="json")

    st.markdown("### Proposed architecture")
    st.code(
        "HC-SR04 + DHT11 -> ESP32 -> Wi-Fi -> MQTT Broker\n"
        "MQTT: smartbin/{id}/data\n"
        "MQTT: smartbin/{id}/alert\n"
        "Cloud storage -> Analytics -> Dashboard -> Staff alerts",
        language="text"
    )

    st.markdown("### Hardware and integration notes")
    st.write("- HC-SR04 ECHO must be reduced to a safe 3.3V logic level before ESP32 GPIO input.")
    st.write("- Use calibrated empty/full distances for fill percentage.")
    st.write("- Validate DHT readings and ultrasonic timeouts before publishing.")
    st.write("- Use authenticated TLS MQTT for production; public brokers are for demonstrations only.")
    st.write("- ThingSpeak free channels generally require at least 15 seconds between updates; verify the current plan limits before deployment.")
    st.warning("No MQTT connection is active. The displayed topics and payload are examples only.")

# ----------------------- PAGE: TESTING ------------------------

elif page == "Testing & Validation":
    st.subheader("Testing & Validation")
    st.write("Use the controls below to check the distance-to-fill calculation and alert threshold.")

    empty_distance = st.number_input("Empty bin distance (cm)", min_value=5.0, max_value=200.0, value=30.0, step=1.0)
    full_distance = st.number_input("Full bin distance (cm)", min_value=1.0, max_value=empty_distance - 1.0, value=5.0, step=1.0)
    measured_distance = st.slider(
        "Simulated measured distance (cm)",
        min_value=float(full_distance),
        max_value=float(empty_distance),
        value=15.0,
        step=0.5
    )
    calculated = ((empty_distance - measured_distance) / (empty_distance - full_distance)) * 100
    calculated = float(np.clip(calculated, 0, 100))
    c1, c2 = st.columns(2)
    c1.metric("Calculated Fill Level", f"{calculated:.1f}%")
    c2.metric("Bin Status", get_status(calculated))

    st.markdown("### Distance calibration test table")
    distances = np.arange(full_distance, empty_distance + 0.01, 5.0)
    test_rows = []
    for d in distances:
        fill = ((empty_distance - d) / (empty_distance - full_distance)) * 100
        test_rows.append({"Test Distance (cm)": round(float(d), 1),
                          "Calculated Fill (%)": round(float(np.clip(fill, 0, 100)), 1)})
    st.dataframe(pd.DataFrame(test_rows), use_container_width=True, hide_index=True)

    st.markdown("### Measurement error calculator")
    actual = st.number_input("Actual test distance (cm)", min_value=0.0, value=15.0, step=0.5, key="actual")
    measured = st.number_input("Measured sensor distance (cm)", min_value=0.0, value=14.0, step=0.5, key="measured")
    error = abs(actual - measured)
    st.metric("Absolute Error", f"{error:.2f} cm")
    if error < 2:
        st.success("This sample is within the project's target of less than 2 cm error.")
    else:
        st.warning("This sample exceeds the project's target of less than 2 cm error.")

    st.markdown("### Validation checklist")
    checks = [
        "Ultrasonic sensor tested at known distances",
        "Fill-level calibration checked",
        "Unstable readings and false triggers investigated",
        "MQTT data delivery tested",
        "Alert timing verified",
        "Battery endurance tested for more than seven days",
        "Outdoor enclosure and moisture protection tested"
    ]
    for item in checks:
        st.checkbox(item, key=f"test_{item}")
    st.caption("Checking an item here is a manual record only; it does not prove a physical test was performed.")

# ----------------------- PAGE: CONFIGURATION ------------------

elif page == "System Configuration & About":
    st.subheader("System Configuration")
    st.write("Adjust demonstration settings and review the project's architecture.")

    alert_limit = st.number_input(
        "Display alert threshold (%)",
        min_value=50, max_value=100, value=80, step=1
    )
    st.caption("The main monitoring pages use the default 80% threshold. Individual alert and route pages allow their own threshold selection.")

    st.markdown("### Project information")
    st.markdown("""
    **Project:** Smart Waste Management & Bin Level Detection System

    **Objective:** Monitor waste-bin fill levels, display bin status, identify collection requirements and estimate time to full.

    **Prototype implementation:**
    - Python
    - Streamlit
    - Pandas and NumPy
    - Plotly visualizations
    - Simulated ultrasonic and DHT sensor readings

    **Planned hardware integration:**
    - ESP32 Wi-Fi microcontroller
    - HC-SR04 ultrasonic sensor
    - DHT11 temperature and humidity sensor
    - MQTT / HTTP communication
    - ThingSpeak or AWS IoT cloud services
    - Solar-assisted battery power
    """)

    st.markdown("### Project facts and industry relevance")
    st.write("- Smart waste monitoring supports data-driven collection and cleaner public spaces.")
    st.write("- Predictive collection can help reduce unnecessary pickup trips.")
    st.write("- Applications include smart cities, campuses, corporate facilities and public events.")
    st.write("- Industry examples include Bigbelly, Ecube Labs and Enevo.")

    st.markdown("### Important prototype limitations")
    st.warning(
        "This application is an educational software prototype. Sensor values, bin locations, "
        "battery levels, alerts and historical readings are simulated. It is not connected to "
        "physical ESP32 devices, MQTT, ThingSpeak, AWS, email, SMS, GPS or a real collection fleet."
    )

    st.markdown("### Project architecture")
    st.code(
        "Smart Bin -> HC-SR04 -> ESP32 -> Wi-Fi -> MQTT / HTTP\n"
        "-> Cloud Storage -> Analytics -> Dashboard -> Alerts\n"
        "Current implementation: Simulated data -> Streamlit dashboard",
        language="text"
    )

# ------------------------- FOOTER -----------------------------

st.divider()
st.caption(
    "Smart Waste Management & Bin Level Detection System | "
    "Educational prototype | Simulated data only"
)
