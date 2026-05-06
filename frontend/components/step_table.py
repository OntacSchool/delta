from __future__ import annotations

import pandas as pd
import streamlit as st


def render_step_table(steps: list[dict], per_step: list[dict] | None = None) -> None:
    if not steps:
        st.info("No workflow steps")
        return
    cost_by_name = {c.get("step_name"): c for c in (per_step or [])}
    rows = []
    for s in steps:
        cost = cost_by_name.get(s.get("name"), {})
        rows.append(
            {
                "step": s.get("name"),
                "tier": s.get("model_tier"),
                "input_toks": s.get("est_input_tokens"),
                "output_toks": s.get("est_output_tokens"),
                "cacheable": s.get("cacheable"),
                "batchable": s.get("batchable"),
                "step_cost_usd": float(cost.get("total_cost_usd", 0.0)),
                "reason": s.get("reason"),
            }
        )
    df = pd.DataFrame(rows)
    st.dataframe(df, hide_index=True, use_container_width=True)
