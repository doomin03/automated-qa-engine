# Proposal

## Why

Checker 리팩토링 설계 v3.7는 Raspberry Pi·Mac 디바이스 팜에서 Engine을 실행하고, 기존 액션으로 안 되는 기능은 관리자가 승인한 코드 플러그인으로 넣는다.
지금 Engine에는 팜 노드가 부를 정책 검사 진입점(`aqa job`)이 없고, 정책 검사는 Agent에만 있으며, 플러그인 노드가 없다.

## What Changes

- 새 CLI 명령 `aqa job <job.json>`: 작업 묶음(`qa.job/v1`) 해시 확인, 노드 로컬 정책과 작업 정책의 교집합 검사, `--check-only` 사전 검사, 비밀값 파일 전용(env fallback 없음).
- Agent의 정책 검사를 `packages/core/policy.mjs`로 옮겨 `aqa job`·Agent·runner가 같은 규칙을 쓴다.
- 스크린샷·이미지 검사·실패 자동 캡처에 하나의 촬영 관문(`capture` 정책)을 둔다.
- `plugin` 노드와 `qa.plugin/v1` manifest, Worker 기반 plugin host, 메시지 `ctx`(기존 액션 + 범용 기능 `gesture`·`mobile`·`key`)를 추가한다. 이후 새 기능은 플러그인과 허용 목록 데이터만으로 넣고 Engine을 바꾸지 않는다.
- 두 번 릴리스한다: 묶음 A(`aqa job`·정책·촬영)는 alpha.12, 묶음 B(플러그인)는 4A 릴리스 이후 별도 버전. 각각 `contractVersion`을 올린다. `aqa run`·Agent 동작과 종료 코드는 바꾸지 않는다.
- 블록 해석·기본 액션·빠른 선택자(`qa.block/v1`·`aqa resolve` 포함)은 이 change에 넣지 않는다(팜 4A 전 별도 change).

## Capabilities

### New Capabilities

- `qa-farm-job` — 팜 노드용 실행 진입점, 공통 정책, 촬영 관문
- `qa-code-plugins` — 승인된 코드 플러그인의 계약·실행·격리·분류

### Modified Capabilities

- 없음. 기존 `aqa run`·Agent 요구사항은 유지한다.

## Impact

- 코드: `packages/cli`(catalog, args, aqa, execution/job·plugin-host·plugin-worker), `packages/core`(policy, compiler, validation, runtime/node·artifacts, observations, codecs), `packages/agent/materialize`(공통 정책 호출로 교체).
- 계약: `qa.schema.json`에 `qa.job/v1`, `qa.plugin/v1`, `plugin` 노드, `plan.requiredPlugins`, 선택 필드 `result.cleanupState`·`evidence.pluginCalls`. 계약 묶음 sha 변경.
- 소비자: Checker(`job.json` 생성, 승인 기록), device-farm 노드 데몬(`aqa job` 호출). 설계 정본은 Checker 저장소 `docs/README.md`·`docs/04-protocols.md`·`docs/09-engine-changes.md`.
- 코드 설계: [docs/architecture/farm-job-and-plugins.md](../../../docs/architecture/farm-job-and-plugins.md).
