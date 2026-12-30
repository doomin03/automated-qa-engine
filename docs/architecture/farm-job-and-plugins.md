# 팜 실행(`aqa job`)·공통 정책·코드 플러그인 코드 설계

구현자(사람·Codex)가 Engine에서 디바이스 팜용 진입점과 플러그인을 만들 때 따르는 코드 수준 설계다.
전체 설계 정본은 Checker 저장소 `docs/README.md`(리팩토링 설계 v3.7)와 `docs/04-protocols.md`, `docs/09-engine-changes.md`다.
동작 규칙이 다르면 그쪽이 이긴다. 줄 번호는 2026-12-30, alpha.11 기준이다.

## 범위와 릴리스

| 묶음 | 내용 | 계약 변경 | 릴리스 | 팜 단계 |
| --- | --- | --- | --- | --- |
| A. `aqa job` + 공통 정책 + 촬영 관문 | 팜 노드가 부르는 진입점, `--check-only`, 비밀값 env fallback 끄기. `job.json`은 **이미 만든 Blueprint 하나**를 담는다(블록 해석 없음) | `qa.job/v1` 스키마 추가(기존 스키마 그대로) | alpha.12, `contractVersion` 올림 | 3 |
| (별도 change) 블록 + 기본 액션 | `qa.block/v1`, `aqa resolve`(QA 저장소 → Blueprint), 프리셋을 기본 블록 JSON으로, 기본 액션(`tapIfPresent`, 시스템 알림 수락·거절, `swipe`·`scroll`, 허용 목록 `mobile:` 액션), 빠른 선택자(`-android uiautomator`, `-ios predicate string`, `-ios class chain`) | 있음 | 별도 릴리스 | 4A |
| B. `plugin` 노드 | 스키마·Worker·해시·호출 제한, `ctx`의 기존 액션과 범용 기능 `gesture`(W3C Actions)·`mobile`(허용 목록)·`key`. 이후 기능 추가에 Engine 변경이 없게 **한 번에** 넣는다 | **있음**: `qa.schema.json`, `plan.requiredPlugins` | A와 **다른 릴리스**(4A 릴리스 이후 새 버전), `contractVersion` 올림 | 4B |

- A → 4A → B 순서로 각각 계약 테스트 → 릴리스 → Checker 고정 순서를 따른다. Checker 3단계는 A 릴리스만 기다린다.
- 이 change(`qa-farm-job-plugins`)는 A와 B를 담는다. 블록 + 기본 액션은 4A 착수 때 별도 change로 만들고 이 표의 범위를 따른다. 권한 허용 같은 공통 기능 블록은 기본 액션이 있어야 만들 수 있다.
- 스키마를 바꾸면 계약 묶음 바이트와 `release.json` sha가 바뀐다(`scripts/generation/contract.mjs:6-15`). 같은 엔진 버전에 덮어쓰면 기존 Agent 고정(`packages/agent/materialize/policy.mjs:10`)이 깨진다. 그래서 **엔진 버전을 올린다**(MUST).
- `aqa run`·`aqa agent`의 동작과 종료 코드는 바꾸지 않는다(MUST NOT). Agent는 `child.mjs:95`에서 종료 코드 대응을 검사한다.

## A1. `aqa job` 명령

| 파일 | 변경 |
| --- | --- |
| `packages/cli/catalog.mjs:2-3` | `job: [2, ['json','report','control-stdin','diagnostics','timeout','document-root','reference-root','policy','slot','secrets-file','check-only']]` |
| `packages/cli/catalog.mjs:5-25`, `help.mjs:3-33` | 사용법 한 줄, 도움말 |
| `packages/cli/args.mjs:6-16` | 문자열 `policy`·`slot`, 불리언 `check-only` 추가. `--control-stdin` 허용 명령에 `job` |
| `packages/cli/aqa.mjs:25,39-47` | 실행 경로 집합에 `'job'`, 분기 → `execution/job.mjs` |
| `packages/cli/execution/job.mjs` (신규) | 아래 순서. 두 모드 모두 `--policy`·`--slot`·`--secrets-file` 필수 |
| `packages/cli/execution/adapter.mjs:3-11` | `job`은 검증한 `slot.appiumConfig`로 생성한다. `run`의 `--appium-config` 파일 입력은 유지한다 |
| `packages/cli/execution/config.mjs:3-8` | `loadSecretResolver(values, {envFallback = true})`. `job`은 `false`로 부른다 |

