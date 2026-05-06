from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st

# Ensure frontend package is importable when run via `streamlit run`
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from frontend.i18n import init_lang, language_picker, t  # noqa: E402

DEFAULT_LANG = os.getenv("DEFAULT_LANG", "ko")

st.set_page_config(
    page_title="TokenOps Router",
    page_icon=None,
    layout="wide",
)

init_lang(DEFAULT_LANG)
language_picker()

st.title(t("app.title"))
st.caption(t("app.subtitle"))

st.markdown(
    """
**Pages**

- **1. Task Intake** — 업무 입력 / Task input
- **2. Routing Result** — 카테고리, 점수, 워크플로, 비용, 결정 trace
- **3. Cost Dashboard** — 총 비용, 모델 mix, 비싼 업무, escalation, savings
- **4. Logs** — 결정 로그 필터링
- **5. Policy Settings** — 가격, hard rule, 컷오프 편집
"""
)

st.info(
    "왼쪽 사이드바에서 언어를 선택하고, 페이지를 이동해 보세요. "
    "Use the sidebar to switch language and navigate pages."
)
