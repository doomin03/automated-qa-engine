# Design

## Context

코드 수준 설계는 [docs/architecture/farm-job-and-plugins.md](../../../docs/architecture/farm-job-and-plugins.md)에 있다. 이 문서는 결정만 요약한다.
전체 아키텍처·프로토콜 정본은 Checker 저장소 `docs/`(v3.7)다.

## Goals / Non-Goals

- Goals: 팜 노드가 설치 전에 정책을 확인하고, 같은 규칙으로 실행하며, 플러그인을 Engine 재배포 없이 늘린다.
- Non-Goals: 팜 프로토콜 구현, Git 접근, shell·HTTP·파일 플러그인, 보안 격리 수준의 샌드박스.

## Decisions

1. **`aqa job`은 기존 실행 클로저를 공유한다.** `execution.mjs:14-24`를 함수로 빼서 `run`과 `job`이 같이 쓴다. 종료 코드 체계는 유지하고 B에서 `PLUGIN_ERROR` 직접 예외를 3으로 매핑한다.
2. **정책은 `core/policy.mjs` 최상위.** runner가 import할 수 있어야 하고 `core/validation`·`core/runtime` 계층 규칙을 지킨다.
3. **플러그인은 Worker + 메시지 `ctx`.** `bounded()`는 경쟁만 하고 작업을 멈추지 않으므로, 시간 초과·취소는 `worker.terminate()`로 끊는다. Worker는 보안 경계가 아니다. 경계는 Checker 승인이다.
4. **plugin host는 CLI에서 주입.** core는 runner·CLI를 import하지 않는다(`scripts/architecture/graph.mjs:100-105`).
5. **이벤트 스키마는 그대로.** 플러그인은 단계 하나, 내부 호출은 evidence에 기록한다. B에서 result의 `cleanupState`와 evidence의 `pluginCalls`를 선택 필드로 추가한다.
6. **버전을 올린다.** 같은 엔진 버전에 계약을 덮어쓰면 Agent 고정 sha가 깨진다.

## Risks / Trade-offs

- 같은 프로세스 Worker는 승인된 코드의 악의를 막지 못한다. 민감 실행 격리가 필요해지면 같은 메시지 `ctx`로 자식 프로세스 + 별도 OS 계정으로 옮긴다.
- 정적 검사 파서(`acorn`) 의존성이 하나 늘 수 있다.

## Migration Plan

alpha.12(묶음 A) → Checker 고정 → 팜 3단계부터 `aqa job` 사용. 4A 별도 릴리스 → 이후 새 버전(묶음 B) → Checker 고정 → 팜 4B. 0~2단계 팜은 alpha.11 `aqa run`을 쓴다.
