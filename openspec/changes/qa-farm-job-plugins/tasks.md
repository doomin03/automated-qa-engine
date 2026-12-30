# Tasks

2026-12-30 설계만 확정했다. 구현 전이다. 코드 설계는 [docs/architecture/farm-job-and-plugins.md](../../../docs/architecture/farm-job-and-plugins.md)를 따른다.
묶음 A(1~3)와 묶음 B(4~5)는 **따로 릴리스**한다. 블록 해석·기본 액션·빠른 선택자(`qa.block/v1`·`aqa resolve` 포함)은 이 change에 없다(4A 전에 별도 change).

## 1. 공통 정책 (묶음 A)

- [ ] 1.1 `packages/core/policy.mjs`에 `intersectPolicy`·`checkExecutionPolicy`·`checkNativeStartup`·origin/appId 정규화를 옮기고 표 테스트(`tests/policy.test.mjs`)를 만든다.
- [ ] 1.2 Agent `materialize/policy.mjs`·`native.mjs`가 공통 함수를 부르게 바꾸고 기존 Agent 테스트가 그대로 통과하는지 확인한다.
- [ ] 1.3 비밀 입력 직전 현재 origin·foreground 앱 재확인을 runner에 넣는다.

## 2. `aqa job` (묶음 A)

- [ ] 2.1 `qa.job/v1` 스키마와 예제를 계약에 추가한다(`blueprintSnapshotHash`·`policySha256`·`source`·`engineVersion`·`contractVersion`·`engineContractSha256` 포함, `plugins`는 빈 배열). 해시 형식은 Checker `docs/04` 표를 따른다.
- [ ] 2.2 `prepareExecution`/`executePrepared`로 나누고 `run`·`job`은 실행까지, `validate`·`plan`은 준비까지만 쓰게 한다.
- [ ] 2.3 catalog·args·aqa·help에 `job`을 등록하고 `execution/job.mjs`를 만든다.
- [ ] 2.4 사전 검사·실행에 같은 `--slot`·`--policy`·`--secrets-file`을 사용하고, `--check-only`가 세션을 열지 않고 허용된 `capture`를 한 줄로 출력하는지 확인한다.
- [ ] 2.5 `loadSecretResolver(..., {envFallback:false})`와 일반 노드의 `plan.secretRefs` 한 목록(민감 판정·존재 확인 `SECRET_NOT_FOUND`·미허용 `POLICY_DENIED`)을 테스트한다.
- [ ] 2.6 촬영 관문(두 번 검사, 민감 실행 전부 금지, `--control-stdin` 취소 뒤 촬영 adapter 호출 0회)을 `artifacts.mjs`·`observations.mjs`·실패 자동 캡처·로그 수집에 연결한다.

## 3. 릴리스 A

- [ ] 3.1 alpha.12·`contractVersion`을 올리고 `build-contract`·`build-types`를 다시 만든다.
- [ ] 3.2 `npm run verify`를 통과하고 실제 결과를 이 파일에 기록한다.
- [ ] 3.3 Checker에 새 고정 정보를 넘긴다(Checker change `qa-farm-integration` 3단계).

## 4. 플러그인 (묶음 B)

- [ ] 4.1 `plugin` 노드·`qa.plugin/v1`·`plan.requiredPlugins`를 스키마(실행·authoring)·XML 코덱·`xml.mjs`·`index.d.ts`·`types.mjs`·`manifest.json`에 추가하고 JSON → XML → JSON 해시 일치를 테스트한다.
- [ ] 4.2 `prepareExecution`이 manifest의 `requires`를 합치고 validation이 `with`를 `params`로 검사한다.
- [ ] 4.3 `plugin-loader.mjs`(유일한 `data:` import)와 아키텍처 검사기 규칙을 만든다. `exceptions.json`은 늘리지 않는다.
- [ ] 4.4 `plugin-host.mjs`·`plugin-worker.mjs`: `invocationId`, 기기 명령 직렬화, `AbortSignal`, 상한 있는 `terminate()`·명령 종료 대기, 불확실하면 `cleanupState: "dirty"`.
- [ ] 4.5 `ctx`에 기존 액션(`action`·`type`→`input`, `tap`·`waitFor`·`find`·`log`·읽기 전용 `platform`)과 범용 기능 `gesture`(W3C Actions)·`mobile`(정책 허용 목록)·`key`를 연결하고, `errors.mjs` infra 목록에 `PLUGIN_ERROR`를 더한다.
- [ ] 4.6 정적 검사 `checkPluginSource`를 만들고 CI·`--check-only`가 같이 쓴다.
- [ ] 4.7 `tests/plugin.test.mjs`: 선언 밖 호출, 늦은 호출, 무한 루프(infra), 요소 시간 초과(failed), 비밀값 비노출, 촬영 금지.

- [ ] 4.8 4A 고정 버전 위에서 job의 플러그인 원문·해시·manifest 대조, `--plugins-dir` 선택 인자와 expand·resolve·XML 왕복, 사전 검사 코드 미실행, 일반·플러그인 참조 통합과 invocation별 제한을 테스트한다.
- [ ] 4.9 `result.cleanupState`·`evidence.pluginCalls` 계약·저장·공개 타입과 두 runner의 범용 메서드·미지원 처리를 검증한다. Checker 05의 27·28·29를 같은 번호로 기록한다.

## 5. 릴리스 B

- [ ] 5.1 4A와 다른 새 버전으로 Engine·`contractVersion`을 올리고 `npm run verify` 결과를 기록한다.
- [ ] 5.2 Checker에 새 고정 정보를 넘긴다(Checker change `qa-farm-integration` 4B).
