# helpers.py
import streamlit as st
import pandas as pd
from datetime import datetime
from db import fetch_recent_readings, get_slaves

def now_ts():
    # use UTC timestamps consistently
    return datetime.utcnow()

def _ensure_slave_format(s):
    gases = ["CO", "LPG", "H2", "NH3"]
    # ensure last_values exists
    if "last_values" not in s or not isinstance(s["last_values"], dict):
        s["last_values"] = {g: 0.0 for g in gases}
    # ensure active key exists
    if "active" not in s:
        s["active"] = True
    return s

def init_state(load_from_db=True, recent_limit=1000):
    # mark initialized so we only set defaults once per session
    if "initialized" in st.session_state:
        return
    st.session_state.initialized = True

    gases = ["CO", "LPG", "H2", "NH3"]

    # --- Load slaves ---
    if load_from_db:
        slaves = get_slaves()
        if not slaves:
            # default demo slaves (if DB empty)
            slaves = [
                {"id": "S-01", "name": "Sensor A", "active": True,
                 "last_values": {g: 0.0 for g in gases}, "location": "Boiler Room"},
                {"id": "S-02", "name": "Sensor B", "active": True,
                 "last_values": {g: 0.0 for g in gases}, "location": "Storage"},
                {"id": "S-03", "name": "Sensor C", "active": False,
                 "last_values": {g: 0.0 for g in gases}, "location": "Lobby"},
            ]
        # normalize slave format
        st.session_state.slaves = [_ensure_slave_format(s) for s in slaves]
    else:
        st.session_state.slaves = [
            {"id": "S-01", "name": "Sensor A", "active": True,
             "last_values": {g: 0.0 for g in gases}, "location": "Boiler Room"},
            {"id": "S-02", "name": "Sensor B", "active": True,
             "last_values": {g: 0.0 for g in gases}, "location": "Storage"},
        ]

    # --- Load recent readings from DB ---
    if load_from_db:
        rows = fetch_recent_readings(limit=recent_limit)  # newest -> oldest
        if rows:
            df = pd.DataFrame(rows)
            # ensure ts is datetime
            df["ts"] = pd.to_datetime(df["ts"])
            # order oldest -> newest for plotting
            df = df.sort_values("ts")
        else:
            df = pd.DataFrame(columns=["ts", "slave_id", "gas", "ppm"])
    else:
        df = pd.DataFrame(columns=["ts", "slave_id", "gas", "ppm"])

    st.session_state.readings = df

    # thresholds
    st.session_state.thresholds = {
        g: {"warning": 20.0, "alarm": 50.0} for g in ["CO", "LPG", "H2", "NH3"]
    }
