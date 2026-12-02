## ADDED Requirements

### Requirement: Validate comparable observations

The tool SHALL require 동일한 기준·환경의 정상 재촬영 두 건 이상과 의도적 변경 한 건 이상.

#### Scenario: Different profiles

- **WHEN** 서로 다른 프로필 또는 해시가 손상된 증거를 제공한다.
- **THEN** 비교를 중단하고 입력 오류를 반환한다.

### Requirement: Evaluate repeat noise and controls

The tool SHALL report 반복 변화 영역과 의도적 변경의 오탐·미탐 및 관측 구간.

#### Scenario: Overlap

- **WHEN** 정상군과 대조군 변화 비율이 겹친다.
- **THEN** 분리 구간이 없다는 결과와 검토 필요 상태를 반환한다.

#### Scenario: Immutable evidence

- **WHEN** 사용자가 허용치 후보를 바꾸어 실행한다.
- **THEN** 기존 엔진 판정과 기준 PNG를 보존한다.

### Requirement: Evaluate a fixed threshold on independent runs

도구는 별도로 지정한 정상·결함 검증군에 같은 허용치를 적용하고 검증군의 오탐·누락 및 실행별 판정을 따로 반환해야 한다(SHALL).

#### Scenario: A previously unseen regression is missed

- **WHEN** 보정군은 구분되지만 별도 결함 화면의 차이가 지정한 허용치 이하이다.
- **THEN** 보정군에서 구한 구간은 유지하고 검증 보고서에 해당 실행의 누락을 기록하며 종료 코드 1을 반환한다.

#### Scenario: Validation samples are incomplete or reused

- **WHEN** 정상·결함 검증군 중 하나가 비어 있거나 하나의 실행 ID가 여러 표본에 쓰이거나 비교 조건이 다르다.
- **THEN** 입력 오류로 종료 코드 2를 반환한다.
