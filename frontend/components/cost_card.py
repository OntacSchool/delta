from __future__ import annotations

import streamlit as st


def render_cost_card(cost: dict, label: str = "Total cost") -> None:
    total = float(cost.get("total_cost_usd", 0.0))
    st.metric(label=label, value=f"${total:,.4f}")


def render_alternatives(cost: dict) -> None:
    alts = cost.get("alternatives", [])
    if not alts:
        return
    cols = st.columns(len(alts))
    for col, a in zip(cols, alts):
        with col:
            delta = float(a.get("delta_vs_recommended_usd", 0.0))
            sign = "+" if delta > 0 else ""
            st.metric(
                label=a.get("name", "alt"),
                value=f"${float(a.get('total_cost_usd', 0.0)):,.4f}",
                delta=f"{sign}{delta:.4f}",
                delta_color="inverse",
                help=a.get("description", ""),
            )


def render_savings(cost: dict) -> None:
    savings = cost.get("savings", {}) or {}
    cols = st.columns(4)
    pairs = [
        ("cache", "Cache savings"),
        ("batch", "Batch savings"),
        ("output_cap", "Output cap"),
        ("downgrade", "Downgrade savings"),
    ]
    for col, (key, label) in zip(cols, pairs):
        v = float(savings.get(f"{key}_savings_usd", 0.0))
        with col:
            st.metric(label=label, value=f"${v:,.4f}")
    recs = savings.get("recommendations", [])
    if recs:
        st.markdown("**Recommendations**")
        for r in recs:
            st.markdown(f"- {r}")
