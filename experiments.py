"""실험 ①~⑤를 실행하고 결과를 results/ 폴더에 CSV로 저장한다.

사용법:
    python src/experiments.py all          # 전부 (약 2분)
    python src/experiments.py speed        # 하나만
    python src/experiments.py all --quick  # 반복 횟수를 1/20로 줄인 빠른 확인용

실험 목록
    speed    ① 속도: n = 10 ~ 10^6, 크기마다 10회, 중앙값
    memory   ⑤ 추가 메모리: n = 10^5, tracemalloc 최대 사용량
    order    ② 순서 공평성: 카드 3장 60만 번, 4장 240만 번
    position ③ 위치 공평성: 카드 52장 10만 번, 카드 x 자리 표
    riffle   ④ 리플 횟수: 카드 52장, 1 ~ 10번 섞기, 횟수마다 10만 번
    why      ⑥ 확인 실험: 난수 함수만 바꾼 피셔-예이츠의 속도

모든 실험은 시드를 고정해 같은 숫자를 다시 얻을 수 있다.
"""

import argparse
import csv
import inspect
import itertools
import os
import platform
import random
import statistics
import sys
import time
import tracemalloc
from collections import Counter
from fractions import Fraction
from math import comb, factorial

import numpy as np
from scipy.stats import chisquare

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shuffles import LABELS, METHODS, fisher_yates, riffle_once  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "results")
SEED = 20261213


def log(msg):
    print(msg, flush=True)


def write_csv(name, header, rows):
    os.makedirs(RESULTS, exist_ok=True)
    path = os.path.join(RESULTS, name)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    log(f"  -> results/{name}")


# ---------------------------------------------------------------- 환경
def save_environment():
    rows = [
        ("python", platform.python_version()),
        ("implementation", platform.python_implementation()),
        ("os", platform.platform()),
        ("machine", platform.machine()),
        ("processor", _cpu_name()),
        ("numpy", np.__version__),
        ("seed", SEED),
    ]
    write_csv("environment.csv", ["key", "value"], rows)
    for k, v in rows:
        log(f"  {k:15s}: {v}")


def _cpu_name():
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


# ---------------------------------------------------------------- ① 속도
def exp_speed(quick=False):
    log("[①] 속도: n = 10 ~ 10^6, 크기마다 10회 반복, 중앙값")
    sizes = [10, 100, 1_000, 10_000, 100_000, 1_000_000]
    reps = 3 if quick else 10
    rng = random.Random(SEED)
    times = {(m, n): [] for m in METHODS for n in sizes}
    for n in sizes:
        for r in range(reps):
            order = list(METHODS)
            rng.shuffle(order)  # 측정 순서를 매번 섞어 순서 효과를 줄인다
            for m in order:
                a = list(range(n))
                f = METHODS[m]
                t0 = time.perf_counter()
                f(a, rng)
                t1 = time.perf_counter()
                times[(m, n)].append((t1 - t0) * 1000)
        line = "  n={:>9,d}  ".format(n) + "  ".join(
            f"{LABELS[m]} {statistics.median(times[(m, n)]):9.3f}ms" for m in METHODS
        )
        log(line)
    rows = []
    for m in METHODS:
        for n in sizes:
            t = times[(m, n)]
            rows.append([m, n, len(t), f"{statistics.median(t):.6f}",
                         f"{min(t):.6f}", f"{max(t):.6f}"])
    write_csv("speed.csv", ["method", "n", "reps", "median_ms", "min_ms", "max_ms"], rows)


# ---------------------------------------------------------------- ⑤ 메모리 / 코드 길이
def exp_memory(quick=False):
    log("[⑤] 추가 메모리: n = 100,000, tracemalloc 최대치(입력 리스트 제외)")
    n = 100_000
    rng = random.Random(SEED)
    rows = []
    for m, f in METHODS.items():
        peaks = []
        for _ in range(3):
            a = list(range(n))
            tracemalloc.start()
            tracemalloc.reset_peak()
            f(a, rng)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            peaks.append(peak)
        src = inspect.getsource(f)
        if m == "riffle7":  # 리플은 riffle_once까지 합쳐 센다
            src += inspect.getsource(riffle_once)
        loc = _count_code_lines(src)
        peak_kb = statistics.median(peaks) / 1024
        rows.append([m, n, f"{peak_kb:.1f}", loc])
        log(f"  {LABELS[m]:8s} 최대 추가 메모리 {peak_kb:10.1f} KB   코드 {loc}줄")
    write_csv("memory.csv", ["method", "n", "peak_extra_kb", "code_lines"], rows)


