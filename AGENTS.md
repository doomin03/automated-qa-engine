# Automated QA engine

- 기존 기능 유지보수 재개 정보: [2026-11-13 핵심 컨텍스트](docs/handoff/context-20261113.md). 고정 alpha.10 인수와 locator apply 보류 상태를 먼저 확인한다.
- 기존 기능 유지보수는 먼저 README.md, docs/architecture/repository-audit.md, docs/architecture/system-design.md와 작업 대상 OpenSpec change를 읽는다.
- 작업 유형부터 정한다.
  - **팜 리팩토링**(`aqa job`, 공통 정책, 코드 플러그인): docs/architecture/farm-job-and-plugins.md와 openspec/changes/qa-farm-job-plugins를 먼저 읽는다. 전체 설계 정본은 Checker 저장소 docs/README.md(v3.7)다. 프로토콜은 Checker docs/04-protocols.md를 우선한다. 기존 handoff·alpha.6·Desktop 문장은 이 작업의 승인 상태가 아니다. A → 4A → B 순으로 별도 릴리스한다. B에서 기존 액션과 gesture·mobile·key를 함께 제공하며 이후 기능은 블록·승인 플러그인·허용 목록 데이터로 늘린다.
  - **기존 기능 유지보수**: 위 handoff, README.md, repository-audit.md, system-design.md와 해당 기존 change를 따른다.
- 문서는 한국어로 작성한다. OpenSpec 구조 제목과 SHALL/MUST는 영어로 유지한다.
- 초기 P1 로컬 preview 이후 사용자 승인으로 독립 패키지·시각/UX·유한 반복/capture·Appium adapter와 optional Agent까지 범위를 확장했다. 현재 alpha.6 Agent 교차 인수 결과는 docs/validation-alpha.6.md를 따른다. 모바일 protocol 구현과 실기기 미검증을 구분한다.
- Engine는 독립 패키지의 실행 스키마와 interpreter/adapter/API/CLI를, Checker는 사용자 웹(시나리오 배포·진행 확인), Flutter Desktop(개별 테스트 개발·실제 실행 요청), 서버/업무 상태를 소유한다.
- Flutter UI, Slack 인증, 중앙 사용자 DB를 engine에 도입하지 않는다. Dart/Node spike 후 ADR 001에서 Node ESM 런타임을 선택했다.
- scratch-3d는 읽기 전용 참조다. origin/feature의 설계와 실제 구현을 구분하고 인증 실패를 추측으로 메우지 않는다.
- 현재 npm lockfile과 고정된 OpenSpec 1.14.2를 사용한다. 전역 Codex 설정이나 사용자 자격증명을 변경하지 않는다.
- 계약 변경은 engine 명세 → engine 구현 및 contract test → release 고정 → checker 연동 순서다.
- 실제 검증한 tasks만 [x] 처리한다. P1/P2 구현 전 change를 archive하거나 openspec/specs에 구현 완료 기준으로 복사하지 않는다.
- 실행 결과와 업무 진행 상태를 분리하고 unsupported/infra_error/unrun을 성공으로 처리하지 않는다.
- shell 실행을 Flow 기본 액션으로 허용하지 않는다. secretRef만 커밋하고 artifact/log에는 실제 비밀값을 남기지 않는다.
- 사용자 수정 보존. reset --hard, clean -fd, force push 금지. 원격 push/merge는 별도 요청이 있어야 한다.
- worktree는 명시적 병행 작업 시에만 검토하며 유효한 HEAD가 필요하다. 이번 설정은 기존 checkout에서 수행한다.
- 검증: npm run verify. foundation/OpenSpec과 실제 Chromium 테스트를 포함한다. 실행 전 Playwright browser를 설치한다.


## Index

- docs/architecture/repository-audit.md - 저장소 현황과 소유 경계를 정리한 기준 문서다.
- docs/architecture/system-design.md - Engine 실행 구조의 기존 설계다.
- docs/architecture/farm-job-and-plugins.md - 디바이스 팜용 `aqa job`·공통 정책·코드 플러그인의 코드 설계다.
- openspec/changes/qa-farm-job-plugins/ - 위 코드 설계를 구현하는 OpenSpec change다.
- ../automated-qa-checker/docs/README.md - 전체 리팩토링 설계 v3.7 정본이다(Checker 저장소).
