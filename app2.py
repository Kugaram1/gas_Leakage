# app.py
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from streamlit_autorefresh import st_autorefresh
import os

from helpers import init_state
from auto_random_reading_generator import add_random_reading
from db import clear_all_readings, upsert_slave
from pymongo import MongoClient

# Initialize session state first
st.set_page_config(page_title="Gas Leakage Monitoring", layout="wide")

# Connect to MongoDB (with error handling)
@st.cache_resource
def get_mongodb_connection():
    try:
        # Better practice: use environment variables for credentials
        uri = os.getenv("MONGODB_URI", "mongodb+srv://e22330_db_user:gasleak123@cluster0.kekeg0h.mongodb.net/myDatabase?retryWrites=true&w=majority&appName=Cluster0")
        client = MongoClient(uri)
        # Test the connection
        client.admin.command('ping')
        return client
    except Exception as e:
        st.error(f"Failed to connect to MongoDB: {e}")
        return None

# Get MongoDB connection
client = get_mongodb_connection()

if client:
    # Access database and collection
    db = client["myDatabase"]
    collection = db["myCollection"]
    
    # Only insert test document if collection is empty
    if collection.count_documents({}) == 0:
        collection.insert_one({"name": "Shathu", "role": "Student"})
    
    # Read documents (for debugging)
    st.write("MongoDB Documents:")
    for doc in collection.find():
        st.write(doc)

# reload every 5 seconds
st_autorefresh(interval=5000, key="auto_refresh")

# initialize session state (loads DB entries if present)
init_state(load_from_db=True, recent_limit=1000)

# add a simulated reading on each run (auto-refresh will rerun app)
add_random_reading()

# --- Rest of your code remains the same ---
# --- Sidebar controls ---
with st.sidebar:
    st.header("Configuration")
    for g in ["CO", "LPG", "H2", "NH3"]:
        st.write(f"{g} thresholds")
        st.session_state.thresholds[g]["warning"] = st.number_input(
            f"{g} Warning (ppm)",
            min_value=0.0,
            value=float(st.session_state.thresholds[g]["warning"])
        )
        st.session_state.thresholds[g]["alarm"] = st.number_input(
            f"{g} Alarm (ppm)",
            min_value=0.0,
            value=float(st.session_state.thresholds[g]["alarm"])
        )

    st.write("---")
    new_id = st.text_input("New slave ID (e.g. S-04)")
    new_name = st.text_input("New slave name")
    new_loc = st.text_input("Location")

    if st.button("Add slave"):
        if not new_id:
            st.error("Provide an ID for new slave")
        else:
            slave = {
                "id": new_id,
                "name": new_name or new_id,
                "active": True,
                "last_values": {g: 0.0 for g in ["CO", "LPG", "H2", "NH3"]},
                "location": new_loc or "Unknown"
            }
            # save to DB and session state
            try:
                upsert_slave(slave)
                st.session_state.slaves.append(slave)
                st.success(f"Added slave {new_id}")
            except Exception as e:
                st.error(f"DB error: {e}")

    st.write("---")
    if st.button("Clear simulated readings (DB + in-memory)"):
        clear_all_readings()
        st.session_state.readings = pd.DataFrame(columns=["ts", "slave_id", "gas", "ppm"])
        st.success("Cleared readings")

    st.markdown("Built for demo — replace simulation with MQTT / HTTP webhooks to push real sensor data.")

# --- Top KPIs ---
st.title("Gas Leakage Monitoring Dashboard")

if st.session_state.readings.empty:
    last_ppm = 0.0
    avg_ppm = 0.0
    max_ppm = 0.0
else:
    last_row = st.session_state.readings.sort_values("ts").iloc[-1]
    last_ppm = float(last_row["ppm"])
    avg_ppm = float(st.session_state.readings["ppm"].mean())
    max_ppm = float(st.session_state.readings["ppm"].max())