`execution/job.mjs` 순서:

```text
readJob(job.json) → 스키마·hash 확인(qa.job/v1: blueprint, blueprintSnapshotHash, policy, policySha256, source, capturePolicy, plugins[])
→ loadPolicy(--policy)            노드 로컬 정책
→ readSlot(--slot) 및 버전·정책·작업 해시 대조
→ prepareExecution(blueprint, {plugins})   compileBlueprint → plan(requiredActions, secretRefs, B부터 requiredPlugins)
→ checkExecutionPolicy(plan, jobPolicy ∩ localPolicy, slot)   core/policy.mjs
→ verifyPlugins(job.plugins)      B부터 해시·pluginApi·platforms·requires·정적 검사
→ secretResolver = 파일만, plan.secretRefs만 남기고 존재 확인 후 나머지 버림
→ --check-only면: {"type":"check","ok":true,"capture":{…허용 결과}} 한 줄 출력 후 종료 0 (플러그인 코드는 실행하지 않는다)
→ executePrepared(prepared, {adapter, policy, pluginHost, capture, …})   이미 검사한 plan으로 실행(다시 compile하지 않는다)
```

- `qa.job/v1`은 Engine 계약에 새 스키마로 추가한다. 묶음 B 전에는 `plugins`가 빈 배열이어야 한다. `source`는 `{kind:"registry"|"qa_commit", ref}`이며 출처 기록일 뿐 Engine은 Git에 접근하지 않는다.
- 입력 필드·해시·슬롯은 Checker `docs/04-protocols.md`의 러너 표를 따른다. 정책과 별도인 `job.capturePolicy`를 교집합 함수에 명시적으로 넘긴다. 작업의 `engineContractSha256`은 현재 Engine 설치본의 고정 계약 묶음 바이트로 확인한다. 서버의 `validate`·`plan`은 슬롯이나 비밀 파일 없이 실행한다.
- `prepareExecution`/`executePrepared`는 `packages/core`에 두고 `validate`·`plan`은 준비까지만, `run`·`job`은 실행까지 쓴다. 그래서 플러그인 manifest가 모든 compile 경로에 들어간다. 기존 `executeBlueprint`는 둘을 이어 부르는 얇은 함수로 남긴다.
- 작업 무결성·정책 거절은 `QaError('POLICY_DENIED')` → 종료 코드 4. `exitCode()`(`core/errors.mjs:12-24`)는 그대로 쓰되, 묶음 B에서 infra 목록(`:21`)에 `PLUGIN_ERROR`를 더한다. `cli/aqa.mjs`의 직접 예외는 `exitCode(e.code)`를 쓴다. 실행 중 예외는 `core/runtime/failure.mjs:6-13`의 `outcomeFor`가 이미 미분류 오류를 infra_error로 바꾼다. 두 경로 모두 테스트한다.

## A2. 공통 정책 모듈 `packages/core/policy.mjs` (신규)

runner도 가져다 쓸 수 있게 **`core/` 최상위**에 둔다. `core/validation/`·`core/runtime/` 아래에 두지 않는다(`scripts/architecture/graph.mjs:100-105`).

| 함수 | 옮겨 오는 곳 |
| --- | --- |
| `intersectPolicy(jobPolicy, localPolicy, capturePolicy) → Policy` | 신규. 각 허용 목록의 교집합, `capture`는 항목별 AND, 빠진 항목은 금지 |
| `checkExecutionPolicy(plan, policy, target)` | `agent/materialize/policy.mjs:22-29`(액션·production·secretRefs·origin·appId) |
| `checkNativeStartup(caps, platform, allowedApps)` | `agent/materialize/native.mjs:7-41`의 검사 부분(파일 쓰기는 Agent에 남긴다) |
| `normalizeOrigin`, `normalizeAppId` | `agent/config.mjs:25-38`와 `core/validation/target.mjs:10-23`의 중복을 합친다 |

