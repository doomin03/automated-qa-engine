# 웹 시각 회귀의 반복 노이즈와 변경 검출 점검

`scripts/visual_calibration.py`는 이미 실행된 Engine 이미지 검사의 차이 PNG를 모아, 선택한 허용치로 정상 재촬영과 의도적 변경을 구분할 수 있는지 검사한다. Engine의 웹 이미지 검사 `assertImage`가 생성한 `qa.result/v1`, `qa.checkReport/v1`, 기준·실제·차이 PNG가 입력이다. 분석기는 입력 파일을 읽고 표준 출력에 JSON을 기록한다.

## 재현 가능한 예제

w1 엔진 루트에서 Python 3.12와 Pillow를 사용한다. 아래는 별도 개발 가상환경을 만드는 예다.

```powershell
py -3.12 -m venv artifacts/visual-env
$qaPython = '.\artifacts\visual-env\Scripts\python.exe'
& $qaPython -m pip install Pillow==13.0.0
& $qaPython -B tests/visual_calibration_test.py --example artifacts/calibration-example
& $qaPython -B scripts/visual_calibration.py --node hero --unchanged artifacts/calibration-example/repeat-1 artifacts/calibration-example/repeat-2 --changed artifacts/calibration-example/mutation
& $qaPython -B tests/visual_calibration_test.py -v
```

예제 생성에는 새 출력 폴더를 사용한다. 같은 이름의 실행 디렉터리가 이미 있으면 중단한다. 10×10 합성 이미지에서 정상 재촬영 2건은 각각 0·1픽셀, 의도적 변경 1건은 4픽셀 차이다. 현재 비율 0.01에서 종료 코드 0, 관측 분리 구간은 `[0.01, 0.04)`, 흔들린 영역은 좌상단 1픽셀이다. 같은 분석 명령 끝에 `--max-diff-ratio 0.04`를 붙이면 의도한 변경이 통과해 `missedMutations=1`, 종료 코드 1을 얻는다. 합성 예제는 실제 브라우저 테스트나 서비스 품질 수치가 아니다.

## 별도로 촬영한 화면으로 허용치 확인

먼저 반복 촬영과 의도적 변경으로 허용치 후보를 정한다. 그 뒤 새로 수집한 정상 화면과 다른 결함 화면을 각각 한 건 이상 준비한다. 아래 합성 예제에서는 보정군에 1% 허용치를 지정하면 세 실행을 모두 구분한다. 새 정상 화면은 2픽셀 흔들리고 새 결함은 1픽셀만 변하므로 검증군에서는 오탐 1건과 누락 1건이 발생한다.

```powershell
$sampleRoot = 'artifacts/calibration-example'
& $qaPython -B scripts/visual_calibration.py --node hero --max-diff-ratio 0.01 `
  --unchanged "$sampleRoot/repeat-1" "$sampleRoot/repeat-2" --changed "$sampleRoot/mutation" `
  --validation-unchanged "$sampleRoot/validation-normal" --validation-changed "$sampleRoot/validation-mutation"
```

최상위 `samples`, `observedRange`, `repeatNoise`, `status`는 보정군의 결과다. `validation.falseAlarms`는 실제 정상 화면을 차이로 판정한 수이고 `validation.missedMutations`는 결함을 허용한 수다. 각 검증 실행의 `runId`로 증거를 열어 `engineVerdict`와 후보 허용치의 `testedVerdict`를 대조한다. 두 군 중 하나라도 오탐 또는 누락이 있으면 명령은 1을 반환한다. 동일 실행 ID의 재사용, 검증군 한쪽 누락, 비교 조건 불일치는 2로 종료한다. 양쪽 검증 옵션을 생략하면 보정군만 분석한다.

팀은 검증 표본의 기기·테마·언어와 결함 라벨을 별도로 기록한다. 실행 ID는 재사용을 검출하지만 화면의 정답과 표본 구성은 담당자가 확인해야 한다. 검증 결과를 보고 허용치를 재조정했다면 새 표본을 수집해 다시 확인한다.

## 실제 화면에 적용

