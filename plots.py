"""results/의 CSV를 읽어 figures/에 그래프를 그린다.

사용법:
    python src/plots.py
"""

import csv
import os
import sys
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shuffles import LABELS, METHODS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "results")
FIGURES = os.path.join(ROOT, "figures")

# 한글 글꼴: 리눅스(Noto), 윈도우(맑은 고딕), 맥(애플고딕) 순으로 찾는다.
warnings.filterwarnings("ignore", message="findfont")
_installed = {f.name for f in matplotlib.font_manager.fontManager.ttflist}
_korean = [f for f in ("Noto Sans CJK KR", "Noto Sans CJK JP", "Malgun Gothic",
                       "AppleGothic", "NanumGothic") if f in _installed]
plt.rcParams["font.family"] = _korean[:1] + ["DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

INK = "#191919"
INK2 = "#666666"
GRID = "#e6e6e6"
COLORS = {  # 방식마다 고정된 색 (순서 고정, 순위와 무관)
    "naive": "#257de0",
    "fisher_yates": "#f47230",
    "random_sort": "#00b894",
    "riffle7": "#f2a600",
}
MARKERS = {"naive": "o", "fisher_yates": "s", "random_sort": "^", "riffle7": "D"}
DIVERGING = LinearSegmentedColormap.from_list(
    "bluegrayred", ["#1757ac", "#6aabf1", "#efefef", "#f18a59", "#b8312f"])


def read_csv(name):
    with open(os.path.join(RESULTS, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def style(ax, title=None, xlabel=None, ylabel=None):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=INK2, labelsize=10)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    if title:
        ax.set_title(title, color=INK, fontsize=12.5, loc="left", pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, color=INK2, fontsize=10.5)
    if ylabel:
        ax.set_ylabel(ylabel, color=INK2, fontsize=10.5)


def save(fig, name):
    os.makedirs(FIGURES, exist_ok=True)
    path = os.path.join(FIGURES, name)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  -> figures/{name}")


# ---------------------------------------------------------------- ① 속도
def plot_speed():
    rows = read_csv("speed.csv")
    data = {m: [(int(r["n"]), float(r["median_ms"])) for r in rows if r["method"] == m]
            for m in METHODS}

    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    for m, pts in data.items():
        n, t = zip(*pts)
        ax.plot(n, t, color=COLORS[m], lw=2, marker=MARKERS[m], ms=6, label=LABELS[m])
    ax.set_xscale("log")
    ax.set_yscale("log")
    style(ax, "실행 시간 (중앙값, 10회)", "카드 수 n", "시간 (ms, 로그)")
    ax.legend(frameon=False, fontsize=10, labelcolor=INK)
    save(fig, "fig1_speed.png")

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    for m, pts in data.items():
        n, t = zip(*pts)
        per = [ti * 1000 / ni for ni, ti in zip(n, t)]  # µs / 카드
        ax.plot(n, per, color=COLORS[m], lw=2, marker=MARKERS[m], ms=6, label=LABELS[m])
    ax.set_xscale("log")
    ax.set_ylim(bottom=0)
    style(ax, "카드 한 장당 시간: 평평하면 O(n), 오르면 n보다 빨리 늘어남",
          "카드 수 n", "시간 / n (µs)")
    ax.legend(frameon=False, fontsize=10, labelcolor=INK, ncol=2)
    save(fig, "fig2_speed_per_card.png")


# ---------------------------------------------------------------- ② 순서 공평성
def plot_order(n):
    import math
    rows = [r for r in read_csv("order_counts.csv") if int(r["n"]) == n]
    if n == 3:
        fig, axes = plt.subplots(1, 4, figsize=(11, 3.3), sharey=True)
    else:
        fig, axes = plt.subplots(2, 2, figsize=(11, 6.4), sharey=True)
        axes = axes.ravel()
    for ax, m in zip(axes, METHODS):
        rs = [r for r in rows if r["method"] == m]
        perms = [r["perm"] for r in rs]
        obs = [float(r["observed_prob"]) * math.factorial(n) for r in rs]
        theo = [float(r["theory_prob"]) * math.factorial(n) for r in rs]
        x = np.arange(len(perms))
        ax.axhline(1.0, color=INK2, lw=1, ls="--")
        ax.scatter(x, theo, marker="_", s=220 if n == 3 else 90, color=INK, linewidths=1.8,
                   zorder=2, label="이론값")
        ax.scatter(x, obs, marker="o", s=46 if n == 3 else 30, color=COLORS[m],
                   edgecolor="white", linewidth=1, zorder=3, label="측정값")
        ax.set_xticks(x)
        ax.set_xticklabels(perms, rotation=0 if n == 3 else 90,
                           fontsize=9.5 if n == 3 else 8, family="monospace")
        ax.set_xlim(-0.7, len(perms) - 0.3)
        style(ax, LABELS[m])
        ax.grid(axis="x", visible=False)
        ax.set_ylim((0.84, 1.16) if n == 3 else (0.68, 1.48))
    for ax in (axes[0], axes[2]) if n == 4 else (axes[0],):
        ax.set_ylabel("나온 비율 / 공평한 비율", color=INK2, fontsize=10)
    axes[1 if n == 4 else 3].legend(frameon=False, fontsize=9, loc="upper right")
    fig.suptitle(f"카드 {n}장: 순서별로 나온 비율 (점선 1.0 = 공평, 가로 막대 = 이론값)",
                 x=0.01, ha="left", fontsize=12.5, color=INK)
    fig.tight_layout()
    save(fig, f"fig{3 if n == 3 else 4}_order{n}.png")


# ---------------------------------------------------------------- ③ 위치 히트맵
def plot_position():
    trials = int(read_csv("position_summary.csv")[0]["trials"])
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.7))
    im = None
    for ax, m in zip(axes, METHODS):
        counts = np.loadtxt(os.path.join(RESULTS, f"position_{m}.csv"), delimiter=",")
        ratio = counts / trials * counts.shape[0]
        im = ax.imshow(ratio, cmap=DIVERGING, vmin=0.7, vmax=1.3, interpolation="nearest")
        ax.set_title(LABELS[m], loc="left", color=INK, fontsize=12)
        ax.set_xlabel("섞은 뒤 자리", color=INK2, fontsize=9.5)
        ax.set_xticks([0, 25, 51])
        ax.set_xticklabels(["1", "26", "52"])
        ax.set_yticks([0, 25, 51])
        ax.set_yticklabels(["1", "26", "52"])
        ax.tick_params(colors=INK2, labelsize=9)
        for s in ax.spines.values():
            s.set_visible(False)
    axes[0].set_ylabel("처음 자리 (카드 번호)", color=INK2, fontsize=9.5)
    cb = fig.colorbar(im, ax=axes, fraction=0.012, pad=0.015)
    cb.set_label("나온 비율 / 공평 (1.0 = 공평)", color=INK2, fontsize=9.5)
    cb.ax.tick_params(labelsize=8.5, colors=INK2)
    cb.outline.set_visible(False)
    fig.suptitle(f"52장 위치 공평성 ({trials:,}번): 카드 i가 자리 j에 온 비율",
                 x=0.01, ha="left", y=1.02, fontsize=12.5, color=INK)
    save(fig, "fig5_position_heatmap.png")