- `job`의 네이티브 설정은 `runners/appium/configuration.mjs` 형식과 `docs/03`·`10`의 슬롯별 포트·드라이버 설정 허용 목록을 적용한다. Agent의 기존 startupKeys는 넓히지 않는다.
- Agent는 이 함수들을 부르고 `QaError`를 `AgentError('AGENT_POLICY_DENIED')`로 바꿔 던진다. Agent 동작은 그대로다.
- runner 쪽 실행 중 검사(`runners/playwright/session.mjs:32-36` route 차단, `actions.mjs:19-20`)는 runner에 남기고, 교집합한 `allowedOrigins`를 넘긴다.
- 비밀 입력 직전 재확인: `ctx.type(target, {secretRef})`·`input` 액션이 비밀값을 쓸 때 runner가 현재 `page.url()` origin 또는 Appium 현재 패키지·번들 ID를 다시 확인한다. 다르면 `POLICY_DENIED`.

## A3. 촬영 관문

- 허용 = `job.capturePolicy` ∩ 노드 정책 ∩ Engine 사전 검사 ∩ 점유 유효. 하나라도 금지면 금지다. **민감 실행**은 `plan.secretRefs.length > 0`(플러그인 `with`의 `secretRef` 포함)이며, 이때 스크린샷·기기 로그·영상·녹화는 모두 금지다.
- `createRunArtifacts`(`core/runtime/artifacts.mjs:6`)가 `capture: {screenshots, deviceLogs, liveVideo, recording}`를 받는다. 검사는 **두 번**이다: adapter를 부르기 전, 그리고 실제 파일을 쓰기 직전(그 사이 점유를 잃었을 수 있다).
- `saveObservation`(`core/observations.mjs:8`)도 같은 값을 받는다. 금지면 이미지 검사 노드는 `UNSUPPORTED_CAPABILITY`(blocked)다.
- 실패 자동 스크린샷(`core/runner.mjs:74`)·runner 로그 수집도 같은 관문을 지난다. 금지면 건너뛴다(실패 판정은 그대로).
- `--check-only` 출력의 `capture`가 노드 데몬이 영상·기기 로그를 켤지 정하는 유일한 근거다. 이 값이 오기 전에 받은 영상 시작 명령은 버린다. 점유를 잃으면 데몬은 버퍼의 프레임·로그를 버린다.
- **점유 상실 전달**: Engine은 점유를 모른다. 데몬이 점유를 잃으면 `--control-stdin`으로 취소 줄을 보내고, Engine은 그 순간 촬영 허용을 철회한다(이후 adapter 촬영 호출 0회). 테스트는 민감 실행·취소 뒤 촬영 adapter 호출 횟수가 0인지 센다.
- **비밀 참조 통합**: 일반 노드의 `secretRef`와 플러그인 `with`의 비밀 파라미터를 `prepareExecution`에서 한 목록(`plan.secretRefs`)으로 모은다. 이 목록으로 민감 실행 판정, 실행 전 존재 확인(없으면 `SECRET_NOT_FOUND`), 호출마다 「이 invocation에 허용된 참조인가」 검사(아니면 `POLICY_DENIED`), 입력 직전 origin·foreground 앱 재확인을 한다.

## B1. `plugin` 노드 계약

```json
{ "id": "enterOtp", "type": "plugin", "plugin": { "name": "otp-input", "version": "1.0.0" },
  "with": { "length": 6, "code": { "secretRef": "qa.test.otp" } }, "timeoutMs": 10000 }
```