1. 운영자가 승인한 한 기준 이미지와 동일한 검사 노드·프로필·채널 허용치에서 정상 빌드를 여러 번 독립 실행한다. 동일 상태·언어·테마·뷰포트와 폰트 준비를 확인한다.
2. 문구 누락, 요소 이동, 색 변경 등 중요한 결함을 각각 의도적으로 도입한 결과를 독립 실행한다. 비교 대상과 변경 라벨은 운영자가 정한다. 유효한 같은 조건의 `assertImage` 증거가 필요하다. Android 스크린샷만 있는 실행과 캡처가 차단된 화면에는 적용할 수 없다.
3. 위 분석 명령의 정상·변경 경로를 실제 run 디렉터리로 교체한다. 같은 노드의 최종 실행이어야 하며 실패를 입력에 쓸 때는 해당 노드의 이미지 단언이 원인이어야 한다. 파일 개수와 해시, 기준·프로필·엔진 버전·크기를 대조한다. 같은 run ID를 두 표본으로 지정하면 중단한다.
4. 종료 코드 0은 주어진 표본을 분리했다는 뜻이다. 1이면 오탐·미탐 수와 각 run의 비율을 검토한다. 2는 표본 부족, 비교 불가, 증거 불일치 등 입력 문제다. 최대 32개 실행과 PNG 1개당 10 MiB/16,777,216픽셀을 지원한다.
5. `repeatNoise.boundsXYXYExclusive`는 정상 diff 합집합의 좌·상·우·하 픽셀 좌표(우·하 미포함)다. 사각형 내부에 안정된 픽셀도 포함될 수 있다. `unionPixels`는 실제 흔들린 픽셀 수다. `observedRange`의 상한은 미포함이며 두 그룹이 겹치면 null이다. 표본을 추가해 별도 빌드에서 재검증한 후 팀 리뷰로 허용치를 정한다. 실행 중 허용치·마스크·기준 이미지의 자동 수정은 없다.

비교 알고리즘과 PNG 생성은 고정 제품 엔진의 책임이다. 현재 w1 main의 alpha.2는 이 보고서를 생성할 수 없으며, 분석기 테스트는 재현용 합성 증거만으로 실행할 수 있다. 입력 형식은 alpha.10 pin과 일치하는 체크포인트의 웹 이미지 보고 형식에 맞췄다. 다른 diff 인코딩이 관측되면 지원하지 않는 입력으로 중단한다.

## 실제 Chromium 상호운용 검증

2026-12-01 엔진 체크포인트 0451fb7(alpha.8)을 독립 임시 디렉터리에 추출하고 lockfile로 의존성을 설치했다. Node 24.18.0, Chromium 156.0.8078.4, 400×200 화면에서 같은 기준으로 3회 실행했다. 정상 2회 모두 변경 0픽셀, 40×30 사각형 색상을 파랑에서 빨강으로 바꾼 1회에서 80,000픽셀 중 1,200픽셀(0.015)을 검출했다. 비율 0에서는 종료 코드 0이고 0.015에서는 변경 1건이 통과해 종료 코드 1을 반환했다. 이 과정에서 실제 엔진 프로필·기준 해시의 sha256: 접두사를 확인해 입력 검사를 수정했다. 합성 회귀도 다시 8개 통과했다.

이 PC의 Git 제외 증거는 artifacts/visual-calibration/alpha8-chromium-20261201 아래 repeat-1, repeat-2, mutation, analysis.json에 있다. 같은 폴더를 분석 명령에 전달하고 노드 이름은 check0을 사용한다. 검증 대상은 로컬 웹 fixture와 alpha.8 출력이다. alpha.10 패키지, Android 실기기 및 서비스 화면에서의 인수는 별도다.

2026-12-02에는 같은 alpha.8 체크포인트와 Chromium에서 400×200 화면을 다시 촬영했다. 보정군은 정상 2건과 40×30 사각형의 색 변경 1건, 검증군은 정상 재촬영 1건과 사각형을 오른쪽으로 1 CSS 픽셀 옮긴 1건이다. 색 변경은 1,200픽셀, 위치 이동은 양쪽 가장자리의 총 60픽셀이 달라졌다.

| 후보 허용 비율 | 보정 오탐 / 누락 | 독립 검증 오탐 / 누락 | 종료 코드 |
| --- | --- | --- | --- |
| 0 | 0 / 0 | 0 / 0 | 0 |
| 0.001 (0.1%) | 0 / 0 | 0 / 1 | 1 |

이 PC의 재현 명령은 아래와 같다. `--max-diff-ratio 0`으로 바꾸면 같은 다섯 실행에서 첫 행을 확인할 수 있다.

```powershell
$runs = 'artifacts/visual-calibration/alpha8-holdout-20261202'
& $qaPython -B scripts/visual_calibration.py --node check0 --max-diff-ratio 0.001 `
  --unchanged "$runs/repeat-1" "$runs/repeat-2" --changed "$runs/mutation" `
  --validation-unchanged "$runs/validation-normal" --validation-changed "$runs/validation-nudge"
```

2026-12-03에는 Checker 설치 스크립트로 검증한 제품 alpha.10에서도 같은 실험을 다시 수행했다. Chromium 156.0.8078.4의 독립 실행 5건에서 보정 색 변경은 1,200픽셀, 검증 위치 변경은 60픽셀이었다. 허용치 0의 종료 코드는 0이었고, 0.001의 종료 코드는 1로 검증군의 이동 결함 누락 1건을 보고했다. 위 명령의 `$runs`를 `artifacts/visual-calibration/alpha10-holdout-20261203`으로 바꾸면 제품 버전의 증거로 재현한다. 이 측정은 해당 웹 fixture를 대상으로 했다.
