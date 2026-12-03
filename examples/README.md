# 합성 데이터 예제

예제를 실행하기 전에 저장소 루트에서 `python -m pip install -e .`를 실행하여 패키지를 설치하세요.

```bash
python examples/quickstart.py --output toy_output          # sugar_like (기본)
python examples/quickstart.py --scenario transition --output transition_output
python examples/quickstart.py --scenario constant_direction --noise 0 --output straight_output
```

첫 번째 명령은 기본 `sugar_like` 예제를, 두 번째 명령은 `transition` 예제를 실행합니다. 세 번째 명령은 평균 궤적의 방향이 일정한 `constant_direction` 예제를 잡음 없이 실행합니다. 출력 폴더는 `--output`으로 지정할 수 있습니다.

세 시나리오의 결과를 `outputs/sugar_like`, `outputs/transition`, `outputs/constant_direction` 폴더에 각각 저장한 뒤 `python examples/compare_scenarios.py outputs --out outputs/compare_3scenarios.png`를 실행하면 세 결과를 한 장으로 비교하는 그림이 만들어집니다. 세 폴더를 한 번에 만드는 명령은 루트 README의 "Compare the three demo scenarios" 절을 참고하세요. 합성 자료이며 검증이 아닙니다.

`edit_figures.ipynb`에서는 반환된 Matplotlib 객체를 사용하여 라벨, 범례 및 패널 위치를 개별적으로 수정합니다. 패키지를 설치한 후에는 어느 폴더에서든 노트북 셀을 실행할 수 있습니다.

모든 예제는 자체적으로 데이터를 생성합니다. 농도는 임의 단위이며, 시즌과 반복 번호도 합성 식별자입니다. 6시즌·5반복 구조는 입력 형식의 예시이며, 논문 원자료나 논문의 시뮬레이션 결과를 재현하지 않습니다.

## 그림 위치를 수정하는 방법

`plot_demo(data, results)`는 `(fig, axes, artists)`를 반환합니다. `axes`에는 A–F 패널이 있고, `artists`에는 이름이 지정된 선·글자·범례 등의 객체가 있습니다.

```python
from sugar_trajectory.plotting import plot_demo

fig, axes, artists = plot_demo(data, results, synthetic=True)
artists["E_label_fitpack"].set_position((0.03, 0.97))
artists["E_label_natural"].set_position((0.03, 0.88))
artists["legend"].set_bbox_to_anchor((0.54, 0.072))
# axes["F"].set_position([0.59, 0.105, 0.39, 0.22])
fig.savefig("edited_demo.svg")
```

라벨 위치는 축 내부의 상대 좌표입니다. 범례와 패널 위치는 그림 전체의 상대 좌표이며, 패널 설정값의 순서는 `[왼쪽, 아래쪽, 너비, 높이]`입니다. 배치 변경은 계산 결과를 바꾸지 않습니다. 직접 준비한 자료를 그릴 때에는 `synthetic=False`를 지정하여 사용자 입력 자료에 맞는 제목과 단위 설명을 사용하세요.

## 합성 데이터 생성 방식

기본 시나리오 `sugar_like`는 과당·포도당·소르비톨이 먼저 증가해 90–105 구간에서 15일 증가량이 가장 크고 이후 완만해지며, 자당은 낮게 유지되다 후기(135–150 구간의 증가량이 가장 큼)에 가속하는 질적 패턴을 로지스틱 곡선으로 만듭니다. 후기 자당 상승의 중간점은 시즌마다 약 141–150 범위에서 임의로 달라지며, 이 값은 참 centroid가 아닙니다. 곡선 모양과 상수는 모두 예시로 정한 값이며 실제 자료에서 추정하지 않았습니다.

`--scenario transition`의 방향 변화 예제에서는 네 성분의 기울기를 `1 + c_j logistic((t-center)/6)`으로 정의하며, `c=(-0.70,-0.55,-0.35,+1.65)`를 사용합니다. 각 기울기를 30부터 적분한 뒤 30–180 구간의 적분값으로 나누어 0에서 1로 진행하는 곡선을 만듭니다. 여섯 시즌의 `center`는 145–155에 균등하게 배치합니다. 이 값은 기울기 전환 모수이며 참 centroid를 뜻하지 않습니다. 예시로 정한 양의 기저값과 진폭을 적용하여 임의 단위의 농도를 생성합니다.

방향이 일정한 예제에서는 모든 성분에 같은 로지스틱 진행 곡선을 사용합니다. 따라서 성분별로 정규화한 평균 궤적의 방향은 일정합니다. 수치 계산으로 구한 각도에는 0에 가까운 반올림 오차의 특징이 나타날 수 있으며, 검출기에는 기존 피크 규칙을 그대로 적용합니다. 피크가 반환되었다는 사실만으로 생물학적 전이가 확인되는 것은 아닙니다.

잡음은 서로 독립적으로 생성한 정규분포 반복별 절편과 계수 0.65의 AR(1) 정규분포 시계열을 로그 척도에서 결합합니다. 로그정규분포의 평균을 보정하며 값을 잘라내지 않습니다. 경험적 편차나 연구 자료에서 추정한 잡음 모수는 사용하지 않습니다. `noise=0`으로 지정하면 정확한 평균 곡선만 생성합니다.