| 파일 | 변경 |
| --- | --- |
| `contracts/schemas/qa.schema.json:94-1615` 노드 `oneOf` | `plugin` 변형 추가(`additionalProperties:false`, `retry` 금지) |
| `qa.schema.json:3104,3134,4574` authoring 노드 | 같은 변형 추가. `repeat` 본문 허용 여부는 `core/authoring/expand.mjs:32`에서 허용으로 |
| `qa.schema.json:2544` `plan` | `requiredPlugins: [{name, version, bundleSha256, requires}]` |
| `qa.schema.json:2026-2185` `event` | 바꾸지 않는다. 플러그인은 `step.*` 이벤트 하나로 나온다. 내부 호출 기록은 `evidence.json`에 넣는다 |
| `packages/core/compiler.mjs:29-30` | `requiredActions`에 각 플러그인 `requires.actions`를 합치고, `with` 안 `secretRef`를 `secretRefs`에 넣고, `requiredPlugins`를 만든다 |
| `packages/core/validation/nodes.mjs:4` | 플러그인 노드: 이름 형식, `with`를 `plugin.json`의 `params` 스키마로 검사(Ajv), 비밀 파라미터는 `secretParams`에 선언된 것만 |
| `packages/core/validation/variables.mjs:7` | `with` 안 변수 참조를 할당 검사에 포함 |
| `packages/core/codecs/blueprint-xml.mjs:23-29` | `plugin`·`with`를 각각 JSON CDATA 자식으로 왕복 |
| `packages/core/xml.mjs`, `core/schema.mjs`, `core/index.d.ts`, `scripts/generation/types.mjs`, `contracts/manifest.json`, `scripts/check-foundation.mjs` | 새 노드·스키마의 XML 쓰기, 공개 타입, 계약 목록, 기초 검사 경로. JSON → XML → JSON 해시 일치 테스트(일반·`repeat` 안 플러그인) |

- `packages/cli/commands/documents.mjs`의 `compileBlueprint`와 `packages/core/authoring/expand.mjs`의 마지막 `compileBlueprint(expanded)`에도 같은 manifest 목록을 넘긴다. 예제의 `repeat`은 JSON 작성 문서를 먼저 펼치고 결과 Blueprint를 XML로 왕복한다.
- compiler는 플러그인 manifest가 있어야 `requires`를 합칠 수 있다. `compileBlueprint(document, {plugins})`로 manifest 목록을 받는다. `aqa job`은 `job.json`에서, 로컬 `aqa run`·`validate`·`plan`은 `--plugins-dir`(QA 저장소 `shared/plugins`)에서 읽는다. B에서만 세 명령과 `expand`·`resolve`의 catalog·args에 선택 인자를 추가한다. opt-in이 없으면 로컬 소스를 탐색하지 않는다. manifest가 없는 플러그인 노드는 `INVALID_DOCUMENT`.
- `plugin.json`: `schemaVersion: "qa.plugin/v1", name, version, pluginApi, platforms, params(JSON Schema), requires{actions, secretParams, mobileCommands, capabilities}, limits{timeoutMs ≤ 30000, maxCalls ≤ 50}`. 이 스키마도 `qa.schema.json`에 `qa.plugin/v1`로 넣는다.

## B2. plugin host

core는 runner·CLI를 import할 수 없다. 그래서 plugin host는 **CLI에서 만들어 `executePrepared`에 주입**한다(adapter와 같은 방식).

```text
packages/cli/execution/plugin-host.mjs     Worker 생성·메시지 처리·종료
packages/cli/execution/plugin-worker.mjs   Worker 안: run(ctx, params) 호출
packages/cli/execution/plugin-loader.mjs   유일한 동적 import 지점(data: URL). 아키텍처 검사기에 이 파일만 허용하는 규칙을 더한다
packages/core/runtime/node.mjs:5,19-54     executeNode 세 번째 인자에 pluginHost 추가 → pluginHost.invoke(node, ctx)
```

- `scripts/architecture/exceptions.json`에 예외를 늘리지 않는다. 대신 검사기 규칙에 「`plugin-loader.mjs`의 `data:text/javascript` import만 허용」을 명시하고 다른 파일의 계산된 import는 그대로 막는다.

