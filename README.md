# MCP Engineering Lab

**PR 양식 하나를 고르려면 에이전트가 모든 도구의 설명을 읽어야 할까?**

Hugging Face MCP 과정에서 만든 PR 에이전트로 이 질문을 실험했습니다. 같은 Git 변경을 Python SDK, OpenAI MCPFS, 로컬 CLI에서 재생하고, 도구를 찾을 때 읽는 텍스트와 실행 시간을 따로 측정했습니다.

[실험 결과](advanced-study/benchmark.md) · [원시 데이터](experiments/results.csv) · [Skills over MCP](advanced-study/skills.md) · [강의 실습 기록](COURSE.md)

## 01 · 연구 개요

2025년 7월에는 Git 변경 분석, GitHub Actions 모니터링과 Slack 알림을 연결했습니다. 2026년 12월에는 그중 PR 양식 추천 기능을 분리해 도구의 탐색과 호출, 작업 지침 전달을 비교했습니다. **세 경로에서 각각 21건씩, 총 63건의 추천 파일명과 본문이 원본과 일치했습니다.**

## 02 · 같은 함수를 호출하는 세 경로

```mermaid
flowchart LR
    A[Python SDK] -->|stdio| S[FastMCP 서버]
    B[셸] --> F[MCPFS · Linux FUSE]
    F -->|stdio| S
    S --> P[Unit 3 PR 함수]
    C[로컬 CLI] -->|직접 호출| P
    P --> G[Git 변경 내역]
    P --> T[PR 양식 7종]
```

[실제 README 변경](advanced-study/workflow.md)을 재생하면 세 경로 모두 `docs.md`를 추천합니다. 별도 실습에서는 [PR 작업 지침](skills/pr-template/SKILL.md)을 MCP 리소스로 제공하고 SDK와 FUSE가 읽은 내용이 원문과 같은지 확인합니다.

## 03 · 학습 순서

| 단계 | 질문 | 자료 |
|---|---|---|
| 1. MCP 기초 | 클라이언트와 서버는 무엇을 교환할까? | [개념](docs/Unit1.md) · [감정 분석 서버](docs/Unit2.md) |
| 2. PR 자동화 | 도구와 프롬프트로 CI 결과를 어떻게 전달할까? | [Unit 3](docs/Unit3.md) · [구현](src/unit3) |
| 3. 프로토콜과 MCPFS | 버전 협상과 파일 마운트는 어떻게 연결될까? | [명세 비교](advanced-study/README.md) · [FUSE 실습](advanced-study/mcpfs.md) |
| 4. 컨텍스트 설계 | 어떤 정보를 먼저 보여 줄까? | [탐색 전략](advanced-study/workflow.md) · [벤치마크](advanced-study/benchmark.md) |
| 5. Agent Skills | 지침을 읽는 것과 적용하는 것은 어떻게 다를까? | [Skills over MCP](advanced-study/skills.md) · [검증 코드](experiments/skills_demo.py) |

## 04 · 도구를 찾을 때 읽는 텍스트

단위는 o200k_base 토큰입니다. 전체 SDK는 모든 스키마를 읽습니다. 나머지 세 열은 도구 이름 목록과 후보 하나의 스키마 또는 도움말을 합산했습니다.

| 도구 수 | 전체 SDK | 선택 SDK | MCPFS | CLI |
|---:|---:|---:|---:|---:|
| 3 | 454 | 163 | 247 | 79 |
| 30 | 4,603 | 352 | 436 | 268 |
| 100 | 15,442 | 843 | 927 | 759 |

원래 함수 세 개에 별칭을 붙여 목록을 늘렸습니다. 추천 유형은 코드가 제공했습니다. 이 결과로 모델의 도구 선택 정확도나 실제 API 비용 절감률을 추정할 수 없습니다. [측정 조건과 호출 시간](advanced-study/benchmark.md)

## 05 · 기술 선택

- **반복되는 CI 작업**에는 도구 이름과 인자를 알고 있으므로 SDK로 바로 호출합니다.
- **셸에서 탐색하는 작업**에는 MCPFS를 사용해 이름을 훑고 필요한 도움말을 엽니다. FUSE 지원과 서버 신뢰 여부를 먼저 확인합니다.
- **추천 규칙 디버깅**에는 CLI로 함수를 직접 호출합니다. 이 구현은 호출마다 Python 프로세스를 새로 시작합니다.

## 06 · 실행하기

Python 3.12로 저장소 루트에서 아래 명령을 실행하면 [기록된 CSV](experiments/results.csv)의 63건을 검사하고 표를 다시 계산합니다. 네트워크나 API 키가 필요 없습니다.

```bash
python experiments/report.py
```

실제 호출에는 전체 Git 이력과 [Linux FUSE 실습 환경](advanced-study/mcpfs.md)이 필요합니다. 해당 가이드에서 가상환경과 PATH를 설정한 뒤 같은 셸에서 실행합니다.

```bash
unshare -Urm python experiments/compare.py
unshare -Urm python experiments/skills_demo.py
unshare -Urm python experiments/recovery.py
```

[전체 벤치마크 재실행](advanced-study/benchmark.md) · [강의 서버 실행과 테스트](COURSE.md)

## 07 · 실험에서 배운 점

100개 조건에서 선택 SDK와 MCPFS의 탐색량 차이는 84토큰이었습니다. 같은 SDK에서 전체 스키마 대신 후보 하나만 읽었을 때는 14,599토큰이 줄었습니다. 이 실험에서는 먼저 보여 주는 정보의 범위가 큰 차이를 만들었습니다.

스킬 실습에서는 일반 MCP 리소스로 지침을 읽고 Python의 고정 규칙으로 분류했습니다. 다음 검증 과제는 모델이 직접 지침을 읽고 문서와 코드가 섞인 PR에서 추천을 보류하는지 확인하는 것입니다.

## 08 · 출처와 수료 기록

[Hugging Face MCP Course](https://github.com/huggingface/mcp-course) · [기초 수료증](docs/Fundmental_mcp_certificate.webp) · [자동화 수료증](docs/Production_automation_mcp_certificate.webp) · [저장소 라이선스](LICENSE) · [Unit 3 라이선스](src/unit3/LICENSE)
