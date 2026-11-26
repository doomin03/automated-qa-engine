# Design

## Context

alpha.10의 웹 어댑터는 readiness selector와 폰트를 기다린 뒤 viewport를 한 번 촬영한다. 기존 비교기는 해시가 있는 PNG와 CSS 영역, 색 채널 허용 차이·변경 픽셀 비율을 처리한다. Appium은 세션과 캡처를 지원하며 doctor/devices는 정적 진단이다. 현재 기능과 근거는 [웹 검사](../../../docs/design-checks.md), [Appium](../../../docs/appium.md), [결과 수명주기](../../../docs/package-api.md)에 있다.

## Goals / Non-Goals

- Vue 웹과 설치된 Flutter 앱에서 같은 상태를 다시 실행하여 이미지·수치 회귀와 비교 불가를 구별한다.
- 앱 내 Flutter 위젯 트리, 내부 padding·TextStyle 추출, 실물 인치 계산, 기기 자동 설치, Figma API와 임의 셸 실행은 범위 밖이다.

## Decisions

1. **기준과 상태.** 화면 ID·상태·플랫폼·프로필과 기준 해시를 연결한다. 앱 빌드는 실제 관측 출처 또는 호출자 선언 여부를 표시하는 추적 정보다. 비교 대상 빌드가 바뀌어도 같은 화면 조건이면 이전 승인 기준과 비교할 수 있다. 시안 PNG와 승인 캡처 선택·승인은 Checker가 소유한다.
2. **웹 안정화.** 기존 readiness 후에 선택 적용한다. 동일 영역·크기의 연속 두 표본에서 채널 허용 차이와 변화 비율을 계산한다. 안정화 허용치와 기준 대비 합격 허용치는 분리하며 첫 구현 기본 안정화 값은 둘 다 0이다. 유한 표본 간격·최대 횟수·step deadline 안에서 마지막 안정 표본 자체를 판정한다. 비교를 위해 배너를 누르거나 전역 타이머를 중지하지 않는다. 동적 요소는 시나리오에서 재현 가능한 상태를 선택하거나 관련 영역을 지정한다.
3. **실기기 관측.** 별도 Appium 세션을 중복 생성하지 않고 명시 실행 세션에서 캡처 전후 방향·좌표계와 PNG 크기를 확인한다. 드라이버가 보고한 window/viewport, scale 또는 density, 플랫폼·OS, 앱 식별자·빌드 출처를 필요한 범위에서 기록한다. Flutter MediaQuery·키보드 inset은 외부 조회로 추정하지 않는다. 민감한 원시 UDID·원문 capability·endpoint와 인증 정보는 보고서에 넣지 않는다.
4. **네이티브 비교.** PNG 영역은 원본 screenshot pixel 기준으로 처리한다. 수치는 명시적 단위의 접근성 element rect를 사용한다. Android px와 iOS point를 같은 단위로 가정하지 않는다. 드라이버의 단위·scale·원점 변환을 fixture와 실물로 확인한 조합만 정규화하고, 원시값과 변환 근거를 보고한다. 두 고유 요소의 수직 간격은 아래 요소 top에서 위 요소 bottom을 뺀다. 접근성 터치 영역과 실제 외곽 모양은 다를 수 있다.
5. **실행 계약.** 입력 사전검사는 세션 생성 전 종료한다. 실행 중 기대값 불충족은 failed, 필수 비교조건 부재나 수동 판정은 blocked와 구체 사유, transport/수집 장애는 infra_error, 취소는 cancelled를 사용한다. 이미 확정된 판정과 cleanup 오류는 각각 보존한다. 수동 대기는 실행을 종료하고 필요한 사람이름·계정값 없이 확인할 항목만 표시한다. 후속 재실행에는 새 run ID를 할당한다.
6. **증거와 보호.** nodeId와 기존 run/attempt/sequence·snapshot을 사용하며, check-report에서 비교 범위·단위·기대/실측·허용치와 artifactRefs를 연결한다. 기존 비밀 참조, 웹 비밀번호 입력, 증거 한도·deadline·취소·hash 검증을 안정화 표본에도 적용한다. 네이티브에 민감 상태를 명시하는 입력을 두고 수집을 요청하기 전에 차단한다. 실패 페이지 소스는 기본 수집 대상에서 제외한다.

## Risks / Trade-offs

- 폰트·OS·배율이 달라지면 정상 화면에도 이미지 차이가 생긴다. 비교 필수 프로필의 불일치·누락은 이유가 있는 blocked로 기록한다.
- 영역이 넓으면 작은 아이콘의 누락이 허용 비율 아래로 묻힌다. 파일럿은 전체 화면과 이름 있는 중요 영역을 따로 검증한다.
- 프로토콜 fixture가 실제 기기의 좌표를 대변하지 못한다. 플랫폼별 실기기 빌드·드라이버 버전과 실측 증거를 별도로 기록한다.

## Migration Plan

alpha.10 입력과 저장 결과의 기존 의미를 고정 fixture로 검증한다. 신규 옵션은 새 계약 버전에서 opt-in이며 기존 고정 bundle을 덮어쓰지 않는다. package·execution bundle·schema 및 영향 있는 타입/예제의 정확한 version/SHA와 지원·실물 인수표를 Checker에 전달한다. 문제 발생 시 기존 pin으로 기존 문서를 계속 실행하며 새 문서는 호환 오류를 표시한다.

## References

- 사용자 제공 「Appium QA 자동화 구축 가이드 v1.0」 §5·7·10의 실제 locator 확인, 사전검사, 실패 중단, 동일 시작 상태 재실행 및 실패 증적을 인수 절차에 반영한다.
- [우아한형제들 웹 시각 회귀](https://techblog.woowahan.com/17081/)의 캡처 시점 문제, [카카오엔터테인먼트의 6개월 운영 후기](https://tech.kakaoent.com/front-end/2023/230816-backstopjs-vrt2/)의 상태·폭별 검사, [토스 실기기 운영](https://toss.tech/article/tossion)의 단계별 증거를 참고했다.