active_count = sum(1 for s in st.session_state.slaves if s.get("active", False))
slave_count = len(st.session_state.slaves)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Last reading (ppm)", f"{last_ppm:.2f}")
col2.metric("Avg (ppm)", f"{avg_ppm:.2f}")
col3.metric("Max (ppm)", f"{max_ppm:.2f}")
col4.metric("Active slaves", f"{active_count} / {slave_count}")

st.markdown("---")

# --- Main layout ---
left, right = st.columns((2, 1))

with left:
    st.subheader("Time series: Gas concentration (ppm)")
    if not st.session_state.readings.empty:
        df = st.session_state.readings.copy()
        df["ts"] = pd.to_datetime(df["ts"])
        df = df.sort_values("ts")
        fig_line = px.line(
            df, x="ts", y="ppm", color="gas",
            line_group="slave_id", hover_data=["slave_id"],
            title="Gas concentration over time"
        )
        st.plotly_chart(fig_line, use_container_width=True)
    else:
        st.info("No readings yet — waiting for simulation")

    st.subheader("Per-slave recent readings")
    slave_rows = []
    for s in st.session_state.slaves:
        slave_info = {"id": s["id"], "name": s.get("name", s["id"]),
                      "active": s.get("active", True), "location": s.get("location", "")}
        for g in ["CO", "LPG", "H2", "NH3"]:
            slave_info[g] = s.get("last_values", {}).get(g, 0.0)
        slave_rows.append(slave_info)
    df_slaves = pd.DataFrame(slave_rows)
    st.dataframe(df_slaves)

with right:
    st.subheader("Live gauge (latest gas)")
    g = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=last_ppm,
        delta={"reference": avg_ppm if avg_ppm > 0 else 0},
        gauge={
            "axis": {"range": [None, max(100, max_ppm * 1.5)]},
            "steps": [
                {"range": [0, 20], "color": "lightgreen"},
                {"range": [20, 50], "color": "yellow"},
                {"range": [50, 100], "color": "red"},
            ]
        },
        title={"text": "Current ppm"}
    ))
    g.update_layout(height=350, margin=dict(t=30, b=0, l=0, r=0))
    st.plotly_chart(g, use_container_width=True)

    st.subheader("Status distribution (pie)")
    status_counts = {"Normal": 0, "Warning": 0, "Alarm": 0}
    for s in st.session_state.slaves:
        for gname in ["CO", "LPG", "H2", "NH3"]:
            ppm = s.get("last_values", {}).get(gname, 0.0)
            if ppm >= st.session_state.thresholds[gname]["alarm"]:
                status_counts["Alarm"] += 1
            elif ppm >= st.session_state.thresholds[gname]["warning"]:
                status_counts["Warning"] += 1
            else:
                status_counts["Normal"] += 1
    pie = px.pie(values=list(status_counts.values()),
                 names=list(status_counts.keys()), title="Sensors by status")
    st.plotly_chart(pie, use_container_width=True)

st.markdown("---")

colA, colB = st.columns(2)
with colA:
    st.subheader("Histogram of ppm (all readings)")
    if not st.session_state.readings.empty:
        fig = px.histogram(st.session_state.readings, x="ppm",
                           nbins=30, color="gas", title="PPM distribution")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No readings yet")

with colB:
    st.subheader("Recent event log")
    events = []
    for _, r in st.session_state.readings.sort_values("ts", ascending=False).head(50).iterrows():
        ppm = float(r["ppm"])
        gname = r["gas"]
        ts = pd.to_datetime(r["ts"]).strftime("%Y-%m-%d %H:%M:%S")
        level = "NORMAL"
        if ppm >= st.session_state.thresholds[gname]["alarm"]:
            level = "ALARM"
        elif ppm >= st.session_state.thresholds[gname]["warning"]:
            level = "WARNING"
        events.append(f"[{ts}] {r['slave_id']} {gname}: {ppm} ppm ({level})")
    if events:
        for e in events:
            if "ALARM" in e:
                st.error(e)
            elif "WARNING" in e:
                st.warning(e)
            else:
                st.write(e)
    else:
        st.write("No events yet.")

st.markdown("---")
st.caption("Dashboard demo — streaming dummy values for CO, LPG, H2, NH3. Persisted to MongoDB.")