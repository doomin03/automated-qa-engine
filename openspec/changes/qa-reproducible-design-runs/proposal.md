# Proposal

## Why

현재 웹은 PNG와 DOM 수치를 비교하지만 전환·배너의 캡처 시점에 따라 판정이 달라질 수 있다. 네이티브 어댑터는 캡처와 기본 단언을 제공하며 설치된 Flutter 앱의 화면 조건·시각 차이·요소 간격을 함께 검증하는 경로와 실기기 인수가 남아 있다.

## What Changes

- 기존 웹 reference/profile/ROI에 선택형 안정화 조건을 추가하고 한 실행 안에서 반복 관측의 종료 조건을 정한다.
- Appium 세션에서 실제 화면 프로필을 수집하고, 앱 소스 없이 기준 PNG 및 접근성 요소 사각형으로 검증 가능한 항목을 공개 계약에 추가한다.
- 공통 인수 절차에 구조 사전검사, 시작 상태, 정상 재실행, 의도한 실패, 사람 확인, 중단과 증거의 판별을 포함한다.
- Android 첫 실물 인수와 iOS 독립 인수를 분리한다. 실측 전에는 지원 능력과 실기기 인수 결과를 구분한다.

## Capabilities

### New Capabilities

- `qa-stable-web-capture` — 웹 상태·영역별 안정화와 제한시간 내 비교.
- `qa-native-design-observation` — 실기기 관측값·기준 이미지·접근성 요소 수치 검증.
- `qa-repeatable-run-acceptance` — 대상과 시작 조건이 명시된 반복 인수 및 결과 근거.

### Modified Capabilities

없음. 기존 동작은 열린 qa-design-ux-demo, qa-appium-adapter, qa-input-evidence-policy change에서 소비한다.

## Impact

Engine 공개 schema·compiler·CLI/API·Playwright/Appium adapter·report·계약 fixture가 대상이다. 시작점은 alpha.10이며 상대 제안은 automated-qa-checker의 `qa-design-review-workflow`다. 신규 계약과 패키지를 독립 검증해 version/SHA로 인계한다. 대상 앱 코드, Checker UI, 기기 서버 설치는 이 저장소의 산출물에서 제외한다.
