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

st.title(t("policy.header"))

try:
    policy = api_client.get_policy()
except Exception as e:
    st.error(f"{t('common.error')}: {e}")
    st.stop()

st.subheader(t("policy.pricing"))
pricing_df = pd.DataFrame(policy.get("pricing", []))
edited_pricing = st.data_editor(
    pricing_df,
    num_rows="dynamic",
    use_container_width=True,
    key="pricing_editor",
)
if st.button(t("policy.save_pricing")):
    rows = edited_pricing.fillna(0).to_dict(orient="records")
    try:
        api_client.put_pricing(rows)
        st.success(t("common.success"))
    except Exception as e:
        st.error(f"{t('common.error')}: {e}")

st.markdown("---")
st.subheader(t("policy.thresholds"))
thresholds = policy.get("thresholds", {})
c1, c2 = st.columns(2)
with c1:
    cheap_max = st.number_input(
        t("policy.cheap_max"),
        min_value=0,
        max_value=10,
        value=int(thresholds.get("cheap_max", 3)),
    )
with c2:
    sonnet_max = st.number_input(
        t("policy.sonnet_max"),
        min_value=int(cheap_max),
        max_value=10,
        value=int(thresholds.get("sonnet_max", 6)),
    )
if st.button(t("policy.save_thresholds")):
    try:
        api_client.put_thresholds({"cheap_max": int(cheap_max), "sonnet_max": int(sonnet_max)})
        st.success(t("common.success"))
    except Exception as e:
        st.error(f"{t('common.error')}: {e}")

st.markdown("---")
st.subheader(t("policy.rules"))
rules = policy.get("rules", []) or []
flat: list[dict] = []
for r in rules:
    flat.append(
        {
            "id": r.get("id"),
            "name": r.get("name"),
            "enabled": r.get("enabled", True),
            "priority": r.get("priority", 100),
            "when_json": json.dumps(r.get("when", {}), ensure_ascii=False),
            "then_json": json.dumps(r.get("then", {}), ensure_ascii=False),
        }
    )
rules_df = pd.DataFrame(flat)
edited_rules = st.data_editor(
    rules_df,
    num_rows="dynamic",
    use_container_width=True,
    key="rules_editor",
)
if st.button(t("policy.save_rules")):
    payload = []
    for row in edited_rules.fillna("").to_dict(orient="records"):
        try:
            when = json.loads(row.get("when_json") or "{}")
            then = json.loads(row.get("then_json") or "{}")
        except json.JSONDecodeError as e:
            st.error(f"{t('common.error')}: invalid JSON in rule '{row.get('name')}': {e}")
            st.stop()
        payload.append(
            {
                "id": int(row["id"]) if row.get("id") not in ("", None) else None,
                "name": row.get("name", ""),
                "enabled": bool(row.get("enabled", True)),
                "priority": int(row.get("priority", 100)),
                "when": when,
                "then": then,
            }
        )
    try:
        api_client.put_rules(payload)
        st.success(t("common.success"))
    except Exception as e:
        st.error(f"{t('common.error')}: {e}")
