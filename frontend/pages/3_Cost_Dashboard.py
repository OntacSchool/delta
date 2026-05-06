from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from frontend import api_client  # noqa: E402
from frontend.i18n import init_lang, language_picker, t  # noqa: E402

init_lang()
language_picker()

st.title(t("dashboard.header"))

since_days = st.sidebar.selectbox(
    "Window", options=[None, 7, 14, 30, 90], index=0, format_func=lambda v: "All" if v is None else f"{v}d"
)
try:
    summary = api_client.get_dashboard(since_days=since_days)
except Exception as e:
    st.error(f"{t('common.error')}: {e}")
    st.stop()

if summary.get("log_count", 0) == 0:
    st.info(t("dashboard.no_data"))
    st.stop()

c1, c2, c3 = st.columns(3)
c1.metric(t("dashboard.total_spend"), f"${summary.get('total_estimated_cost_usd', 0):,.4f}")
c2.metric(t("dashboard.log_count"), summary.get("log_count", 0))
sav = summary.get("savings_opportunities_usd", {}) or {}
total_sav = sum(float(v) for v in sav.values())
c3.metric(t("dashboard.savings"), f"${total_sav:,.4f}")

st.markdown("---")
left, right = st.columns(2)
with left:
    st.subheader(t("dashboard.tier_mix"))
    tier_mix = summary.get("tier_mix", []) or []
    if tier_mix:
        df = pd.DataFrame(tier_mix)
        fig = px.pie(df, names="tier", values="count", hole=0.4)
        st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader(t("dashboard.model_mix"))
    model_mix = summary.get("model_mix", []) or []
    if model_mix:
        df = pd.DataFrame(model_mix)
        fig = px.bar(df, x="model_id", y="count")
        st.plotly_chart(fig, use_container_width=True)

st.markdown("---")
st.subheader(t("dashboard.top_expensive"))
top = summary.get("top_expensive", []) or []
if top:
    df = pd.DataFrame(top)
    st.dataframe(df, hide_index=True, use_container_width=True)

st.markdown("---")
st.subheader(t("dashboard.escalation_reasons"))
esc = summary.get("opus_escalation_reasons", []) or []
if esc:
    df = pd.DataFrame(esc)
    st.dataframe(df, hide_index=True, use_container_width=True)
else:
    st.caption("No Opus escalations yet.")

st.markdown("---")
st.subheader(t("dashboard.savings"))
st.write(
    {
        "cache_savings_usd": sav.get("cache", 0.0),
        "batch_savings_usd": sav.get("batch", 0.0),
        "output_cap_savings_usd": sav.get("output_cap", 0.0),
        "downgrade_savings_usd": sav.get("downgrade", 0.0),
    }
)
