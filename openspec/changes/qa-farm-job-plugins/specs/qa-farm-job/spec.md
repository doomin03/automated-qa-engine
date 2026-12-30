# Spec Delta

## Purpose

디바이스 팜 노드가 앱 설치 전에 정책을 확인하고, Agent와 같은 규칙으로 작업 묶음을 실행한다.

## ADDED Requirements

### Requirement: 작업 묶음 무결성

Engine은 `aqa job`이 받은 `qa.job/v1`의 스키마와 SHA-256이 맞지 않으면 실행하지 않아야 한다(SHALL).

#### Scenario: 해시 불일치

- **WHEN** `job.json`의 플러그인 소스나 blueprint가 기록된 해시와 다르다.
- **THEN** 종료 코드 4(`POLICY_DENIED`)로 끝나고 기기·세션을 만들지 않는다.

### Requirement: 설치 전 사전 검사

Engine은 `--check-only`에서 버전·해시·정책 교집합·슬롯·비밀 참조 존재 여부와 B부터 플러그인 manifest·소스를 정적으로 검사하고 플러그인 코드와 adapter를 실행하지 않아야 한다(SHALL).

#### Scenario: 허용된 촬영 범위 출력

- **WHEN** 작업 정책은 영상을 허용하지만 노드 로컬 정책이 금지한다.
- **THEN** 출력 한 줄의 `capture.liveVideo`는 `false`이고 종료 코드는 0이다.

### Requirement: 비밀값 공급

Engine은 `aqa job`에서 비밀값을 `--secrets-file`에서만 읽고 `plan.secretRefs`에 없는 항목은 버려야 한다(SHALL). 환경 변수 fallback을 쓰지 않아야 한다(MUST NOT).

#### Scenario: 파일에 없는 참조

- **WHEN** 필요한 `secretRef`가 파일에 없고 같은 이름의 `AQA_SECRET_*` 환경 변수가 있다.
- **THEN** `SECRET_NOT_FOUND`로 blocked(종료 코드 4)다.

### Requirement: 공통 정책과 촬영 관문

Engine은 `aqa job`·Agent·runner가 같은 정책 함수로 액션·origin·appId·secretRefs·촬영을 검사하게 해야 한다(SHALL). 빠진 촬영 항목은 금지로 본다. `plan.secretRefs`가 하나라도 있으면 모든 촬영을 금지하고, 촬영은 adapter 호출 전과 파일 기록 직전에 두 번 검사해야 한다(SHALL).

#### Scenario: 촬영 금지 실행의 실패

- **WHEN** `capture.screenshots`가 금지이고 단계가 실패한다.
- **THEN** 실패 자동 스크린샷을 만들지 않고 판정은 `failed` 그대로다.

### Requirement: 기존 명령 보존

Engine은 기존 입력의 `aqa run`·`aqa agent` 기본 동작·출력·종료 코드 대응을 바꾸지 않아야 한다(SHALL).

#### Scenario: Agent 종료 코드 확인

- **WHEN** Agent가 alpha.12의 `aqa run`을 실행한다.
- **THEN** 결과와 종료 코드 대응 검사(`child.mjs`)가 alpha.11과 같게 통과한다.
