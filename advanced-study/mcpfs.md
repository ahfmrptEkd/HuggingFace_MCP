# 03 · PR 서버를 디렉터리로 열기

[학습 순서](README.md) · [실습 코드](../experiments/mount.py) · [고정한 원본 소스](https://github.com/openai/mcpfs/tree/48b359f59fb58b7d679594d42dadaa205fd2e62c)

## 어떤 코드가 실행되는가

```mermaid
sequenceDiagram
    participant U as Shell
    participant F as mcpfs (FUSE + VFS)
    participant S as Unit 3 FastMCP
    F->>S: stdio 연결과 도구 목록 조회
    S-->>F: 도구 이름과 스키마
    U->>F: ls tools, suggest_template --help
    F-->>U: 파일 이름과 스크립트 내 도움말
    U->>F: suggest_template 실행
    F->>S: tools/call
    S-->>F: docs.md 추천 결과
    F-->>U: 표준 출력
```

1. **연결** — [vfs/src/mcp.rs](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/vfs/src/mcp.rs)의 Auto 설정은 2026-07-28을 우선하고 이전 방식의 연결도 지원한다. 원래 강의의 잠금 파일을 보존하고 실습 환경만 Python MCP 1.30.0(최대 2025-11-25)으로 분리한다.
2. **탐색** — 마운트할 때 서버 목록을 먼저 처리한다. [tool.sh](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/vfs/src/tool.sh)의 show_help는 생성된 스크립트 헤더를 읽는다. 도움말 조회만으로는 추천 함수가 실행되지 않는다.
3. **호출** — 스크립트가 인자를 해석하면 헬퍼가 ioctl로 요청을 전달한다. VFS가 해당 도구를 호출한다. 읽기 전용 마운트에서도 Slack 발송 같은 부작용이 가능하다. 이 실습은 신뢰하는 Module 1 서버만 실행한다. 비밀키는 필요 없다.

## 따라 하기

Linux, Bash, /dev/fuse, fusermount3, Git, uv, Rust 2024 edition 지원 도구 체인, C 컴파일러, pkg-config, OpenSSL 개발 헤더가 필요하다. 아래 명령은 저장소 루트의 같은 셸에서 실행한다.

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install mcp==1.30.0
engine=$(mktemp -d)
git clone https://github.com/openai/mcpfs.git "$engine"
git -C "$engine" checkout --detach 48b359f59fb58b7d679594d42dadaa205fd2e62c
(cd "$engine" && cargo build --locked -p mcpfs-fusefs -p mcpfs)
export PATH="$engine/target/debug:$PATH"
python experiments/mount.py
```

실습은 임시 경로에서 도구 목록과 도움말을 출력하고, docs 추천의 파일명과 본문을 원본과 대조한 뒤 마운트를 해제한다. 성공 표시는 `PASS: docs.md`다. 개발용 데모이므로 운영 서버에 연결하지 않는다.

### 실행 중 마주친 두 가지 차이

- 이 환경에서는 일반 마운트가 Operation not permitted로 거절됐다. 사용자 네임스페이스를 지원하는 Linux에서 `unshare --user --map-root-user --mount python experiments/mount.py`로 격리해 실행했다. 뒤의 FUSE 실습도 같은 접두어를 쓴다.
- 1.x 서버에서 `server/discover` 검증 오류가 stderr에 남았다. 이어서 ListToolsRequest와 CallToolRequest가 처리되고 본문 검증까지 통과하는지 확인해야 한다. 이 실행은 구버전 호환 경로를 검증한다. 또 FastMCP가 문자열 반환값을 result 필드에 넣으므로 표준 출력의 JSON을 읽고 그 안의 문자열을 다시 파싱한다.
