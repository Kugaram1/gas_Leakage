# auto_random_generator.py
import random
import numpy as np
import pandas as pd
from datetime import datetime
import streamlit as st
from db import insert_readings
from helpers import now_ts

GASES = ["CO", "LPG", "H2", "NH3"]

def add_random_reading():
    # must be running under streamlit (st.session_state available)
    if "slaves" not in st.session_state or len(st.session_state.slaves) == 0:
        return

    active_slaves = [s for s in st.session_state.slaves if s.get("active", False)]
    if not active_slaves:
        return

    s = random.choice(active_slaves)  # pick a random active slave (dict reference)

    ts = now_ts()
    rows = []

    GAS_MEANS = {"CO": 12, "LPG": 8, "H2": 5, "NH3": 6}
    GAS_STD = {"CO": 6, "LPG": 4, "H2": 3, "NH3": 2}

    for g in GASES:
    # use gas-specific mean and standard deviation
        val = max(0.0, round(np.random.normal(GAS_MEANS[g], GAS_STD[g]), 2))
        rows.append({"ts": ts, "slave_id": s["id"], "gas": g, "ppm": float(val)})
    # update the in-memory last value
        s["last_values"][g] = float(val)

    # append to session state dataframe
    st.session_state.readings = pd.concat(
        [st.session_state.readings, pd.DataFrame(rows)], ignore_index=True
    )

    # save into MongoDB (persist)
    try:
        insert_readings(rows)
    except Exception as e:
        # don't crash the app; show a warning in the UI later if needed
        st.session_state._last_db_error = str(e)
