# Tasks

2026-11-26 로컬 후보 alpha.11(계약 0.3.0-draft.3)은 전체 212 tests와 독립 패키지 인수를 통과했다. Checker가 같은 아카이브의 173개 파일을 대조하고 실제 Chromium 결과를 서버·웹에서 검토했다. Android 및 iOS는 Appium 응답 fixture로 확인했으며 실제 앱 설치, Inspector 및 기기별 좌표 대조는 열려 있다. 패키지 SHA-256은 `579a6c5b21a7eab672732905b0d3973223d28332d7fae3f0925e4e3a5f2dd767`이다.

## 1. 계약과 회귀 기준

추가 인수에서 Android 16 에뮬레이터와 설치 APK로 UiAutomator2의 문자열 배율 처리 오류를 재현하고 수정했다. alpha.11 candidate-2 SHA-256은 `374d4e2440c82624e0fac53112e3c0bd2c97e4e89c47f8baf30431666932104b`다. 같은 1080×2340·2.75 조건에서 정상 2회, 폭 1 차이 실패, 잘못된 16×16 PNG 실패, 두 번째 시나리오 통과를 확인했다. 전환 상태 단언을 생략하면 이전 프레임이 일치할 수 있다. Android·iOS 실기기 항목 4.1과 4.2는 열린 상태다.

- [ ] 1.1 alpha.10 입력·결과를 고정 fixture로 보존하고 웹 안정화, native profile/ROI/rect, manual_required reason과 report를 versioned schema·타입·예제에 정의한다. Checker가 소비할 정상/실패/blocked 예제를 제공한다.
- [ ] 1.2 compiler·validate·plan의 무세션 사전검사와 XML/JSON/YAML 의미 왕복, 미지 필드·단위·누락 selector·초과 예산 거부를 검증한다.
- [ ] 1.3 필수 비교 프로필과 추적 메타데이터를 구분하고 서로 다른 빌드 비교, 불명확한 좌표계, 비밀·민감 입력 차단을 contract test로 고정한다.

## 2. 웹 반복 관측

- [x] 2.1 Playwright readiness 후 지정 ROI에 제한된 안정 표본을 수집하고 마지막 안정 표본을 기존 이미지 비교기에 전달한다.
- [ ] 2.2 실제 Chromium에서 모달 전환·움직임 지속·취소·민감 입력을 재현하고, DPR별 crop과 alpha.10 단일 캡처 호환을 확인한다.
- [x] 2.3 입력 폼 정상 2회, 간격 16→20 CSS px와 아이콘 누락 대조군을 실행해 각 단언과 보고서·이미지 해시를 확인한다.

## 3. 실기기 어댑터와 증거

- [x] 3.1 Appium 실제 세션의 프로필 수집·출처/단위·비식별화를 구현하고 Android/iOS 응답 누락·회전·연결 해제 fixture를 통과시킨다.
- [x] 3.2 기존 PNG 자원 제한·비교 worker·증거 저장을 재사용해 네이티브 전체/ROI 비교, 민감 화면 차단, baseline/actual/diff 등록을 구현한다.
- [ ] 3.3 고유 native selector의 rect·간격을 관측하고 플랫폼별 단위/원점 변환을 검증한다. 다중 매칭과 미확인 변환을 blocked로 시험한다.
- [x] 3.4 수동 단계 도달, 첫 실패, transport 장애, 세션 종료 실패를 구분하고 후속 조작 중단·원래 판정 보존·새 run 재실행을 확인한다.

## 4. 제품 인수 및 패키지 인계

- [ ] 4.1 가이드 §10에 따라 Android 실기기·설치 APK·테스트 계정 상태·드라이버 버전을 기록하고 Inspector로 실제 요소를 확인한다. 정상 2회, 틀린 기대값/이미지 1회, 두 번째 시나리오 추가를 공통 코드 수정 없이 수행한다.
- [ ] 4.2 iOS 기기와 XCUITest 환경에서 동일 프로토콜을 독립 수행하고 앱/OS/방향/scale·좌표 검증 근거를 남긴다. 장비 부재 시 해당 플랫폼 인수 항목은 열린 상태로 기록한다.
- [x] 4.3 npm run verify와 독립 패키지 CLI/API 소비를 검증하고 실제 run/step별 증거, 미인수 플랫폼, 계약 버전·bundle/archive SHA를 Checker 담당자에게 제공한다. fixture 성공을 실기기 인수로 합산하지 않는다.
