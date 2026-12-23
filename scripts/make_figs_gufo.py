"""Draws the figures of GUFO.md. Usage: python scripts/make_figs_gufo.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent.parent / "figures"
plt.rcParams["font.family"] = "DejaVu Sans"
BLUE, GREEN, ORANGE, GRAY = "#1f5fa8", "#2a9d8f", "#e9a03b", "#7a7a7a"


def save(fig, ax_list, name, rect=(0, 0, 1, 1)):
    for ax in ax_list:
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    fig.tight_layout(rect=rect)
    fig.savefig(OUT / name, dpi=150)
    plt.close(fig)


# Fig. 1: GembaBench time, median of 3 runs per task (min, s)
rows = [
    ("Glimmer 1.5 + Gufo", [(17, 44), (23, 27), (27, 12), (27, 24), (21, 53), (5, 51)], "2 h 04 min (159 pts)"),
    ("Qwen4-35B-A3B + Gufo", [(17, 22), (33, 58), (43, 37), (38, 16), (17, 22), (8, 41)], "2 h 39 min (156 pts)"),
    ("Flash-Next + Strata", [(25, 23), (25, 13), (47, 23), (36, 37), (43, 18), (12, 36)], "3 h 11 min (161 pts)"),
    ("Glimmer 1.5 + llama.cpp", [(32, 26), (37, 11), (38, 41), (39, 38), (39, 35), (9, 56)], "3 h 17 min (155 pts)"),
]
tasks = ["T1 Audit", "T2 Forensics", "T3 Upgrade plan", "T4 Upgrade", "T5 Containment", "T6 Search fix"]
colors = [BLUE, "#6f9fd8", GREEN, ORANGE, "#d1495b", "#8d6cab"]
fig, ax = plt.subplots(figsize=(10, 4.4))
for i, (_, times, total) in enumerate(rows):
    left = 0
    for k, (m, s) in enumerate(times):
        v = m + s / 60
        ax.barh(i, v, 0.58, left=left, color=colors[k], edgecolor="white", label=tasks[k] if i == 0 else None)
        ax.text(left + v / 2, i, f"{v:.0f}", ha="center", va="center", fontsize=9, color="black" if k == 3 else "white")
        left += v
    ax.text(left + 2, i, total, va="center", fontsize=9.5, weight="bold" if i == 0 else "normal")
ax.set_yticks(range(4), [r[0] for r in rows], fontsize=10)
ax.invert_yaxis()
ax.set_xlim(0, 258)
ax.set_xticks(range(0, 241, 30))
ax.set_xlabel("Time (minutes, sum of per-task medians; shorter is better)")
ax.legend(ncol=6, fontsize=8.5, loc="lower center", bbox_to_anchor=(0.42, 1.0), frameon=False, columnspacing=1.1, handlelength=1.2)
fig.suptitle("Fig. 1  GembaBench time on the EVO-X2 (points out of 166 in parentheses)", fontsize=11.5, x=0.01, ha="left")
save(fig, [ax], "gufo_fig1_gembabench.png", (0, 0, 1, 0.97))

# Fig. 2: tokens, speed and generation time over 18 runs
names = ["Glimmer 1.5\n+ Gufo", "Qwen4-35B-A3B\n+ Gufo"]
fig, axes = plt.subplots(1, 3, figsize=(10, 4.3))
answer, reasoning = [371, 719], [209, 1325]
axes[0].bar([0, 1], answer, 0.55, color="#a9c4e8", label="Answers and tool calls")
axes[0].bar([0, 1], reasoning, 0.55, bottom=answer, color=ORANGE, label="Reasoning")
for i, v in enumerate([580, 2044]):
    axes[0].text(i, v + 35, f"{v:,}K", ha="center", fontsize=10.5)
axes[0].set(ylim=(0, 2700), ylabel="Thousand tokens")
axes[0].set_title("Generated tokens (18 runs)", fontsize=10.5)
axes[0].legend(fontsize=8.5, loc="upper left", frameon=False)
for ax, vals, labels, title, ylabel, top in (
    (axes[1], [33.2, 86.2], ["33", "86"], "Generation speed", "tok/s", 108),
    (axes[2], [17473 / 3600, 23710 / 3600], ["4 h 51 min", "6 h 35 min"], "Time generating (18 runs)", "Hours", 8.2),
):
    ax.bar([0, 1], vals, 0.55, color=[BLUE, GREEN])
    for i, v in enumerate(vals):
        ax.text(i, v + top * 0.015, labels[i], ha="center", fontsize=10.5)
    ax.set(ylim=(0, top), ylabel=ylabel)
    ax.set_title(title, fontsize=10.5)
for ax in axes:
    ax.set_xticks([0, 1], names, fontsize=9.5)
    ax.set_xlim(-0.6, 1.6)
fig.suptitle("Fig. 2  Output volume, speed and generation time in GembaBench", fontsize=11.5, x=0.01, ha="left")
save(fig, axes, "gufo_fig2_tokens.png", (0, 0, 1, 0.97))

# Fig. 3: ShareGPT throughput
series = [
    ("llama.cpp HIP, no drafter", [13.2, 35.1, 51.6], "#c4c4c4"),
    ("llama.cpp HIP, drafter (length 4)", [21.8, 38.8, 45.0], GRAY),
    ("Gufo, no drafter", [14.6, 47.4, 75.7], "#a9c4e8"),
    ("Gufo, drafter", [31.1, 67.3, 76.2], BLUE),
]
fig, ax = plt.subplots(figsize=(9, 4.9))
for k, (name, vals, color) in enumerate(series):
    xs = [i + (k - 1.5) * 0.2 for i in range(3)]
    ax.bar(xs, vals, 0.188, color=color, label=name)
    for x, v in zip(xs, vals):
        ax.text(x, v + 1.2, f"{v:.1f}", ha="center", fontsize=8.5)
ax.set_xticks(range(3), ["c=1\n(single user)", "c=4\n(one user with subagents)", "c=8\n(team sharing a server)"], fontsize=9.5)
ax.set_ylim(0, 88)
ax.set_ylabel("Total tok/s incl. reasoning (higher is better)")
ax.legend(fontsize=9, loc="upper left", frameon=False)
ax.set_title("Fig. 3  Muse Glimmer 1.5 generation speed (200 ShareGPT prompts, reasoning low)", fontsize=11, loc="left")
save(fig, [ax], "gufo_fig3_speed.png")

# Fig. 4: prefill time (s)
lengths = ["32K", "128K", "254K", "512K", "1M"]
hip = [(81, "81 s"), (398, "7 min"), (979, "16 min"), (2744, "46 min")]
gufo = [(51, "51 s"), (263, "4 min"), (662, "11 min"), (1909, "32 min"), (6253, "1 h 44 min")]
fig, ax = plt.subplots(figsize=(9, 4.7))
hx, gx = [i - 0.19 for i in range(4)], [i + 0.19 for i in range(4)] + [4]
ax.bar(hx, [v / 60 for v, _ in hip], 0.365, color=GRAY, label="llama.cpp HIP")
ax.bar(gx, [v / 60 for v, _ in gufo], 0.365, color=BLUE, label="Gufo")
for xs, data, color in ((hx, hip, "black"), (gx, gufo, BLUE)):
    for x, (v, label) in zip(xs, data):
        ax.text(x, v / 60 + 1.5, label, ha="center", fontsize=8.5, color=color)
ax.set_xticks(range(5), lengths)
ax.set_ylim(0, 118)
ax.set_xlabel("Input length (tokens)")
ax.set_ylabel("Prefill time (minutes, lower is better)")
ax.legend(fontsize=9.5, loc="upper left", frameon=False)
ax.set_title("Fig. 4  Prefill time (one request, drafter on; 1M measured on Gufo only)", fontsize=11, loc="left")
save(fig, [ax], "gufo_fig4_prefill.png")

# Fig. 5: Gufo prefill times modeled as a*n + b*n^2 seconds
a, b = 0.0015109, 4.335e-9
tokens = [31303, 127419, 253655, 511994, 1040868]
linear = [a * n / 60 for n in tokens]
square = [b * n * n / 60 for n in tokens]
fig, ax = plt.subplots(figsize=(9, 4.7))
ax.bar(range(5), linear, 0.55, color=GREEN, label="Weights (proportional to length)")
ax.bar(range(5), square, 0.55, bottom=linear, color=ORANGE, label="Looking back (proportional to length squared)")
for i, (p, q) in enumerate(zip(linear, square)):
    ax.text(i, p + q + 1.5, f"looking back {q / (p + q) * 100:.0f}%", ha="center", fontsize=8.5)
ax.set_xticks(range(5), lengths)
ax.set_ylim(0, 118)
ax.set_xlabel("Input length (tokens)")
ax.set_ylabel("Prefill time (minutes)")
ax.legend(fontsize=9.5, loc="upper left", frameon=False)
ax.set_title("Fig. 5  Estimated split of prefill time on Gufo (fitted to measured times)", fontsize=11, loc="left")
save(fig, [ax], "gufo_fig5_breakdown.png")
