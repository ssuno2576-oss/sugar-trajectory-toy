# 당 공동 궤적 분석 토이 패키지 — 한글 안내

합성 당 데이터로 곡선 적합부터 W2 구간과 가중중심까지 실행하는 예제입니다. 확정한 계산 절차를 함수와 명령행 도구로 정리했습니다. **실제 과원 데이터·논문 원고·경험적 나무 잔차는 포함하지 않습니다.**

이 문서는 한국어 안내이며, 저장소 첫 화면의 `README.md`에 영문 요약이 있습니다.

계산 정의는 [docs/method.md](docs/method.md), 검토 후 GitHub 업로드 순서는 [docs/github_upload_KO.md](docs/github_upload_KO.md)에 있습니다. 저장소 첫 화면의 [README.md](README.md)는 영문 요약 안내입니다.

## 1. 바로 실행하기

Python 3.11 이상에서 압축을 푼 저장소 폴더로 이동한 뒤 실행합니다.

```bash
python -m pip install -e .
sugar-trajectory demo --out outputs/demo --seed 42
```

Windows에서 명령 이름을 찾지 못하면 같은 작업을 다음과 같이 실행할 수 있습니다.

```bash
python -m sugar_trajectory demo --out outputs/demo --seed 42
```

여섯 합성 시즌 × 다섯 반복 × 열한 관측일의 예제를 생성합니다. 기본 시나리오(`sugar_like`)는 과당·포도당·소르비톨이 먼저 오르고 자당이 후기에 가속하는 질적 패턴을 임의 단위로 흉내 낸 것으로, 실제 측정값이 아닙니다. 관측일은 30–180 DAFB의 15일 간격이며, `Toy01`–`Toy06`은 실제 연도가 아닌 합성 시즌 이름입니다. 농도는 임의 단위입니다.

제공한 수치 점검과 미리보기에 사용한 라이브러리 버전은 `requirements-repro.txt`에 기록했습니다. 같은 버전으로 실행하려면 다음 순서를 사용합니다.

```bash
python -m pip install -r requirements-repro.txt
python -m pip install -e . --no-deps
```

### 생성되는 파일

| 파일 | 내용 |
| --- | --- |
| `synthetic_data.csv` | 생성한 합성 데이터 |
| `transition_summary.csv` | 검출 여부, onset·peak·centroid·end·폭, 경계 제한 여부 |
| `fit_diagnostics.csv` | 당별 적합 진단과 FITPACK 내부 knot 수 |
| `angle_profiles.csv` | 방향각 프로파일 |
| `fitted_curves.csv` | 평가 격자에서의 적합 농도와 정규화 좌표 |
| `demo_overview.png`, `.pdf`, `.svg` | 농도·방향각·시즌별 중심을 비교하는 그림 |
| `run_manifest.json` | 실행 설정과 출처 기록 |

이 토이 예제는 계산 흐름과 출력 해석을 보여 줍니다. 두 곡선 사이의 중심 차이와 경계 제한(`*`)이 어떻게 표시되는지 확인하는 용도이며, 생성에 쓴 후기 자당 상승 시점을 복원하는지 검증하는 예제가 아닙니다. 논문에서 수행한 경험적 시뮬레이션과 변동 구조를 재현하거나, 논문의 75.1%·100% 검출률을 재계산하는 예제는 아닙니다.

## 2. 패키지의 계산 순서

1. 각 당에 곡선을 적합합니다.
2. 35–175 DAFB의 적합곡선 범위로 각 좌표를 정규화합니다.
3. 네 당의 변화속도 벡터를 구합니다.
4. 두 시점의 단위 변화속도 벡터 사이 각도를 계산합니다.
5. W1 또는 W2 탐색 범위의 내부 피크를 선택합니다.
6. 피크 높이의 절반 이상인 연결 구간과 각도 가중중심을 계산합니다.