| `ctx` 메서드 | Engine 동작 | `requires` 선언 |
| --- | --- | --- |
| `ctx.action(action, params)` | 기존 계약 액션. 노드와 같은 인자 검증·정책·시간·증거 제한을 적용하고 원본 값은 반환하지 않는다 | `actions`에 해당 이름 |
| `ctx.type(target, text \| {secretRef})` | 액션 `input` | `actions: ["input"]`, 비밀값이면 `secretParams` |
| `ctx.tap(target)` | 액션 `tap` | `actions: ["tap"]` |
| `ctx.waitFor(target, {timeoutMs})` | 액션 `waitFor` | `actions: ["waitFor"]` |
| `ctx.find(target)` → 핸들 | 선택자 해석 | `capabilities: ["find"]` |
| `ctx.platform` | 읽기 전용 플랫폼 문자열. 호출이 아니다 | `platforms` |
| `ctx.log(message)` | 허용한 진단만 길이 제한·마스킹 후 기록 | `capabilities: ["log"]` |
| `ctx.gesture(actions)` | W3C Actions(pointer·key). Appium W3C Actions 요청, Playwright `mouse`·`keyboard`·`touchscreen`으로 실행 | `capabilities: ["gesture"]` |
| `ctx.mobile(name, args)` | Appium `executeScript('mobile: <name>', args)` | `mobileCommands: [이름]`. 노드·Checker 정책의 허용 목록에 있어야 실행 |
| `ctx.key(key)` | 키 입력, Android 뒤로 가기·홈 등 하드웨어 키 | `capabilities: ["key"]` |

- 셋은 4B 릴리스에 한 번 넣는다. `mobile:` 허용 목록(드라이버 고정 버전별 검증 후보: UiAutomator2 `swipeGesture`·`scrollGesture`·`longClickGesture`·`dragGesture`·`pinchOpenGesture`·`pinchCloseGesture`·`acceptAlert`·`dismissAlert`, XCUITest `swipe`·`scroll`·`dragFromToForDuration`·`pinch`·`tap`·`alert`)은 정책 데이터라 관리자가 늘려도 Engine 릴리스가 없다.
- 실제 허용은 플랫폼·드라이버 버전별 계약 테스트를 통과한 명령·인자만 정책에 등록한다. `mobile`로 shell·파일·임의 스크립트 경로를 허용하지 않는다.
- 웹에서 `mobile`은 `UNSUPPORTED_CAPABILITY`(blocked)다. `gesture`의 멀티터치는 Playwright에서 지원하는 범위만 허용하고 나머지는 같은 코드로 막는다.

| 항목 | 규칙 |
| --- | --- |
| 실행 | 플러그인 단계마다 `invocationId`를 새로 만들고 `new Worker(plugin-worker.mjs, {workerData:{source, params, invocationId}, resourceLimits, env: {}})` |
| 메시지 | Worker의 `ctx`는 `postMessage({invocationId, id, op, args})`만 한다. host는 `requires`·정책·호출 수·남은 시간을 검사하고 **기기 명령을 한 번에 하나씩** 순서대로 adapter의 기존 액션 또는 B에서 추가할 `find`·`gesture`·`mobile`·`key` 전용 메서드로 넘긴다. 플랫폼별 허용 인자 스키마·크기·동작 수를 검사한다. 호스트가 거절한 호출은 Worker가 오류를 무시해도 단계 실패로 남긴다. adapter에 `AbortSignal`을 준다 |
| 반환 | `find`는 불투명 핸들 문자열, 나머지는 `{ok:true}` 또는 오류 코드. 원본 Element·Locator·page를 넘기지 않는다 |
| 비밀값 | Worker에는 `secretRef` 이름만 간다. 값은 host가 `secretResolver`로 꺼내 adapter에 직접 넘긴다 |
| 시간 | 단계 기한 = min(전체, 노드 `timeoutMs`, manifest `limits.timeoutMs`, 30초). 기한·취소 때 ① `invocationId`·호출 권한 폐기 ② `AbortSignal` 전파 ③ `worker.terminate()` 대기(최대 2초) ④ 진행 중 adapter 명령 종료 대기(최대 5초). 그 뒤 온 메시지는 무시 |
| 정리 실패 | ③·④ 상한 안에 끝났는지 확인할 수 없으면 결과는 `PLUGIN_ERROR`(infra_error)이고 `result.json`에 `cleanupState: "dirty"`를 남긴다. 기기 격리는 노드가 이 값을 보고 정한다. 종료 코드 3 전체를 격리로 잇지 않는다 |
| 기록 | `step.started`/`step.finished` 하나. 내부 호출 `{index, op, durationMs, ok}`를 evidence에 남긴다. 인자 값은 남기지 않는다 |

