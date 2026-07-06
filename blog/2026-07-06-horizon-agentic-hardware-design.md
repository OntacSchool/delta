# HORIZON: 하드웨어 설계를 "레포지토리 레벨 코드 진화"로 다시 정의하다

> NVIDIA Research의 신작 논문 [*Agentic Hardware Design as Repository-Level Code Evolution*](https://arxiv.org/abs/2606.28279)(arXiv:2606.28279)를 읽고 정리한 노트.
> 저자: Cunxi Yu, Chenhui Deng, Nathaniel Pinckney, Brucek Khailany (NVIDIA)
> 게시일: 2026-07-06

---

## TL;DR

- **문제**: LLM 기반 하드웨어(HW) 설계 에이전트들은 대부분 "파일 하나를 한 번에 생성"하는 수준에 머물러 있다. 실제 SoC 프로젝트는 수백 개의 파일이 얽힌 레포지토리다.
- **제안**: HORIZON은 하드웨어 설계 자체를 **레포지토리 레벨 코드 진화(repository-level code evolution)** 문제로 재정의한다. 사람이 붙어 있지 않아도 되는 hands-free 에이전트 루프가 격리된 **git worktree**를 조금씩 진화시킨다.
- **결과**: ChipBench, RTLLM, Verilog-Eval, 그리고 CVDP의 9개 카테고리에서 **100% 벤치마크 완주**를 달성했다.
- **인사이트**: "에이전트에게 파일이 아니라 레포와 git 자체를 주자"는 접근은 소프트웨어 SWE-agent 흐름과 정확히 같은 방향이며, 하드웨어 도메인에서 이를 진지하게 도입한 첫 프레임워크다.

---

## 1. 왜 지금 이 논문이 중요한가

지난 2년간 Verilog-Eval, RTLLM, CVDP, ChipBench 등 RTL 생성 벤치마크가 폭발적으로 늘었다. 그러나 대부분의 벤치마크와 대부분의 에이전트는 **모듈 하나짜리 파일 생성**에 집중한다.

실제 산업 현장의 SoC 설계는 그렇지 않다.

- 파일이 수백 개
- 계층적 인스턴스, cross-file 의존성
- 툴체인(합성, 시뮬레이션, 커버리지, 어설션)이 상시 돌아감
- 변경은 반드시 **버전 관리** 위에서 이루어져야 함

HORIZON은 이 간극을 정면으로 겨눈다. "코드 한 조각을 잘 짜는 LLM"이 아니라 **레포지토리를 조금씩 개선해 나가는 에이전트**를 만드는 것이 목표다. 논문 제목 그대로 "Repository-Level Code Evolution"이다.

이 프레임은 사실 소프트웨어 쪽에서는 이미 익숙하다. SWE-bench, Agentless, OpenHands 계열은 전부 "레포 하나 던져주고 이슈 해결시켜본다"는 세팅이다. HORIZON은 그 방법론을 하드웨어로 옮겨온다.

---

## 2. 핵심 아이디어: Markdown 하네스 → Project Pack

HORIZON에서 사람이 작성하는 유일한 문서는 **Markdown 하네스(harness)** 하나다. 이 하네스가 컴파일되어 **Project Pack**이 된다. Project Pack은 다음 네 가지를 담는다.

1. **Goal (목표)**: 무엇을 만들 것인가. 자연어 명세.
2. **Domain knowledge (도메인 지식)**: RTL 코딩 스타일, 인터페이스 규약, DFT/타이밍 컨벤션 등. 에이전트가 참고할 "선배의 노트".
3. **Executable evaluator (실행 가능한 평가기)**: 컴파일러, 시뮬레이터, 커버리지 추출기, 어설션/테스트벤치 검증기까지 실제로 돌릴 수 있는 파이프라인.
4. **Acceptance predicate (수용 조건)**: "이 버전을 커밋할지 말지"를 결정짓는 **불리언 함수**. 통과/실패가 애매하지 않게 딱 끊어져야 한다.

여기에 더해 **git/runtime policy**가 붙는다: 어떻게 브랜치를 딸지, 실패 로그를 어떻게 남길지, 재현 가능성을 어떻게 보장할지에 대한 규칙.

> 핵심 통찰: 하드웨어 설계 파이프라인은 원래 "돌려보면 통과/실패가 나오는" 세계다. 이 성격을 그대로 **acceptance predicate**로 옮기면 에이전트가 스스로 이터레이션을 돌 수 있다.

---

## 3. 에이전트 루프: git worktree 위에서 "진화"한다

HORIZON의 에이전트는 매 사이클마다 다음을 반복한다.

```
1. plan       — 이번 사이클에 뭘 바꿀지 목표를 정한다
2. edit       — worktree의 파일을 수정한다 (RTL, testbench, 스크립트)
3. invoke     — 컴파일러/시뮬레이터/합성 툴을 호출한다
4. evaluate   — evaluator를 돌려 결과를 수집한다
5. decide     — acceptance predicate로 커밋 여부를 판단한다
   - 통과 → git commit (진화 성공, 다음 세대의 시작점이 됨)
   - 실패 → 실패 로그, worktree 롤백/파기, 다음 시도로
```

여기서 결정적인 설계 선택 두 가지가 있다.

### 3.1 격리된 git worktree

에이전트는 격리된 **git worktree** 안에서 작업한다. 이는 다음을 준다.

- **상태 관리**: 매 시도가 독립적이라 병렬화 · 롤백이 쉽다.
- **트레이싱**: 각 시도의 diff, 로그, 평가 결과가 커밋 히스토리에 그대로 남는다.
- **재현성(replay)**: 나중에 임의의 시점으로 checkout해서 그 순간의 결정을 그대로 재실행할 수 있다.

논문의 표현대로 "repository operations for state management, tracing, and replay". git이 원래 하려던 일을 에이전트 메모리로 그대로 재사용하는 셈이다.

### 3.2 hands-free 루프

사람이 중간에 끼어들 지점이 없다. 목표, 평가기, 수용 조건이 하네스에 명시돼 있으면 그 뒤로는 자체 진행한다. 이는 곧 acceptance predicate와 evaluator를 **얼마나 잘 만드느냐가 프로젝트 성패를 좌우**한다는 뜻이기도 하다. 모델의 능력만큼이나 하네스 엔지니어링이 중요해진다.

---

## 4. 실험 결과: 4개 벤치마크 스위트 100% 완주

논문은 다음 네 스위트에서 결과를 리포트한다.

| 벤치마크 | 성격 | HORIZON 결과 |
|---|---|---|
| **Verilog-Eval** | 초기부터 사용된 단일 모듈 Verilog 생성 벤치 | 100% |
| **RTLLM** | 명세 → RTL 다양한 난이도 | 100% |
| **ChipBench** | 45개 Verilog 생성 + 89개 디버깅 + 132개 reference-model 생성 | 100% |
| **CVDP (9개 카테고리)** | 783 문제/13 태스크의 NVIDIA 자체 종합 벤치 중 9개 | 100% |

즉, 통제된 벤치마크 환경에서는 **hands-free 상태로 전 문제를 통과**했다.

논문 저자들이 명시적으로 강조하는 지점이 있다:

> "우리는 하드웨어 설계용 agentic AI가 '풀렸다'고 주장하지 않는다. 이 벤치마크들은 훨씬 넓은 실제 칩 설계 문제의 통제된 프록시일 뿐이다."

이 겸손함이 논문의 신뢰도를 크게 올린다. 100%라는 숫자는 "설계 자동화가 끝났다"는 뜻이 아니라, **"현재 벤치마크가 이런 종류의 루프에 대해 포화되어 있다"**는 신호에 가깝다.

---

## 5. 왜 이 접근이 잘 통했는가: 세 가지 이유

### (1) 하드웨어 도메인의 검증 파이프라인이 원래 결정론적이다

RTL은 컴파일하면 에러/워닝이 명확하고, 테스트벤치는 pass/fail이 자동 계산되며, 커버리지 리포트는 수치로 나온다. 이 결정론이 **acceptance predicate를 자연스럽게 정의**하도록 만든다. 소프트웨어 세계에서는 "어떤 테스트를 신뢰할지"부터가 문제인데, 하드웨어에서는 이 문제가 훨씬 얕다.

### (2) git이 에이전트 메모리와 정확히 맞물린다

- 브랜치 = 실험
- 커밋 = 세대(generation)
- diff = 진화의 흔적
- reflog = 결정 트리

에이전트가 별도의 "메모리 아키텍처"를 발명할 필요가 없다. git이 이미 존재한다.

### (3) Markdown 하네스라는 얇은 인터페이스

사람이 관여하는 부분은 자연어에 가까운 Markdown 문서 하나로 압축된다. 이는:

- 도메인 전문가가 코드를 모르고도 기여할 수 있는 접점
- 프로젝트마다 재사용 가능한 하네스 라이브러리라는 자산화의 여지
- 프롬프트 엔지니어링이 "명세 엔지니어링"으로 확장되는 흐름

을 만들어낸다.

---

## 6. 한계와 열려 있는 질문

논문 자체가 인정하는 부분과, 리뷰하면서 든 질문을 함께 정리한다.

- **벤치마크의 규모/난이도**: ChipBench·RTLLM·Verilog-Eval은 여전히 모듈 스케일에 가깝다. CVDP가 상대적으로 크지만 실제 SoC 프로젝트(수백만 라인, 다수 팀, PPA 목표)와는 여전히 거리가 있다.
- **PPA(Power/Performance/Area) 최적화**: acceptance predicate가 pass/fail이라면, "더 나은" 설계로 진화시키는 것은 어떻게 다룰까? 논문은 evaluator에 PPA 지표를 넣는 것을 시사하지만, 다목적 최적화의 세부는 후속 과제로 남는다.
- **evaluator의 비용**: 시뮬레이션·합성 실행이 곧 화폐다. 100% 통과라는 결과 뒤에 실제 사이클 수, 시뮬레이션 시간, 비용 프로파일이 있어야 실제 채택 가능성을 평가할 수 있다.
- **모델 의존성**: 어떤 백본 LLM을 썼는지, 모델을 바꾸면 성능이 얼마나 무너지는지에 대한 ablation이 향후 반드시 나와야 한다.
- **회귀와 안전성**: 진화 도중 이전에 통과하던 테스트를 깨는 회귀는 어떻게 잡는가. 여기에서 CI/CD 형태의 지속적 evaluator 개념이 자연스럽게 따라나온다.

---

## 7. 실무적 시사점: HW 팀과 EDA 팀에게

- **하네스 자산화**: 사내 코딩 컨벤션, DFT 규약, 인터페이스 표준을 Markdown 하네스로 정리해두는 것 자체가 새로운 형태의 IP가 된다.
- **evaluator를 먼저 만들라**: 에이전트를 붙이기 전에, 사람도 신뢰할 수 있는 "돌려보면 답이 나오는" 파이프라인이 있어야 한다. HORIZON은 evaluator가 있으면 그 위에 자동화 계층을 얹을 수 있음을 보여준다.
- **git을 파일 저장소가 아니라 실행 로그로 취급하라**: 에이전트가 붙기 시작하면 커밋 히스토리는 "사람의 서사"에서 "에이전트의 사고 흔적"으로 바뀐다. 브랜치 정책과 스토리지 계획이 필요해진다.

---

## 8. 소프트웨어 에이전트와의 접점

이 논문은 결국 "SWE-agent 계열의 방법론이 하드웨어에도 이식된다"는 이야기를 하는 것과 같다. 흥미로운 것은 반대 방향의 시사점이다.

하드웨어는 evaluator가 결정론적이라는 자연스러운 이점이 있다. 소프트웨어 에이전트 세계는 이 이점을 **자기 손으로 만들어야** 한다:

- LLM-as-judge → 결정론 확보를 위한 rule-based check로 대체 혹은 보강
- Flaky test → sandbox 격리와 seed 고정
- 부작용 있는 액션 → git worktree 격리(HORIZON과 정확히 같은 처방)

즉, HORIZON이 잘 되는 이유를 소프트웨어 쪽으로 이식할 때 **"acceptance predicate를 결정론적으로 만들어라"**가 첫 번째 규칙이 된다.

---

## 9. 마치며

HORIZON은 "LLM이 RTL을 얼마나 잘 짜는가"라는 프레임을 벗어난다. 대신, **레포지토리 자체를 하나의 진화하는 유기체로 다루자**는 관점을 제안한다. Markdown 하네스, 실행 가능한 evaluator, 격리된 git worktree, hands-free 루프 — 이 네 가지는 각각은 새롭지 않지만, 하드웨어 도메인에서 하나로 묶었을 때 벤치마크를 100%까지 밀어붙일 만큼 강한 조합이 된다.

정말로 이 프레임이 실제 산업 프로젝트에서도 통할지는 다음 논문들, 그리고 사내 파일럿의 몫이다. 그러나 이 논문은 최소한 "하드웨어 자동화의 다음 5년은 SWE-agent와 같은 궤도에서 움직인다"는 명확한 신호를 보낸다.

---

### 참고 자료

- [arXiv:2606.28279 - Agentic Hardware Design as Repository-Level Code Evolution](https://arxiv.org/abs/2606.28279)
- [NVIDIA HORIZON: A Hands-Free Agent that Evolves Git Worktrees and Hits 100% RTL Benchmark Completion — MarkTechPost](https://www.marktechpost.com/2026/07/04/nvidia-horizon-a-hands-free-agent-that-evolves-git-worktrees-and-hits-100-rtl-benchmark-completion/)
- [A Self-Evolving Agent Framework That Treats Hardware Design as Repository-Level Code Evolution — SemiEngineering](https://semiengineering.com/a-self-evolving-agent-framework-that-treats-hardware-design-as-repository-level-code-evolution-nvidia-research/)
- [HORIZON: Agentic Hardware Design as Repository-Level Code Evolution — IndexBox](https://www.indexbox.io/blog/horizon-nvidia-research-introduces-self-evolving-agent-framework-for-hardware-design/)
- CVDP: [Comprehensive Verilog Design Problems](https://arxiv.org/abs/2506.14074)
- ChipBench: [A Next-Step Benchmark for Evaluating LLM Performance in AI-Aided Chip Design](https://arxiv.org/abs/2601.21448)
