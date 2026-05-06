from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from frontend import api_client  # noqa: E402
from frontend.i18n import init_lang, language_picker, t  # noqa: E402

init_lang()
language_picker()

st.title(t("intake.header"))


@st.cache_data(ttl=60)
def _samples_cached() -> list[dict]:
    try:
        return api_client.list_samples()
    except Exception as e:
        st.error(f"{t('common.error')}: {e}")
        return []


samples = _samples_cached()

with st.expander(t("intake.load_sample"), expanded=False):
    if not samples:
        st.info("No samples available - run `make seed` first.")
    else:
        ids = [s["id"] for s in samples]
        labels = [
            f"{s['id']} — {s['name']}" for s in samples
        ]
        choice = st.selectbox(t("intake.sample_picker"), options=ids, format_func=lambda x: labels[ids.index(x)])
        if st.button(t("intake.load_sample"), key="load_sample_btn"):
            sample = api_client.get_sample(choice)
            payload = sample.get("payload", {}).get("payload", sample.get("payload", {}))
            st.session_state["intake_form"] = payload
            st.rerun()

prefill = st.session_state.get("intake_form", {})
flags_pre = prefill.get("flags", {}) if isinstance(prefill, dict) else {}

with st.form("intake_form"):
    col1, col2 = st.columns(2)
    with col1:
        title = st.text_input(t("intake.title"), value=prefill.get("task_title", ""))
        description = st.text_area(
            t("intake.description"), value=prefill.get("task_description", ""), height=100
        )
        business_context = st.text_input(
            t("intake.business_context"), value=prefill.get("business_context", "")
        )
        audience = st.selectbox(
            t("intake.audience"),
            options=["internal", "customer", "executive", "public"],
            index=["internal", "customer", "executive", "public"].index(
                prefill.get("audience", "internal")
            ) if prefill.get("audience") in ["internal", "customer", "executive", "public"] else 0,
        )
        output_format = st.text_input(
            t("intake.output_format"), value=prefill.get("output_format", "text")
        )
        expected_output_length = st.number_input(
            t("intake.expected_output_length"),
            min_value=0,
            value=int(prefill.get("expected_output_length") or 400),
        )
        realtime = st.checkbox(
            t("intake.realtime"), value=bool(prefill.get("realtime_required", True))
        )
    with col2:
        input_text = st.text_area(
            t("intake.input_text"), value=prefill.get("input_text", ""), height=320
        )
        st.markdown("---")
        c1, c2 = st.columns(2)
        with c1:
            f_legal = st.checkbox(t("intake.flag_legal"), value=flags_pre.get("legal", False))
            f_pii = st.checkbox(t("intake.flag_pii"), value=flags_pre.get("contains_pii", False))
            f_public = st.checkbox(
                t("intake.flag_public_sector"), value=flags_pre.get("public_sector", False)
            )
        with c2:
            f_ext = st.checkbox(
                t("intake.flag_external"), value=flags_pre.get("external_customer", False)
            )
            f_money = st.checkbox(
                t("intake.flag_money"), value=flags_pre.get("money_or_contract", False)
            )
            f_repeat = st.checkbox(
                t("intake.flag_repeated"), value=flags_pre.get("repeated_template", False)
            )

    submit_col, preview_col = st.columns(2)
    submit = submit_col.form_submit_button(t("intake.submit"), type="primary")
    preview = preview_col.form_submit_button(t("intake.preview"))

if submit or preview:
    payload = {
        "task_title": title or "Untitled task",
        "task_description": description,
        "input_text": input_text,
        "business_context": business_context,
        "audience": audience,
        "output_format": output_format,
        "expected_output_length": int(expected_output_length) if expected_output_length else None,
        "realtime_required": realtime,
        "flags": {
            "legal": f_legal,
            "contains_pii": f_pii,
            "public_sector": f_public,
            "external_customer": f_ext,
            "money_or_contract": f_money,
            "urgent": realtime,
            "repeated_template": f_repeat,
        },
    }
    try:
        resp = api_client.route_task(payload, persist=submit)
        st.session_state["last_decision"] = resp
        if submit:
            st.success(t("common.success"))
        st.markdown(
            f"### {t('result.tier')}: **{resp['decision']['tier']}** — "
            f"{t('result.model')}: `{resp['decision']['model_id']}`"
        )
        st.info("→ [2. Routing Result] 페이지에서 상세 확인")
    except Exception as e:
        st.error(f"{t('common.error')}: {e}")