| 상황 | 코드 | 판정(종료 코드) |
| --- | --- | --- |
| 요소 없음·요소 대기 시간 초과 | 기존 `ELEMENT_NOT_FOUND`·`TIMEOUT` | failed(1) |
| 플러그인 자체 기한 초과·무한 루프·Worker 무응답 | `PLUGIN_ERROR` | infra_error(3) |
| Worker 예외·비정상 종료 | `PLUGIN_ERROR` | infra_error(3) |
| 선언 밖 호출·정책 위반 | `POLICY_DENIED` | blocked(4) |
| 원문 해시 불일치·필수 출처 누락(job.json 검사) | `POLICY_DENIED` | blocked(4). Checker·팜에는 `rejected`로 보인다 |
| 취소 | 기존 | cancelled(5) |

- B에서 `qa.result/v1`에 선택 필드 `cleanupState: clean|dirty`, `qa.evidence/v1`에 선택 배열 `pluginCalls`를 추가한다. 호출에는 `nodeId`로 단계도 연결한다. `core/runner.mjs:92`와 `core/runtime/report.mjs:10-14`에서 저장한다. 일반 실행 출력은 유지한다. 누락·손상으로 종료를 확인할 수 없으면 노드가 정리 실패로 처리한다.
- `runtime/node.mjs`의 일반 `bounded` 경쟁으로 단계 종료를 앞당기지 않는다. 성공·실패 모두 권한 폐기와 진행 중 명령 종료 확인 뒤에만 다음 단계로 간다. Worker와 명령 종료 대기는 동시에 시작하고 점유 강제 종료 시한을 넘기지 않는다.
- Worker는 실수·무한 루프를 끊는 장치이고 보안 경계가 아니다. 경계는 Checker의 플러그인 승인이다.
- 정적 검사 `checkPluginSource(source)`: `acorn`(작은 파서) 하나를 추가한다. 허용 목록 AST(최상위는 `export default async function`, 식별자는 `ctx`·`params`·지역 변수, `import`·`require`·`eval`·`Function`·`globalThis`·`process` 금지). CI와 `--check-only`가 같은 함수를 쓴다.

## 테스트

| 파일 | 내용 |
| --- | --- |
| `tests/job.test.mjs` | 인자 규칙, `job.json` 해시 불일치, check-only 출력, env fallback 없음, 종료 코드 대응이 `run`과 같음 |
| `tests/policy.test.mjs` | 교집합·origin·appId·secretRefs·capture 표 테스트, Agent가 같은 결과를 내는지 |
| `tests/plugin.test.mjs` | 선언 밖 호출 거절, 시간 초과 뒤 늦은 호출 무시, 동기 무한 루프 종료, 비밀값이 Worker에 안 감, `PLUGIN_ERROR` 분류, 촬영 금지 |
| `tests/refactor-contract.test.mjs` | 새 스키마·`plan.requiredPlugins` 바이트 고정 |

`npm run verify`(foundation → architecture → spec → contract → types → test)가 통과해야 한다. 아키텍처 규칙 예외(`scripts/architecture/exceptions.json`)는 늘리지 않는다.

## 하지 않는 것

- shell·HTTP·파일 접근 `ctx`, 플러그인의 외부 패키지 import.
- `aqa run`·Agent의 기본 동작 변경. 기존 계약 버전 덮어쓰기.
- Engine이 Checker·팜 프로토콜을 아는 것. `aqa job`은 파일과 stdin/stdout만 안다.
