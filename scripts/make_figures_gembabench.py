#!/usr/bin/env python3
"""English figures for the GembaBench report (Qwen4 + Gufo vs Flash-Next + Strata on Ryzen AI Max+ 395).
All numbers are the ones in GEMBABENCH.md."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.patheffects as pe
from matplotlib.patches import Rectangle

plt.rcParams["font.family"] = "DejaVu Sans"
TEAL, NAVY, BROWN, INK, SUB, TRACK, HL, GRID = "#126d83", "#0b3a4a", "#a0521d", "#12303f", "#5a6672", "#e6eaee", "#fff0c2", "#e3e6ea"


def t(s):
    p = [int(x) for x in s.split(":")]
    return p[0] * 3600 + p[1] * 60 + p[2]


ROWS = [("Gufo", "run 1", TEAL), ("Gufo", "run 2", TEAL), ("Gufo", "run 3", TEAL),
        ("Strata", "run 1", BROWN), ("Strata", "run 2", BROWN), ("Strata", "run 3", BROWN)]
S_TASKS = ["T1 audit", "T2 forensics", "T3 plan", "T3b revision", "T4 upgrade", "T5 containment", "T6 code fix"]
S_MAX = [45, 8, 8, 6, 31, 45, 23]
SCORES = [[43, 6, 8, 3, 31, 42, 23], [43, 6, 8, 3, 15, 41, 23], [42, 6, 8, 3, 31, 45, 23],
          [45, 8, 8, 3, 31, 42, 23], [45, 8, 8, 3, 31, 43, 23], [40, 6, 8, 4, 26, 43, 23]]
T_TASKS = ["T1 audit", "T2 forensics", "T3 + T3b plan", "T4 upgrade", "T5 containment", "T6 code fix"]
TIMES = [["0:17:22", "0:38:30", "0:43:37", "0:29:08", "0:17:22", "0:10:32"],
         ["0:28:39", "0:23:13", "0:35:19", "3:25:23", "0:20:42", "0:08:41"],
         ["0:12:47", "0:33:58", "0:48:26", "0:38:16", "0:15:31", "0:07:16"],
         ["0:25:23", "0:38:38", "0:47:23", "0:36:37", "0:43:13", "0:12:36"],
         ["0:31:34", "0:16:57", "0:37:42", "1:47:54", "0:43:18", "0:20:17"],
         ["0:17:42", "0:25:13", "0:53:10", "0:28:31", "0:44:59", "0:11:01"]]
T_FULL = 210 * 60


def fig_trials():
    W, H = 100.0, 62.0
    fig = plt.figure(figsize=(12.0, 7.44), dpi=150)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    ax.text(3, 58.6, "GembaBench on Ryzen AI Max+ 395: all 36 runs", fontsize=19, color=INK, weight="bold", va="center")
    ax.text(3, 55.6, "Qwen4 + Gufo (1M)  /  Flash-Next + Strata (512K)      OpenCode 2.4.5, effort high, 3 runs per task",
            fontsize=10, color=SUB, va="center")
    X0, XR, ROW = 15.5, 97.0, 2.75

    def block(top, title, note, tasks, cell):
        ax.text(3, top, title, fontsize=13.5, color=INK, weight="bold", va="center")
        ax.text(24, top, note, fontsize=9.5, color=SUB, va="center")
        n = len(tasks); cw = (XR - X0) / n; bw = cw * 0.84
        for j, name in enumerate(tasks):
            ax.text(X0 + j * cw, top - 3.0, name, fontsize=9.8, color=INK, weight="bold", va="center")
        for i, (conf, rep, col) in enumerate(ROWS):
            y = top - 5.7 - i * ROW
            ax.text(3, y + 0.2, conf, fontsize=10.5, color=col, weight="bold", va="center")
            ax.text(8.6, y + 0.2, rep, fontsize=10.5, color=col, weight="bold", va="center")
            for j in range(n):
                x = X0 + j * cw
                label, frac, hl = cell(i, j)
                if hl:
                    ax.add_patch(Rectangle((x - 0.5, y - 1.25), bw + 1.0, 2.6, color=HL, lw=0, zorder=0))
                ax.text(x, y + 0.45, label, fontsize=10.5, color=INK, va="center")
                ax.add_patch(Rectangle((x, y - 0.85), bw, 0.22, color=TRACK, lw=0, zorder=1))
                ax.add_patch(Rectangle((x, y - 0.85), bw * max(frac, 0.004), 0.22, color=col, lw=0, zorder=2))

    block(52.0, "Score per run", "bar length = share of the task's full score", S_TASKS,
          lambda i, j: (f"{SCORES[i][j]}/{S_MAX[j]}", SCORES[i][j] / S_MAX[j], (i, j) == (1, 4)))
    block(27.5, "Wall time per run", "bar length on a common 0-210 min scale; labels are h:mm:ss", T_TASKS,
          lambda i, j: (TIMES[i][j], min(t(TIMES[i][j]) / T_FULL, 1.0), (i, j) == (1, 3)))
    ax.text(3, 2.6, "Highlighted: Gufo T4 run 2 - 15/31, stopped by the watchdog after 3 h 25 min 23 s.",
            fontsize=10, color="#5a4a12", va="center")
    fig.savefig("figures/gembabench_trials_score_time.png", facecolor="white")


def fig_times():
    tasks = ["T1\naudit", "T2\nforensics", "T3\nplan + revision", "T4\nupgrade", "T5\ncontainment", "T6\ncode fix"]
    g = [1042, 2038, 2617, 2296, 1042, 521]
    s = [1523, 1513, 2843, 2197, 2598, 756]
    x = np.arange(6); w = 0.38
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=160)
    for off, vals, col, name in ((-w / 2, g, TEAL, "Qwen4 + Gufo"), (w / 2, s, BROWN, "Flash-Next + Strata")):
        ax.bar(x + off, [v / 60 for v in vals], w - 0.04, color=col, label=name)
        for xi, v in zip(x + off, vals):
            ax.text(xi, v / 60 + 0.8, f"{v // 60}:{v % 60:02d}", ha="center", va="bottom", fontsize=9.5, color=INK)
    for i in range(6):
        win_g = g[i] < s[i]
        xi = x[i] + (-w / 2 if win_g else w / 2); v = min(g[i], s[i])
        ax.text(xi, max(v / 60 - 4.6, v / 120), "Win!", ha="center", va="center", fontsize=12.5, color="#ffd21f",
                weight="bold", style="italic", rotation=22, zorder=5,
                path_effects=[pe.withStroke(linewidth=2.6, foreground="#3a2a00")])
    ax.set_xticks(x, tasks, fontsize=10); ax.tick_params(axis="x", colors=INK, length=0); ax.tick_params(axis="y", colors=SUB, length=0)
    ax.set_ylim(0, 56); ax.set_ylabel("wall time (min)", color=SUB)
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"): ax.spines[sp].set_color("#bbbbbb")
    ax.grid(axis="y", color=GRID, linewidth=0.8); ax.set_axisbelow(True)
    ax.set_title("Wall time per task (median of 3 runs)", loc="left", fontsize=13.5, color=INK, pad=28, weight="bold")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, fontsize=10.5)
    fig.text(0.01, 0.01, "Labels are min:sec. Win! = shorter median. Gufo 4 tasks, Strata 2. Sum of medians: Gufo 2:39:16, Strata 3:10:30.", fontsize=9, color=SUB)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig("figures/gembabench_times_median.png")


def fig_effort():
    confs = [("Gufo high", TEAL), ("Gufo xhigh", NAVY), ("Strata\n(requested: high)", BROWN)]
    panels = [("T2 forensics (out of 8)", 8, [[6, 6, 6], [6, 8, 6], [8, 8, 6]]),
              ("T3b plan revision (out of 6)", 6, [[3, 3, 3], [4, 4, 4], [3, 3, 4]])]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), dpi=160); w = 0.24
    for ax, (title, full, data) in zip(axes, panels):
        for ci, ((name, col), vals) in enumerate(zip(confs, data)):
            for ti, v in enumerate(vals):
                xi = ci + (ti - 1) * w
                ax.bar(xi, v, w - 0.03, color=col)
                ax.text(xi, v + full * 0.02, str(v), ha="center", va="bottom", fontsize=10, color=INK)
        ax.axhline(full, color="#999999", linewidth=1, linestyle=(0, (4, 3)))
        ax.text(-0.45, full + full * 0.02, "full score", ha="left", va="bottom", fontsize=8.5, color=SUB)
        ax.set_xticks(range(3), [c[0] for c in confs], fontsize=10); ax.tick_params(axis="x", colors=INK, length=0)
        ax.tick_params(axis="y", colors=SUB, length=0)
        ax.set_xlim(-0.5, 2.5); ax.set_ylim(0, full * 1.18); ax.set_yticks(range(0, full + 1, 2))
        ax.set_title(title, loc="left", fontsize=11.5, color=INK)
        for sp in ("top", "right"): ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"): ax.spines[sp].set_color("#bbbbbb")
        ax.grid(axis="y", color=GRID, linewidth=0.8); ax.set_axisbelow(True)
    fig.suptitle("Scores by thinking effort (each of 3 runs)", x=0.012, ha="left", fontsize=13, color=INK, weight="bold")
    fig.text(0.01, 0.01, "Bars are runs 1-3, left to right. Strata 0.2.18 maps a requested 'high' to 'xhigh' internally.", fontsize=8.5, color=SUB)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95)); fig.savefig("figures/gembabench_thinking_effort.png")


if __name__ == "__main__":
    fig_trials(); fig_times(); fig_effort()