공개 예제는 보충 진단·시뮬레이션 구현과 같이 기존 격자 중 40 DAFB 이상인 점부터 175 DAFB까지 방향각 프로파일을 계산합니다. 본문 연평균 프로파일의 계산 루틴은 35–175 DAFB 전체에서 방향각을 계산한 뒤 탐색 범위에 따라 피크를 선택합니다. 두 구현 모두 정규화에는 35–175 DAFB 격자를 사용합니다. Curvature 결과는 보조 출력으로 함께 확인할 수 있습니다. 피크가 없으면 결과는 미해결로 남기며 경계값으로 대체하지 않습니다.

## 3. 두 곡선 비교

| 설정 | 계산 내용 | 확인할 점 |
| --- | --- | --- |
| `fitpack` | 3차, `s = 0.5 × n × var(y, ddof=0)` | 논문 자료에서는 global cubic이었지만 새 자료에서는 knot가 추가될 수 있습니다. 실제 knot 수를 확인해야 합니다. |
| `natural` | 평활 행렬 trace가 4가 되는 자연 평활 스플라인 | EDF 4가 4계수 다항식과 같은 곡선을 뜻하지는 않습니다. |

GCV는 이 최소 예제에서 제외했습니다. EDF 4를 GCV 결과로 취급하지 않습니다. 적합·정규화·각도·구간 추출의 기본 설정은 두 방법에서 같은 규칙으로 비교합니다.

### 세 시나리오 비교

저장소의 **Actions** 탭에서 **Run scenarios**를 실행하거나, 로컬에서 다음을 실행합니다.

```bash
sugar-trajectory demo --scenario sugar_like --out outputs/sugar_like --seed 42
sugar-trajectory demo --scenario transition --out outputs/transition --seed 42
sugar-trajectory demo --scenario constant_direction --noise 0 --out outputs/constant_direction --seed 42
python examples/compare_scenarios.py outputs --out outputs/compare_3scenarios.png
```

![세 시나리오 비교](docs/assets/compare_3scenarios.png)

두 방법의 중심 차이는 `sugar_like`에서 약 30일, `transition`에서 약 10일입니다. 방향 변화가 없는 `constant_direction`에서는 각도가 약 0°라서 중심이 의미 없습니다. 중심은 피크 높이와 함께 읽어야 합니다. 합성 데이터(임의 단위)이며 설명용입니다. 방법의 검증이 아닙니다.

## 4. Python에서 사용하기

```python
from sugar_trajectory import analyze, analyze_groups, make_toy_data

sugars = ["Fructose", "Glucose", "Sorbitol", "Sucrose"]
data = make_toy_data(seed=42)
means = (
    data.loc[data["Season"] == "Toy01"]
    .groupby("DAFB", as_index=False)[sugars]
    .mean()
)
result = analyze(
    means["DAFB"].to_numpy(),
    means[sugars].to_numpy(),
    method="fitpack",
    component_names=sugars,
)
print(result.summary_frame())

results = analyze_groups(data, methods=("fitpack", "natural"))
print(results[("Toy01", "natural")].results["angle_W2"])
```

반환 객체의 `.fit`에는 적합곡선, `.profiles`에는 평가한 프로파일, `.results`에는 구간 결과가 있습니다. `.results` 키는 `angle_W1`, `angle_W2`, `kappa_W1`, `kappa_W2`입니다. Curvature를 끄면 `kappa` 결과를 생성하지 않습니다.

## 5. 내 CSV로 실행하기

```bash
sugar-trajectory analyze my_sugars.csv --out outputs/custom --methods fitpack natural
```

기본 열은 `Season`, `Replicate`, `DAFB`, `Fructose`, `Glucose`, `Sorbitol`, `Sucrose`입니다. `Season`–`Replicate`–`DAFB` 조합은 중복되면 안 됩니다. 한 시즌의 모든 반복은 같은 관측일을 가져야 하며, 불완전한 반복 패널은 오류로 처리합니다. 그룹 인터페이스는 같은 시즌·관측일의 반복을 평균한 뒤 곡선을 적합합니다. 이미 평균한 한 궤적은 `analyze` 함수에 배열로 넣으면 됩니다. 배열 입력은 최소 다섯 관측일과 두 성분이 필요합니다.

