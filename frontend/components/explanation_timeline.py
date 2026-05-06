from __future__ import annotations

import streamlit as st


def render_timeline(lines: list[str]) -> None:
    if not lines:
        st.info("No explanation")
        return
    for i, line in enumerate(lines, 1):
        st.markdown(f"**{i}.** {line}")
