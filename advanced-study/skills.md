# Skills over MCP · PR 양식 추천 실습

**같은 작업 절차를 SDK와 파일시스템에서 읽을 수 있을까?** [Unit 3 서버](../src/unit3/build-mcp-server/starter/server.py)의 도구 두 개와 실제 README 변경을 사용했다.

## 09 · SKILL.md에 무엇을 쓸까?

[pr-template 스킬](../skills/pr-template/SKILL.md)의 앞부분에는 이름과 사용할 상황을 적었다. 본문은 변경 확인 → 유형 결정 → 양식 추천 → 검증 순서다. README와 코드가 함께 바뀌면 자동 추천을 보류한다. 도구의 입력 스키마만으로는 알 수 없는 **판단 기준**이다. [Agent Skills 형식](https://agentskills.io/specification)

## 10 · 서버에서 스킬을 받는 두 경로

| 구분 | 발견 | 파일 읽기 |
|---|---|---|
| 이 저장소의 호환 실습 | resources/list에서 skill://pr-template/SKILL.md 확인 | resources/read |
| [MCP Skills 확장](https://skills.extensions.modelcontextprotocol.io/) | 서버의 확장 선언 확인 후 skills/list로 탐색, skills/get으로 개별 조회 | resources/read |

이 실습은 Python SDK 1.x의 일반 리소스 경로를 사용한다. 공식 확장의 두 RPC를 구현했다고 선언하지 않는다. 문서를 내려받는 단계와 에이전트가 지침을 채택하는 단계는 별개다. 신뢰할 수 없는 서버의 지침을 자동 실행하지 않는다.

## 11 · MCPFS에서 보이는 구조

```text
skills/pr-template/SKILL.md    작업 절차를 읽는 파일
tools/analyze_file_changes     Git 변경을 분석하는 명령
tools/suggest_template         양식을 고르는 명령
```

[고정한 mcpfs 구현](https://github.com/openai/mcpfs/tree/48b359f59fb58b7d679594d42dadaa205fd2e62c)은 목록에 있는 skill:// 리소스도 skills/에 노출한다. 따라서 이 경로가 보인다는 사실만으로 서버의 확장 지원을 판정할 수 없다.

## 12 · 재현하기

[Linux 환경 준비](mcpfs.md)를 마친 뒤 전체 Git 이력이 있는 저장소 루트에서 실행한다.

```bash
cat skills/pr-template/SKILL.md
unshare -Urm python experiments/skills_demo.py
```

[실습 코드](../experiments/skills_demo.py)는 임시 복제본에서 8ae54a3과 af9a960을 비교한다. SDK와 FUSE가 전달한 지침을 로컬 원문과 대조한 뒤, 변경 파일과 추천 결과를 검사한다. 앞서 설명한 server/discover 호환 경고가 나올 수 있다.

## 13 · 세 경로의 실행 결과

| 경로 | 지침 읽기 | 도구 호출 | 결과 |
|---|---|---:|---|
| MCP | 생략 | 2회 | docs.md |
| Skill + MCP | SDK 리소스 | 2회 | docs.md |
| Skill + MCPFS | 마운트한 파일 | 2회 | docs.md |

세 경로의 추천 응답 전체가 일치했다. 두 경로에서 읽은 지침도 원문과 일치했다. 세 경로 모두 같은 Python 조건문이 README.md를 docs로 분류한다. 모델이 지침을 이해하거나 선택한 실험은 아니다. [기존 63건 벤치마크](benchmark.md)와 별도로 집계했다.

**복습** — 지침만 고쳐 README 변경을 test로 분류하라고 쓰면 결과도 바뀔까? 이 실습의 고정 로직은 여전히 docs를 보낸다. 지침의 효과를 측정하려면 모델이 직접 도구와 인자를 선택하도록 하고, 혼합 변경을 보류하는지까지 평가해야 한다.