# ---------------------------------------------------------------- ④ 리플 횟수
def plot_riffle():
    rows = read_csv("riffle_k.csv")
    ks = [r for r in rows if r["k"] != "FY"]
    fy = [r for r in rows if r["k"] == "FY"][0]
    k = [int(r["k"]) for r in ks]
    c = COLORS["riffle7"]
    fyc = COLORS["fisher_yates"]

    # 총변동거리: 이론 vs 측정
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.plot(k, [float(r["tv_theory"]) for r in ks], color=INK2, lw=2, label="이론값 (Bayer & Diaconis 식)")
    ax.plot(k, [float(r["tv_measured"]) for r in ks], color=c, lw=0, marker="D", ms=8,
            markeredgecolor="white", markeredgewidth=1.5, label="측정값 (10만 번)")
    ax.axhline(float(fy["tv_measured"]), color=fyc, lw=1.5, ls="--",
               label=f"피셔-예이츠 측정값 {float(fy['tv_measured']):.3f} (표본 잡음 바닥)")
    ax.set_xticks(k)
    ax.set_ylim(-0.03, 1.05)
    style(ax, "리플 횟수별 '완전 무작위'와의 거리 (총변동거리, 0 = 완전 무작위)",
          "리플 셔플 횟수 k", "총변동거리")
    ax.legend(frameon=False, fontsize=9.5, loc="upper right")
    save(fig, "fig6_riffle_tv.png")

    # 두 지표 비교: 위치 편차 vs 상승 수열 (각각 자기 축)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 3.9))
    a1.plot(k, [float(r["pos_mean_abs_dev"]) * 100 for r in ks], color=c, lw=2, marker="D", ms=6)
    a1.axhline(float(fy["pos_mean_abs_dev"]) * 100, color=fyc, lw=1.5, ls="--")
    a1.text(10, float(fy["pos_mean_abs_dev"]) * 100 * 1.25, "피셔-예이츠 (잡음 바닥)", color=INK2,
            fontsize=9.5, ha="right")
    a1.set_yscale("log")
    a1.set_xticks(k)
    style(a1, "위치 지표: 평균 위치 편차", "리플 횟수 k", "공평 대비 평균 편차 (%, 로그)")
    a2.plot(k, [float(r["rising_seq_mean"]) for r in ks], color=c, lw=2, marker="D", ms=6)
    a2.axhline(float(fy["rising_seq_mean"]), color=fyc, lw=1.5, ls="--")
    a2.text(1, float(fy["rising_seq_mean"]) + 0.8, f"피셔-예이츠 {float(fy['rising_seq_mean']):.2f}"
            " (이론 26.5)", color=INK2, fontsize=9.5)
    a2.set_xticks(k)
    a2.set_ylim(0, 30)
    style(a2, "순서 지표: 상승 수열 개수 평균", "리플 횟수 k", "상승 수열 개수")
    fig.tight_layout()
    save(fig, "fig7_riffle_two_tests.png")


def main():
    print("그래프 그리기")
    plot_speed()
    plot_order(3)
    plot_order(4)
    plot_position()
    plot_riffle()


if __name__ == "__main__":
    main()
