# Spec Delta

## Purpose

기존 액션으로 안 되는 QA 동작을 승인된 코드 플러그인으로 추가하되, 기기 조작·비밀값·증거의 최종 통제는 Engine에 남긴다.

## ADDED Requirements

### Requirement: 선언한 권한만 사용

Engine은 플러그인의 모든 `ctx` 호출을 manifest `requires`, 실행 정책, 호출 수·시간 한도로 검사한 뒤에만 adapter를 불러야 한다(SHALL).

#### Scenario: 기존 액션 위임

- **WHEN** 플러그인이 `ctx.action`으로 기존 계약 액션을 요청한다.
- **THEN** 같은 액션의 선언·플랫폼·인자·정책을 검사하고 이 호출도 한도에 포함한다.

#### Scenario: 선언하지 않은 액션

- **WHEN** `requires.capabilities`에 `gesture`가 없는 플러그인이 `ctx.gesture`를 부르거나, 허용 목록에 없는 `mobile:` 명령을 `ctx.mobile`로 부른다.
- **THEN** adapter를 부르지 않고 그 단계는 `POLICY_DENIED`(blocked)다.

### Requirement: 실행 중단

Engine은 플러그인 단계가 기한을 넘기거나 취소되면 Worker를 종료하고, 종료 뒤 도착한 호출을 실행하지 않아야 한다(SHALL).

#### Scenario: 동기 무한 루프

- **WHEN** 플러그인이 `while (true) {}`로 멈춘다.
- **THEN** 단계 기한에 Worker가 종료(`await terminate()`)되고 결과는 `PLUGIN_ERROR`(infra_error, 종료 코드 3)이며 정리 단계가 진행된다.

#### Scenario: 늦은 기기 명령

- **WHEN** 시간 초과 직전에 보낸 `ctx.tap`이 종료 뒤 host에 도착한다.
- **THEN** 폐기된 호출로 무시하고 기기에 보내지 않는다.

#### Scenario: 종료 확인 실패

- **WHEN** Worker 또는 진행 중인 명령이 종료 대기 상한까지 끝나지 않는다.
- **THEN** 이후 호출을 막고 `PLUGIN_ERROR`와 `cleanupState=dirty`를 결과에 남긴다.

### Requirement: 비밀값 비노출

Engine은 플러그인에 비밀 원문·비밀 파일 경로를 주지 않고 `secretRef` 이름만 전달해야 한다(SHALL).

#### Scenario: 비밀 입력

- **WHEN** 플러그인이 `ctx.type(selector, {secretRef})`를 부른다.
- **THEN** host가 값을 꺼내 adapter에 직접 넘기고, Worker 메시지·evidence·로그에는 값이 없다.

### Requirement: 실패 분류

Engine은 플러그인 코드 예외·Worker 비정상 종료·플러그인 기한 초과를 제품 실패가 아닌 `PLUGIN_ERROR`(infra, 종료 코드 3)로 분류해야 한다(SHALL). 플러그인이 부른 기존 액션의 요소 없음·요소 대기 시간 초과는 기존처럼 failed다.

#### Scenario: 플러그인 예외

- **WHEN** 플러그인이 `TypeError`를 던진다.
- **THEN** 결과는 `infra_error`이고 실패 원인에 플러그인 이름·버전이 남는다.

### Requirement: 계약 버전

Engine은 `plugin` 노드를 추가할 때 엔진 버전과 `contractVersion`을 올리고 기존 계약 묶음을 덮어쓰지 않아야 한다(SHALL).

#### Scenario: 기존 고정 유지

- **WHEN** alpha.11 계약 sha로 고정한 소비자가 있다.
- **THEN** alpha.11 묶음 파일과 sha는 바뀌지 않는다.

### Requirement: 범용 기기 기능

Engine은 플러그인 `ctx`에 `gesture`(W3C Actions)·`mobile`(Appium `mobile:` 명령)·`key`를 한 번에 제공해야 한다(SHALL). `mobile:` 명령은 정책 데이터의 허용 목록으로만 제한하고, 허용 목록을 늘리는 데 Engine 릴리스가 필요하지 않아야 한다(SHALL).

#### Scenario: 새 제스처 기능 추가

- **WHEN** 관리자가 `mobile: pinchOpenGesture`를 쓰는 플러그인을 추가하고 허용 목록에 그 명령을 넣는다.
- **THEN** 같은 Engine 버전에서 플러그인이 실행되고, 허용 목록에 없는 다른 `mobile:` 명령은 `POLICY_DENIED`다.
