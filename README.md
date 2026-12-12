# 카드 셔플 비교: 어떻게 섞어야 빠르고 공평할까

고급알고리즘 개인프로젝트 · 2025193122 이도근

카드 n장을 섞는 네 가지 방식을 **같은 언어(Python 3), 같은 난수 생성기, 같은 컴퓨터**에서 돌려
속도, 공평성, 메모리를 비교한다. 보고서는 [`report/report.pdf`](report/report.pdf)
(원본 [`report/REPORT.md`](report/REPORT.md)).

| 방식 | 한 줄 설명 | 이론 복잡도 |
| --- | --- | --- |
| 단순 교환 | 앞에서부터 한 장씩, 덱 **전체**에서 아무 자리나 골라 맞바꾸기 | O(n) |
| 피셔-예이츠 | 뒤에서부터 한 장씩, **아직 안 섞은 앞부분**에서만 골라 맞바꾸기 | O(n) |
| 랜덤 정렬 | 카드마다 무작위 실수를 붙이고 그 값으로 정렬 | O(n log n) |
| 리플 ×7 | 덱을 반으로 갈라 한 장씩 떨어뜨리며 합치기(GSR 모델)를 7번 | O(7n) |

## 폴더 구조

```
card-shuffle-comparison/
├── README.md
├── requirements.txt
├── src/
│   ├── shuffles.py      # 셔플 4가지 구현 (직접 작성)
│   ├── experiments.py   # 실험 ①~⑤ 실행 → results/*.csv
│   └── plots.py         # results/*.csv → figures/*.png
├── results/             # 실험 결과 (CSV) — 보고서의 모든 숫자가 여기서 나옴
├── figures/             # 그래프 (PNG)
├── report/              # 보고서 (REPORT.md, report.pdf)
└── run_log.txt          # 보고서에 쓴 실행의 콘솔 출력 그대로
```

## 실행 방법

Python 3.12 이상이 필요하다. (`random.binomialvariate`를 쓰기 때문)

```bash
# 1. 저장소 받기
git clone <이 저장소 주소>
cd card-shuffle-comparison

# 2. 라이브러리 설치 (numpy, scipy, matplotlib)
pip install -r requirements.txt

# 3. 실험 전부 실행 (약 2분, results/ 에 CSV 저장)
python src/experiments.py all

# 4. 그래프 그리기 (figures/ 에 PNG 저장)
python src/plots.py
```

먼저 동작만 확인하려면 반복 횟수를 1/20로 줄인 빠른 모드를 쓴다. (약 20초)

```bash
python src/experiments.py all --quick
```

실험 하나만 돌릴 수도 있다: `speed`, `why`, `memory`, `order`, `position`, `riffle`

```bash
python src/experiments.py order
```

## 실험 목록

| 실험 | 입력 데이터 | 크기 | 반복 | 결과 파일 |
| --- | --- | --- | --- | --- |
| ① 속도 | 정수 배열 0 … n-1 | n = 10 ~ 10⁶ (10배씩 6단계) | 크기마다 10회, 중앙값 | `speed.csv` |
| ② 순서 공평성 | 카드 3장, 4장 | 순서 6가지, 24가지 | 60만 번, 240만 번 | `order_counts.csv`, `order_chi2.csv` |
| ③ 위치 공평성 | 카드 52장 | 52장 × 52자리 | 10만 번 | `position_*.csv`, `position_summary.csv` |
| ④ 리플 횟수 | 카드 52장 | 리플 1 ~ 10번 | 10만 번 | `riffle_k.csv`, `riffle_rising_hist.csv` |
| ⑤ 메모리 | 정수 배열 | n = 10⁵ | 3회, 중앙값 | `memory.csv` |
| ⑥ 확인 실험 | 정수 배열 | n = 10³, 10⁵, 10⁶ | 10회, 중앙값 | `speed_why.csv` |

입력 데이터는 모두 코드가 만든다(`list(range(n))`). 따로 받을 파일은 없다.

## 다시 돌렸을 때 같은 숫자가 나오는가

- **공평성 실험(②③④)**: 시드(`SEED = 20261213`)가 고정되어 있어 같은 Python 버전이면 같은 숫자가 나온다.
- **속도 실험(①)**: 실행 시간은 컴퓨터마다 다르다. 다만 방식 사이의 순위와 비율은 비슷하게 나와야 한다.
  보고서의 숫자를 잰 환경은 `results/environment.csv`에 있다.

## 사용한 것

- 셔플 4가지는 다른 저장소의 코드를 옮겨 오지 않고 이 프로젝트에서 새로 작성했다.
  외부 셔플 함수(`random.shuffle` 등)는 쓰지 않았다.
- 코드와 보고서 작성에 AI(Claude)를 사용했다. 무엇을 묻고 무엇을 받았는지는 보고서 8장에 적었다.
- 라이브러리: `numpy`(위치 표 집계), `scipy.stats.chisquare`(카이제곱 검정), `matplotlib`(그래프)