평균값 CSV에는 `--replicate-col none`을 사용합니다. 원자료의 열 이름이 다르면 다음처럼 지정할 수 있습니다.

```bash
sugar-trajectory analyze my_sugars.csv --group-col Year --replicate-col Tree_ID --out outputs/custom
```

`--time-col`과 `--components`로 시간·성분 열도 바꿀 수 있습니다. 기본 요약 그림은 네 성분용이며, 다른 차원의 분석도 CSV로 출력됩니다. 그림 없이 표만 만들려면 `--no-plot`을 붙입니다.

고정한 평가 범위와 앞뒤 미분 평가 시점이 관측 범위 안에 있어야 합니다. 제공한 30–180 DAFB 관측일은 이 조건을 만족합니다. 다른 시간 척도나 조사 범위에 그대로 적용하면 같은 생물학적 의미가 성립하는 것은 아닙니다.

## 6. 그림 위치를 바꾸기

![합성 데이터 예제](docs/assets/demo_overview.png)

생성식과 사용한 파라미터는 [examples/README.md](examples/README.md)에 정리되어 있습니다.

`examples/quickstart.py`와 `examples/edit_figures.ipynb`는 그림을 파일로 저장하기 전에 Matplotlib의 축·선·범례·텍스트 객체를 수정하는 예입니다. 저장된 PNG를 불러오는 방식이 아닙니다. 패키지에는 별도 상용 글꼴 파일을 넣지 않았습니다.

## 7. 결과를 설명할 때

- **Peak:** 방향각 프로파일의 선택된 내부 최대점입니다. 개별 당 농도의 최대점이나 변곡점과 다릅니다.
- **Onset/end:** 반높이 연결 구간의 계산 경계입니다. 생리적 시작일·종료일을 검증한 값은 아닙니다.
- **Centroid:** 그 구간 안에서 방향각을 가중치로 계산한 평균 날짜입니다.
- **Centroid의 해석:** 기준(FITPACK) 중심점은 곡선 표현에 따라 달라지는 요약값입니다. 곡선 모양이나 시기가 매끄러운 로지스틱과 다르면 해석적 방향 특징과 어긋날 수 있으므로, 곡선 표현과 함께 보고하세요.
- **Boundary flag:** 탐색 범위에 닿아 구간 경계가 제한되었는지 표시합니다.
- **Unresolved:** 내부 피크를 찾지 못한 경우입니다. 검출 실패를 누락하지 말고 분모에 포함해야 합니다.

기본 검출 규칙에 생물학적 최소 진폭 조건을 새로 넣지 않았습니다. 따라서 방향 변화가 거의 없는 예제에서도 작은 수치적 피크가 반환될 수 있습니다. 반환 여부만으로 발달 사건의 존재를 판단하지 않습니다.

## 8. 검증과 공개 준비

```bash
python -m unittest discover -s tests -v
```

검사는 두 적합·두 검출 지표의 합성 기준값 일치, EDF trace, 내부 knot가 없는 3차 적합, 미해결 프로파일, 연결 구간·경계 표시, 단위 변경, 입력 오류를 확인합니다. CLI에는 반복 실행과 CSV 열 대응 검사도 있습니다.

로컬 검증 환경은 Linux, Python 3.12 및 `requirements-repro.txt`의 라이브러리 버전입니다. GitHub Actions는 Linux와 Windows에서 같은 검사를 실행하도록 구성했습니다. 이 검사는 구현이 작동하는지를 확인하는 것이며, 생리적 전환 시점의 정확성을 입증하는 것은 아닙니다.

라이선스는 MIT이며(`LICENSE`), 인용 정보는 `CITATION.cff`에 있습니다. DOI는 지정하지 않았습니다.
