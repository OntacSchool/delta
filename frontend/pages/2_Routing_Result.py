from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from frontend.components.cost_card import render_alternatives, render_cost_card, render_savings  # noqa: E402
from frontend.components.explanation_timeline import render_timeline  # noqa: E402
from frontend.components.score_radar import render_radar  # noqa: E402
from frontend.components.step_table import render_step_table  # noqa: E402
from frontend.i18n import init_lang, language_picker, t  # noqa: E402

init_lang()
language_picker()

st.title(t("result.header"))

resp = st.session_state.get("last_decision")
if not resp:
    st.info(t("result.no_decision"))
    st.stop()

decision = resp["decision"]
cost = resp["cost"]

c1, c2, c3, c4 = st.columns(4)
c1.metric(t("result.category"), decision["category"])
c2.metric(t("result.tier"), decision["tier"].upper())
c3.metric(t("result.model"), decision["model_id"])
c4.metric(
    t("result.confidence"), f"{float(decision.get('confidence', 0)):.2f}"
)

if decision.get("human_review_required"):
    st.warning(f"⚠ {t('result.human_review')}")

st.caption(
    f"{t('result.engine_used')}: `{decision.get('engine_used','mock')}`  "
    + (f"| {t('result.fallback')}: `{decision.get('fallback_model_id') or '—'}`")
)

st.markdown("---")
left, right = st.columns([1, 1])
with left:
    st.subheader(t("result.score_radar"))
    st.plotly_chart(render_radar(decision["risk_score"]), use_container_width=True)
    st.caption(f"total = **{decision['total_score']}** / 10")
with right:
    st.subheader(t("result.cost_breakdown"))
    render_cost_card(cost, label=t("result.cost_breakdown"))
    st.markdown(f"**{t('result.alternatives')}**")
    render_alternatives(cost)

st.markdown("---")
st.subheader(t("result.workflow"))
render_step_table(decision.get("workflow_steps", []), cost.get("per_step", []))

st.markdown("---")
st.subheader(t("result.savings"))
render_savings(cost)

st.markdown("---")
st.subheader(t("result.explanation"))
render_timeline(decision.get("explanation", []))