def _count_code_lines(src):
    """주석, 빈 줄, docstring을 뺀 실제 코드 줄 수."""
    lines = src.splitlines()
    count, in_doc = 0, False
    for line in lines:
        s = line.strip()
        if s.startswith('"""'):
            if not (s.count('"""') >= 2 and len(s) > 3):
                in_doc = not in_doc
            continue
        if in_doc or not s or s.startswith("#"):
            continue
        count += 1
    return count


# ---------------------------------------------------------------- ② 순서 공평성
def exact_naive_probs(n):
    """단순 교환 셔플의 정확한 순서별 확률: n^n 가지 경우를 전부 센다."""
    c = Counter()
    for js in itertools.product(range(n), repeat=n):
        a = list(range(n))
        for i, j in enumerate(js):
            a[i], a[j] = a[j], a[i]
        c[tuple(a)] += 1
    total = n ** n
    return {p: Fraction(v, total) for p, v in c.items()}


def rising_sequences(perm):
    """상승 수열 개수 = 1 + (카드 v+1이 카드 v보다 앞에 놓인 v의 개수)."""
    n = len(perm)
    pos = [0] * n
    for p, card in enumerate(perm):
        pos[card] = p
    return 1 + sum(1 for v in range(n - 1) if pos[v + 1] < pos[v])


def gsr_prob(perm_r, n, k):
    """GSR 리플을 k번 했을 때, 상승 수열이 r개인 특정 순서 하나가 나올 확률.

    Bayer & Diaconis (1992): P = C(2^k + n - r, n) / 2^(k n)
    """
    return Fraction(comb(2 ** k + n - perm_r, n), 2 ** (k * n))


def exp_order(quick=False):
    log("[②] 순서 공평성: 3장 60만 번, 4장 240만 번")
    rng = random.Random(SEED + 2)
    count_rows, chi_rows = [], []
    for n, trials in ((3, 600_000), (4, 2_400_000)):
        if quick:
            trials //= 20
        perms = list(itertools.permutations(range(n)))
        naive_theory = exact_naive_probs(n)
        for m, f in METHODS.items():
            c = Counter()
            t0 = time.perf_counter()
            for _ in range(trials):
                a = list(range(n))
                f(a, rng)
                c[tuple(a)] += 1
            dt = time.perf_counter() - t0
            obs = [c[p] for p in perms]
            stat, pval = chisquare(obs)  # 기대값: 모든 순서가 같은 확률
            for p, o in zip(perms, obs):
                if m == "naive":
                    theory = naive_theory.get(p, Fraction(0))
                elif m == "riffle7":
                    theory = gsr_prob(rising_sequences(p), n, 7)
                else:
                    theory = Fraction(1, factorial(n))
                count_rows.append([n, m, "".join(str(x + 1) for x in p), o,
                                   f"{o / trials:.6f}", f"{float(theory):.6f}"])
            lo, hi = min(obs) / trials * factorial(n), max(obs) / trials * factorial(n)
            chi_rows.append([n, m, trials, f"{stat:.2f}", f"{pval:.3g}",
                             f"{lo:.4f}", f"{hi:.4f}"])
            log(f"  n={n} {LABELS[m]:8s} 카이제곱 {stat:12.2f}  p={pval:9.3g}  "
                f"(가장 드문/흔한 순서 = 공평 기준의 {lo:.3f} ~ {hi:.3f}배, {dt:.1f}s)")
    write_csv("order_counts.csv",
              ["n", "method", "perm", "count", "observed_prob", "theory_prob"], count_rows)
    write_csv("order_chi2.csv",
              ["n", "method", "trials", "chi2", "p_value", "min_ratio", "max_ratio"], chi_rows)


# ---------------------------------------------------------------- ③ 위치 공평성
def position_stats(counts, trials):
    """카드 x 자리 표에서 공평(1/n)과의 차이를 숫자 두 개로 요약한다."""
    n = counts.shape[0]
    ratio = counts / trials * n  # 1.0 = 공평
    dev = np.abs(ratio - 1.0)
    return float(dev.mean()), float(dev.max())


