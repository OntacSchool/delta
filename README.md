# TokenOps Router

엔터프라이즈 AI 업무를 분석해 단계별로 어떤 LLM 모델 티어(cheap / sonnet-class / opus-class / human review)를 써야 하는지 자동 라우팅하고, 비용·품질·리스크를 기록하는 **모델 라우팅 거버넌스 레이어**.

> Langfuse / LangSmith / Helicone / LiteLLM이 이미 비용 추적을 한다. TokenOps Router는 *쓰기 전에* 결정하고 설명한다.

## What it does

1. 업무 입력(제목, 본문, 플래그)을 받아 11개 카테고리로 분류
2. 5개 차원(complexity / ambiguity / failure_cost / novelty / quality_requirement) 0-2점 스코어링
3. Hard rule 적용 (legal/contract/money/public sector → Opus + human review, PII → masking, 비실시간 → batch, 반복 템플릿 → caching)
4. 모델 티어 결정 (0-3 cheap, 4-6 sonnet, 7-10 opus)
5. 워크플로 분해 (예: RFP 분석 → chunk(cheap) → extract(sonnet) → strategy(opus) → final(sonnet))
6. 비용 추정 + 대안 비용 + 절감 기회
7. 결정 로그 + 임원용 대시보드

## Quick start

```bash
# 1. install
make install

# 2. seed DB (idempotent)
cp .env.example .env
make seed

# 3. run (parallel: uvicorn :8000 + streamlit :8501)
make dev

# 4. tests
make test
```

브라우저에서 <http://localhost:8501> → 한/영 토글, 6개 샘플 업무 라우팅 가능.

## Engines

`ROUTER_ENGINE` 환경변수로 토글:

| 값 | 동작 |
|---|---|
| `mock` (기본) | 키워드 기반 결정적 라우팅, API 키 불필요 |
| `anthropic` | Claude Opus/Sonnet/Haiku로 실제 분류·스코어링 (`ANTHROPIC_API_KEY` 필요) |
| `litellm` | LiteLLM을 통해 GPT/Claude/기타 멀티프로바이더 (`OPENAI_API_KEY` 등) |

API 키가 없으면 자동으로 `mock`으로 폴백.

## Architecture

```
Frontend (Streamlit :8501)
   ↓ httpx
Backend (FastAPI :8000)
   ↓
Task Intake → Classifier → Scorer → Hard Rules → Router → Decomposer → Cost Estimator → Logger
                ↑           ↑                                ↑
                └───── RouterEngine (mock | anthropic | litellm) ─────┘
   ↓
SQLite (pricing, rules, thresholds, route_logs, samples)
```

## Pages

1. **Task Intake** — 업무 입력, 샘플 로드
2. **Routing Result** — 카테고리, 5축 radar, 워크플로 단계, 비용 + 대안, 결정 trace
3. **Cost Dashboard** — 총 지출, 모델 mix, 비싼 업무 Top, Opus escalation 사유, 절감 기회
4. **Logs** — 결정 로그 필터링/조회
5. **Policy Settings** — 가격표·hard rule·티어 컷오프 편집

## Known limits (pilot)

- 토큰 카운트는 tiktoken `cl100k_base` 근사 (Claude는 ±10-15%)
- 인증 없음 (단일 테넌트 데모)
- 데이터 보관 기본 30일
- Streamlit 단일 사용자 가정

## Development

```bash
make backend     # FastAPI만
make frontend    # Streamlit만
make test        # pytest
make lint        # ruff
make fmt         # ruff format
make clean       # cache, db 정리
```
