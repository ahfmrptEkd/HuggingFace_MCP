# PR 에이전트로 다시 배우는 MCP

2025년 강의 실습 이후의 **개인 심화 연구**다. 출발점은 [Unit 1 통신 흐름](../docs/Unit1.md), [Unit 2 클라이언트](../docs/Unit2.md), [Unit 3 PR 자동화](../docs/Unit3.md)다. 질문은 하나다. **PR 템플릿을 고르려면 에이전트가 처음부터 모든 도구의 설명을 읽어야 할까?**

## 01 · 무엇이 바뀌었나

[기존 서버](../src/unit3/build-mcp-server/starter/server.py)에서 `@mcp.tool()`을 찾자. 함수 세 개가 호출 가능한 도구다. `get_pr_templates`는 [템플릿 7개](../src/unit3/templates)를 전부 읽고, `suggest_template`은 내부에서 같은 함수를 호출한 뒤 한 개를 고른다. 따라서 **도구 목록 비용**과 **호출 결과 비용**은 따로 계산해야 한다. 목록을 줄여도 긴 템플릿 본문의 길이는 그대로다.

| 구분 | 버전의 의미 | 이 저장소에서 확인할 곳 |
|---|---|---|
| MCP 명세 | 날짜로 식별하는 통신 규약 | [2025-11-25 → 2026-07-28 변경점](https://modelcontextprotocol.io/specification/2026-07-28/changelog) |
| SDK | 언어별 구현의 배포 버전 | [Unit 3 잠금 파일](../src/unit3/uv.lock)의 Python mcp 1.12.2와 [TypeScript SDK v2](https://ts.sdk.modelcontextprotocol.io/v2/)는 독립적이다 |
| [OpenAI mcpfs](https://github.com/openai/mcpfs/tree/48b359f59fb58b7d679594d42dadaa205fd2e62c) | MCP 클라이언트와 파일시스템 어댑터 | 서버의 도구를 실행 파일처럼 노출한다 |

‘MCP 2.0’으로 세 변화를 묶으면 어떤 계층의 호환성을 확인해야 하는지 모호해진다. 예를 들어 파일시스템에서 스크립트를 실행해도 뒷단의 서버는 이전 버전의 MCP로 통신할 수 있다.

## 02 · 요청 한 건을 따라가기

| 관찰 지점 | 2025-11-25 | 2026-07-28 |
|---|---|---|
| 시작 | initialize → 응답 → notifications/initialized | 서버가 server/discover를 제공하고 클라이언트는 필요할 때 조회 |
| 버전과 기능 | 초기 협상에서 교환 | 각 요청의 _meta에 버전과 클라이언트 기능 전달 |
| 상태 | Streamable HTTP에서 세션 ID 사용 가능 | 프로토콜 세션 제거. 연속 작업은 서버가 발급한 핸들을 인자로 전달 가능 |

예를 들어 변경 분석을 서버 A에서 처리한 뒤 서버 B가 추천을 담당한다면 B는 A의 메모리에 의존할 수 없다. 기존 함수의 `changes_summary`, `change_type`을 명시적으로 넘기면 B가 처리할 수 있다. 이때도 두 서버가 같은 템플릿 버전을 읽는지는 따로 확인해야 한다.

2026-07-28 명세의 목록 응답에서는 `ttlMs`(신선도 힌트)와 `cacheScope`(public 또는 private)를 확인해 재사용 여부를 결정한다. 권한이 다른 사용자의 도구 목록을 공유하면 안 된다. 캐시 적중으로 네트워크 요청을 아껴도 모델에 목록 전체를 매번 넣으면 입력량은 줄지 않는다.

**직접 확인하기** — 저장소 루트에서 아래 명령으로 코드와 예제 입력을 확인한다. 두 커밋 사이에는 README 한 파일만 바뀐다. 이후 실습은 이 변경을 문서 작업으로 분류한다.

```bash
grep '^async def' src/unit3/build-mcp-server/starter/server.py
git diff --name-status 8ae54a3...af9a960
```

복습 질문 — `change_type="unknown"`이면 무엇을 추천할까? 소스의 `TYPE_MAPPING.get`은 기본값으로 feature.md를 고른다. 호출 성공이 추천의 정확성을 보장하지 않는 사례다.
