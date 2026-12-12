"""카드 셔플 4가지 구현.

네 함수 모두 같은 규칙을 따른다.
- 인자: 섞을 리스트 a, 난수 생성기 rng (random.Random 인스턴스)
- a를 제자리에서 섞고 아무것도 반환하지 않는다.
- 난수는 모두 같은 rng에서 뽑는다. (같은 언어, 같은 난수원, 같은 조건)

외부 셔플 함수나 다른 저장소의 코드는 쓰지 않았다. (AI 사용 내역: 보고서 8장)
"""


def naive_swap(a, rng):
    """방식 1. 단순 교환 셔플.

    앞에서부터 한 장씩, 덱 전체(0 ~ n-1)에서 아무 자리나 골라 맞바꾼다.
    경우의 수가 n^n 가지라 n! 가지 순서로 고르게 나누어떨어지지 않는다(n >= 3).
    """
    n = len(a)
    for i in range(n):
        j = rng.randrange(n)
        a[i], a[j] = a[j], a[i]


def fisher_yates(a, rng):
    """방식 2. 피셔-예이츠 셔플 (더스텐펠드 판).

    뒤에서부터 한 장씩, 아직 섞지 않은 앞부분(0 ~ i)에서만 골라 맞바꾼다.
    경우의 수가 n * (n-1) * ... * 2 = n! 가지라 순서 하나에 정확히 하나씩 대응한다.
    """
    for i in range(len(a) - 1, 0, -1):
        j = rng.randrange(i + 1)
        a[i], a[j] = a[j], a[i]


def fisher_yates_float(a, rng):
    """(확인 실험용) 피셔-예이츠에서 randrange 대신 int(random() * (i+1))을 쓴 판.

    randrange는 파이썬 코드(Lib/random.py)로 짜여 있어 한 번 부를 때 함수 호출이 여러 번 생긴다.
    random()은 C 함수 하나라 훨씬 싸다. '랜덤 정렬이 왜 더 빨랐나'를 확인하려고 만든 판이다.
    (실수를 정수로 바꾸는 과정에서 아주 작은 치우침이 생길 수 있어 본 비교에는 넣지 않았다.)
    """
    rand = rng.random
    for i in range(len(a) - 1, 0, -1):
        j = int(rand() * (i + 1))
        a[i], a[j] = a[j], a[i]


def random_sort(a, rng):
    """방식 3. 랜덤 정렬 셔플.

    카드마다 [0, 1) 무작위 실수를 한 번씩 붙이고 그 값으로 정렬한다.
    key 함수는 원소마다 정확히 한 번 호출된다(파이썬 list.sort 규약).
    정렬 자체는 파이썬 내장 정렬(Timsort, C로 구현)을 쓴다.
    """
    rand = rng.random
    a.sort(key=lambda _: rand())


def riffle_once(a, rng):
    """리플 셔플 1회 (Gilbert-Shannon-Reeds 모델).

    1) 덱을 이항분포 B(n, 1/2)를 따르는 위치에서 둘로 가른다.
    2) 왼쪽 더미에 L장, 오른쪽 더미에 R장 남았을 때
       확률 L / (L + R)로 왼쪽에서, 아니면 오른쪽에서 한 장씩 떨어뜨린다.
    """
    n = len(a)
    cut = rng.binomialvariate(n, 0.5)
    left = a[:cut]
    right = a[cut:]
    i = j = k = 0
    nl, nr = cut, n - cut
    rand = rng.random
    while nl and nr:
        if rand() * (nl + nr) < nl:
            a[k] = left[i]
            i += 1
            nl -= 1
        else:
            a[k] = right[j]
            j += 1
            nr -= 1
        k += 1
    if nl:
        a[k:] = left[i:]
    else:
        a[k:] = right[j:]


def riffle(a, rng, times=7):
    """방식 4. 리플 셔플을 times번 반복한다. 기본값 7번."""
    for _ in range(times):
        riffle_once(a, rng)


METHODS = {
    "naive": naive_swap,
    "fisher_yates": fisher_yates,
    "random_sort": random_sort,
    "riffle7": riffle,
}

LABELS = {
    "naive": "단순 교환",
    "fisher_yates": "피셔-예이츠",
    "random_sort": "랜덤 정렬",
    "riffle7": "리플 ×7",
}