def exp_position(quick=False):
    log("[③] 위치 공평성: 52장, 10만 번, 카드 x 자리 표")
    n, trials = 52, (5_000 if quick else 100_000)
    rng = random.Random(SEED + 3)
    idx = np.arange(n)
    rows = []
    for m, f in METHODS.items():
        counts = np.zeros((n, n), dtype=np.int64)  # counts[card, position]
        for _ in range(trials):
            a = list(range(n))
            f(a, rng)
            counts[np.asarray(a), idx] += 1
        np.savetxt(os.path.join(RESULTS, f"position_{m}.csv"), counts, fmt="%d", delimiter=",")
        mean_dev, max_dev = position_stats(counts, trials)
        stay = counts[idx, idx].sum() / trials  # 제자리에 남은 카드 수 평균
        rows.append([m, trials, f"{mean_dev:.4f}", f"{max_dev:.4f}", f"{stay:.4f}"])
        log(f"  {LABELS[m]:8s} 평균 편차 {mean_dev*100:5.2f}%  최대 편차 {max_dev*100:6.2f}%  "
            f"제자리 카드 평균 {stay:.3f}장")
    write_csv("position_summary.csv",
              ["method", "trials", "mean_abs_dev", "max_abs_dev", "fixed_points_mean"], rows)


# ---------------------------------------------------------------- ④ 리플 횟수
def eulerian_row(n):
    """A(n, m), m = 0..n-1: 상승 수열이 m+1개인 순서의 개수."""
    row = [1]
    for size in range(2, n + 1):
        new = [0] * size
        for m in range(size):
            a = (size - m) * row[m - 1] if m - 1 >= 0 else 0
            b = (m + 1) * row[m] if m < len(row) else 0
            new[m] = a + b
        row = new
    return row


def gsr_tv_theory(n, k, euler):
    """리플 k번 뒤 분포와 완전 무작위 사이의 총변동거리(정확한 값)."""
    nf = factorial(n)
    total = Fraction(0)
    for r in range(1, n + 1):
        cnt = euler[r - 1]
        p = Fraction(comb(2 ** k + n - r, n), 2 ** (k * n)) if 2 ** k + n - r >= n else Fraction(0)
        total += cnt * abs(p - Fraction(1, nf))
    return float(total / 2)


def rs_numpy(a, inv, idx):
    inv[a] = idx
    return 1 + int(np.count_nonzero(inv[1:] < inv[:-1]))


