import os
import time

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API_URL = os.environ.get("API_URL", "http://api:8000")
REFRESH_INTERVAL = 5  # seconds

st.set_page_config(
    page_title="LLM Monitor",
    page_icon="📊",
    layout="wide",
)

st.title("📊 LLM API Monitor")
st.caption(f"Auto-refreshes every {REFRESH_INTERVAL}s · API: {API_URL}")


def fetch(path: str, default=None):
    try:
        r = requests.get(f"{API_URL}{path}", timeout=5)
        r.raise_for_status()
        return r.json()
    except Exception as exc:
        st.warning(f"Could not reach API ({path}): {exc}")
        return default


# ── Fetch data ──────────────────────────────────────────────────────────────
stats = fetch("/stats", {})
recent = fetch("/requests?limit=100", [])

# ── KPI cards ───────────────────────────────────────────────────────────────
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Requests", stats.get("total_requests", 0))
c2.metric("Avg Latency (ms)", f"{stats.get('avg_latency_ms', 0):.1f}")
c3.metric("Total Cost (USD)", f"${stats.get('total_cost_usd', 0):.4f}")
c4.metric("Error Rate", f"{stats.get('error_rate', 0)*100:.1f}%")

st.divider()

# ── Charts ───────────────────────────────────────────────────────────────────
left, right = st.columns(2)

with left:
    st.subheader("Latency Over Time")
    if recent:
        df = pd.DataFrame(recent)
        df_ok = df[df["success"] == 1].copy()
        if not df_ok.empty:
            df_ok["timestamp"] = pd.to_datetime(df_ok["timestamp"])
            df_ok = df_ok.sort_values("timestamp")
            fig = px.line(
                df_ok,
                x="timestamp",
                y="latency_ms",
                labels={"latency_ms": "Latency (ms)", "timestamp": "Time"},
            )
            fig.update_traces(line_color="#4f8ef7")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No successful requests yet.")
    else:
        st.info("No data yet.")

with right:
    st.subheader("Cost by Model")
    if recent:
        df = pd.DataFrame(recent)
        if not df.empty:
            cost_df = (
                df.groupby("model")["cost_usd"]
                .sum()
                .reset_index()
                .rename(columns={"cost_usd": "Total Cost (USD)"})
            )
            fig2 = px.bar(
                cost_df,
                x="model",
                y="Total Cost (USD)",
                color="model",
                labels={"model": "Model"},
            )
            fig2.update_layout(showlegend=False)
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No data yet.")
    else:
        st.info("No data yet.")

st.divider()

# ── Recent Requests Table ────────────────────────────────────────────────────
st.subheader("Recent Requests")
if recent:
    df = pd.DataFrame(recent)
    display_cols = [
        "timestamp", "model", "input_tokens", "output_tokens",
        "latency_ms", "cost_usd", "success",
    ]
    existing = [c for c in display_cols if c in df.columns]
    df_display = df[existing].copy()
    df_display["success"] = df_display["success"].map({1: "✅", 0: "❌"})
    df_display["cost_usd"] = df_display["cost_usd"].apply(lambda x: f"${x:.6f}")
    df_display["latency_ms"] = df_display["latency_ms"].apply(lambda x: f"{x:.1f}")
    st.dataframe(df_display, use_container_width=True, hide_index=True)
else:
    st.info("No requests logged yet. Send a request to /chat to get started.")

# ── Auto-refresh ─────────────────────────────────────────────────────────────
time.sleep(REFRESH_INTERVAL)
st.rerun()
