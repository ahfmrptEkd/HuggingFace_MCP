# 04 · 에이전트가 읽는 정보를 설계하기

[실습 환경](mcpfs.md) · [실행 코드](../experiments/compare.py) · [재사용한 함수](../src/unit3/build-mcp-server/starter/server.py)

사용자가 “이 변경에는 어떤 PR 양식이 맞을까?”라고 물었다고 하자. 도구를 처음 보는 모델과 이미 이름을 아는 자동화 프로그램의 출발점이 다르다.

- **전체 제공** — tools/list의 모든 설명과 스키마를 한 번에 제공한다. 도구가 적고 서로 비슷하면 설명을 한눈에 비교할 수 있다.
- **단계적 공개** — 클라이언트가 목록을 보관하고 모델에는 이름만 보여 준다. 후보가 정해지면 해당 스키마만 보낸다. 이름만으로 후보를 못 고르면 추가 조회가 필요하다.
- **고정 호출** — 워크플로에 도구 이름과 인자를 미리 지정한다. 새 도구를 스스로 찾는 능력은 평가할 수 없다.

이번 실습에서는 전체 템플릿의 정확성까지 검사하려고 get_pr_templates를 호출한다. 추천 한 건만 필요하면 이 단계를 생략할 수 있다. 반면 suggest_template 결과 자체에도 본문이 두 번 담긴다. 토큰 예산을 설계할 때 어느 필드를 모델에 보여 줄지 따로 정하는 이유다.

## 05 · 같은 Python 함수, 세 가지 실행 경로

| 경로 | 실행 과정 | 경계에서 확인할 것 |
|---|---|---|
| SDK | ClientSession → stdio → FastMCP | isError와 structuredContent.result |
| MCPFS | 도구 스크립트 → FUSE → stdio → FastMCP | 종료 코드와 stdout의 result |
| 로컬 CLI | Python 프로세스 → 함수 직접 호출 | stdout의 반환 문자열. 서버 통신은 생략하지만 모듈은 로드한다 |

[어댑터](../experiments/agent.py)는 원본 서버를 import한다. 기본값은 원본 세 도구다. 부하 실험에서만 같은 함수에 별칭을 붙인다. 신뢰하는 입력으로만 로컬에서 사용한다.

## 07 · 실제 README 변경을 PR 에이전트에 넣기

[변경 내역](https://github.com/ahfmrptEkd/HuggingFace_MCP/compare/8ae54a3...af9a960)을 보존한 전체 Git 이력과 [03의 환경](mcpfs.md)이 필요하다.

```bash
python experiments/agent.py list
python experiments/agent.py suggest_template '{"change_type":"docs","changes_summary":"README.md"}'
unshare -Urm python experiments/compare.py
```

1. 임시 복제본에서 af9a960을 체크아웃한다. 원본 분석 함수는 통계를 구할 때 working_directory를 적용하지 않으므로 **프로세스의 현재 경로도 같은 복제본**으로 설정한다.
2. 8ae54a3부터 바뀐 파일이 README.md 하나인지, 통계와 diff가 있는지 검증한다. 템플릿 일곱 개의 파일명과 본문도 원본과 대조한다.
3. 이 사례에서는 .md 확장자를 docs로 매핑한다. 추천된 docs.md의 본문과 세 경로의 전체 결과를 비교한다. 분류는 실습 코드가 담당한다. 모델 추론이나 여러 파일이 섞인 PR의 분류 정확도를 시험하지 않는다.

관찰값은 `MCP 2025-11-25 PASS`, `CLI PASS`, `MCPFS PASS · README.md → docs.md`였다. 추천 사유는 서버가 받은 설명을 문자열에 끼워 넣은 결과다. 변경 내용의 의미를 서버가 추론했다고 해석하면 안 된다.