def exp_riffle(quick=False):
    log("[④] 리플 횟수: 52장, 1 ~ 10번, 횟수마다 10만 번")
    n, kmax, trials = 52, 10, (5_000 if quick else 100_000)
    rng = random.Random(SEED + 4)
    idx = np.arange(n)
    inv = np.empty(n, dtype=np.int64)
    euler = eulerian_row(n)
    nf = factorial(n)
    uniform_rs = np.array([float(Fraction(euler[r - 1], nf)) for r in range(1, n + 1)])

    pos_counts = np.zeros((kmax + 1, n, n), dtype=np.int64)
    rs_hist = np.zeros((kmax + 1, n + 1), dtype=np.int64)
    t0 = time.perf_counter()
    for _ in range(trials):
        a = list(range(n))
        for k in range(1, kmax + 1):
            riffle_once(a, rng)
            arr = np.asarray(a)
            pos_counts[k, arr, idx] += 1
            rs_hist[k, rs_numpy(arr, inv, idx)] += 1
    log(f"  리플 {trials:,}회 x {kmax}번 완료 ({time.perf_counter() - t0:.1f}s)")

    # 기준선: 같은 표본 수의 피셔-예이츠 (표본 수 때문에 생기는 '잡음 바닥')
    fy_pos = np.zeros((n, n), dtype=np.int64)
    fy_rs = np.zeros(n + 1, dtype=np.int64)
    for _ in range(trials):
        a = list(range(n))
        fisher_yates(a, rng)
        arr = np.asarray(a)
        fy_pos[arr, idx] += 1
        fy_rs[rs_numpy(arr, inv, idx)] += 1

    def tv_rs(hist):
        p = hist[1:] / hist[1:].sum()
        return 0.5 * float(np.abs(p - uniform_rs).sum())

    def mean_rs(hist):
        return float((np.arange(n + 1) * hist).sum() / hist.sum())

    fy_mean_dev, fy_max_dev = position_stats(fy_pos, trials)
    fy_tv = tv_rs(fy_rs)
    rows = []
    for k in range(1, kmax + 1):
        mean_dev, max_dev = position_stats(pos_counts[k], trials)
        tv_m = tv_rs(rs_hist[k])
        tv_t = gsr_tv_theory(n, k, euler)
        rows.append([k, trials, f"{mean_dev:.4f}", f"{max_dev:.4f}",
                     f"{mean_rs(rs_hist[k]):.3f}", f"{tv_m:.4f}", f"{tv_t:.4f}"])
        log(f"  k={k:2d}  위치 평균 편차 {mean_dev*100:6.2f}%  상승 수열 평균 {mean_rs(rs_hist[k]):6.2f}"
            f"  총변동거리 측정 {tv_m:.3f} / 이론 {tv_t:.3f}")
    rows.append(["FY", trials, f"{fy_mean_dev:.4f}", f"{fy_max_dev:.4f}",
                 f"{mean_rs(fy_rs):.3f}", f"{fy_tv:.4f}", "0"])
    log(f"  피셔-예이츠 기준선: 위치 평균 편차 {fy_mean_dev*100:.2f}%  "
        f"상승 수열 평균 {mean_rs(fy_rs):.2f}  총변동거리 측정 {fy_tv:.3f}")
    write_csv("riffle_k.csv",
              ["k", "trials", "pos_mean_abs_dev", "pos_max_abs_dev",
               "rising_seq_mean", "tv_measured", "tv_theory"], rows)
    np.savetxt(os.path.join(RESULTS, "riffle_rising_hist.csv"), rs_hist[1:, 1:],
               fmt="%d", delimiter=",", header="rows: k=1..10, cols: rising sequences r=1..52")


def exp_why(quick=False):
    """확인 실험: 랜덤 정렬이 피셔-예이츠보다 빨랐던 이유가 난수 함수 비용인지 본다."""
    log("[⑥] 확인: 난수 함수만 바꾼 피셔-예이츠 (randrange -> int(random()*(i+1)))")
    from shuffles import fisher_yates_float, random_sort
    variants = {"fisher_yates": fisher_yates, "fisher_yates_float": fisher_yates_float,
                "random_sort": random_sort}
    rng = random.Random(SEED + 6)
    reps = 3 if quick else 10
    rows = []
    for n in (1_000, 100_000, 1_000_000):
        times = {v: [] for v in variants}
        for _ in range(reps):
            for v, f in variants.items():
                a = list(range(n))
                t0 = time.perf_counter()
                f(a, rng)
                times[v].append((time.perf_counter() - t0) * 1000)
        for v in variants:
            rows.append([v, n, len(times[v]), f"{statistics.median(times[v]):.6f}"])
        log("  n={:>9,d}  ".format(n) + "  ".join(
            f"{v} {statistics.median(times[v]):9.3f}ms" for v in variants))
    write_csv("speed_why.csv", ["variant", "n", "reps", "median_ms"], rows)


EXPERIMENTS = {
    "speed": exp_speed,
    "why": exp_why,
    "memory": exp_memory,
    "order": exp_order,
    "position": exp_position,
    "riffle": exp_riffle,
}


def main():
    ap = argparse.ArgumentParser(description="카드 셔플 비교 실험")
    ap.add_argument("which", choices=["all", *EXPERIMENTS])
    ap.add_argument("--quick", action="store_true", help="반복 횟수를 줄인 빠른 확인")
    args = ap.parse_args()
    os.makedirs(RESULTS, exist_ok=True)
    log("== 실행 환경 ==")
    save_environment()
    todo = EXPERIMENTS if args.which == "all" else {args.which: EXPERIMENTS[args.which]}
    t0 = time.perf_counter()
    for f in todo.values():
        f(quick=args.quick)
    log(f"== 끝 ({time.perf_counter() - t0:.0f}s) ==")


if __name__ == "__main__":
    main()
