from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from frontend import api_client  # noqa: E402
from frontend.i18n import init_lang, language_picker, t  # noqa: E402

init_lang()
language_picker()

st.title(t("logs.header"))

CATEGORIES = [
    "",
    "summarization",
    "extraction",
    "transformation",
    "generation",
    "reasoning",
    "coding",
    "architecture",
    "governance",
    "education",
    "project_control",
    "proposal_analysis",
]
TIERS = ["", "cheap", "sonnet", "opus"]

cat = st.sidebar.selectbox(t("logs.filter_category"), options=CATEGORIES, index=0)
tier = st.sidebar.selectbox(t("logs.filter_tier"), options=TIERS, index=0)
days = st.sidebar.selectbox(t("logs.filter_days"), options=[None, 1, 7, 14, 30], index=0)
if st.sidebar.button(t("logs.refresh")):
    st.cache_data.clear()

try:
    rows = api_client.list_logs(
        category=cat or None, tier=tier or None, since_days=days
    )
except Exception as e:
    st.error(f"{t('common.error')}: {e}")
    st.stop()

if not rows:
    st.info(t("logs.empty"))
    st.stop()

df = pd.DataFrame(rows)
st.dataframe(df, hide_index=True, use_container_width=True)

st.markdown("---")
st.subheader(t("logs.detail"))
log_id = st.number_input("Log ID", min_value=int(df["id"].min()), max_value=int(df["id"].max()), value=int(df["id"].max()))
if st.button("Load detail"):
    try:
        detail = api_client.get_log(int(log_id))
        st.json(detail)
        st.markdown("**Explanation trace**")
        for i, line in enumerate(detail.get("explanation", []), 1):
            st.markdown(f"{i}. {line}")
    except Exception as e:
        st.error(f"{t('common.error')}: {e}")
