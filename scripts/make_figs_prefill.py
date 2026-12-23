"""Draws the figures of PREFILL.md. Usage: python scripts/make_figs_prefill.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

plt.rcParams["font.family"] = "DejaVu Sans"
OUT = Path(__file__).resolve().parent.parent / "figures"
C1, C2, C3, C4, C5 = "#1f5fa8", "#d1495b", "#2a9d8f", "#e9a03b", "#7a7a7a"
LIGHT = "#a9c4e8"
INK = "#222222"


def clean(ax):
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)


def save(fig, name):
    fig.savefig(OUT / name, dpi=150, facecolor="white")
    plt.close(fig)


def box(ax, x, y, w, h, text, fc="white", ec=C5, fs=10.5, color=INK, weight="normal", lw=1.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.08", fc=fc, ec=ec, lw=lw))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=color, weight=weight, linespacing=1.45)


def arrow(ax, x0, y0, x1, y1, color=C5):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=color, lw=1.6))


# Fig. 1: time split of one prefill pass
fig, ax = plt.subplots(figsize=(9, 3.5))
rows = [("At 128K", 2.31, 2.71, 5.40), ("At 512K", 9.33, 2.72, 12.40)]
for i, (n, att, gemm, tot) in enumerate(rows):
    rest = tot - att - gemm
    left = 0
    for v, c, lab, tc in ((gemm, C3, "Weight computation", "white"), (att, C4, "Global attention", INK), (rest, "#c4c4c4", "Other", INK)):
        ax.barh(i, v, 0.55, left=left, color=c, edgecolor="white", linewidth=2, label=lab if i == 0 else None)
        if v > 1:
            ax.text(left + v / 2, i, f"{v:.1f} s ({v / tot * 100:.0f}%)", ha="center", va="center", fontsize=10, color=tc)
        left += v
    ax.text(left + 0.15, i, f"{tot:.1f} s", va="center", fontsize=11, weight="bold")
ax.set_yticks(range(2))
ax.set_yticklabels([r[0] for r in rows], fontsize=11)
ax.invert_yaxis()
ax.set_xlim(0, 14)
ax.set_xlabel("Time to read 2,048 tokens (s, shorter is better)")
ax.legend(ncol=3, fontsize=10, loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False)
fig.suptitle("Fig. 1  Time split of one prefill pass (EVO-X2, before the patches, rocprofv3)", fontsize=12, x=0.01, ha="left")
clean(ax)
fig.tight_layout(rect=(0, 0, 1, 0.97))
save(fig, "prefill_fig1_breakdown.png")

# Fig. 2: the three directions
fig, ax = plt.subplots(figsize=(10, 5.2))
ax.set_xlim(0, 10)
ax.set_ylim(0, 5.0)
ax.axis("off")
cols = [(0.15, "Do less work", "Global attention takes\n75% of the time", "Improve the kernel\n(8 variants)", "Adopted", "Reading 512K takes\n10% less time", C1),
        (3.45, "Raise the power", "Capped at about 85 W\nin Balanced mode", "Performance mode\n(about 120 W)", "Not adopted", "10% less time, but the\nGPU reaches 100 °C", C5),
        (6.75, "Keep the KV cache", "Lost on a date change\nor a restart", "Keep the date,\ncache on disk", "Adopted", "A 512K conversation\nresumes in about 2 s", C1)]
for x, head, why, how, verdict, res, c in cols:
    w = 3.1
    box(ax, x, 4.15, w, 0.6, head, fc=c, ec=c, color="white", fs=13, weight="bold")
    ax.text(x + 0.02, 3.86, "What we found", fontsize=9, color="#555")
    box(ax, x, 3.0, w, 0.78, why)
    arrow(ax, x + w / 2, 2.98, x + w / 2, 2.62)
    ax.text(x + 0.02, 2.45, "What we tried", fontsize=9, color="#555")
    box(ax, x, 1.6, w, 0.78, how)
    arrow(ax, x + w / 2, 1.58, x + w / 2, 1.22)
    box(ax, x, 0.15, w, 1.0, f"{verdict}\n{res}", fc="#eaf1fa" if verdict == "Adopted" else "#f1f1f1", ec=c, lw=1.8)
fig.suptitle("Fig. 2  Three directions and their results", fontsize=12, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.97))
save(fig, "prefill_fig2_plan.png")

# Fig. 3: kernel variants
cand = [("Fewer registers,\nmore threads", None, 0.6),
        ("Share across 16 tokens\n+ skip", -1.3, -2.5),
        ("Expand once\nper block of KV", -4.9, -6.4),
        ("Skip needless\nmultiplications", -5.0, -6.5),
        ("Expand once per block\n+ skip", -8.2, -9.8),
        ("Share across 32 tokens\n+ skip", -13.1, -14.0),
        ("... and fill idle\nGPU slots (adopted)", -16.0, -16.7)]
fig, ax = plt.subplots(figsize=(9.5, 6.0))
h = 0.36
for i, (n, a, b) in enumerate(cand):
    last = i == len(cand) - 1
    for v, dy, c in ((a, -h / 2, LIGHT), (b, h / 2, C1)):
        if v is None:
            ax.text(-0.25, i + dy, "not measured", va="center", ha="right", fontsize=9, color="#555")
            continue
        ax.barh(i + dy, v, h * 0.94, color=c)
        t = f"{v:+.1f}%".replace("-", "−")
        if v < 0:
            ax.text(min(v - 0.2, -10.3) if -10.5 < v < -9 else v - 0.2, i + dy, t, va="center", ha="right", fontsize=9.5, weight="bold" if last else "normal")
        else:
            ax.text(v + 0.2, i + dy, t, va="center", ha="left", fontsize=9.5)
ax.axvline(0, color=INK, lw=1)
ax.axvline(-10, color=C2, lw=1.2, ls="--", zorder=0)
ax.text(-10, -0.84, "Bar for adoption: −10%", color=INK, fontsize=9.5, ha="center", va="bottom")
ax.set_yticks(range(len(cand)))
ax.set_yticklabels([c[0] for c in cand], fontsize=10)
ax.set_ylim(len(cand) - 0.45, -0.75)
ax.set_xlim(-19.5, 2.6)
ax.set_xticks([-15, -10, -5, 0])
ax.set_xticklabels(["−15%", "−10%", "−5%", "0%"])
ax.set_xlabel("Change in time per global attention layer (further left is faster)")
hs = [Rectangle((0, 0), 1, 1, color=LIGHT), Rectangle((0, 0), 1, 1, color=C1)]
ax.legend(hs, ["At 128K", "At 512K"], fontsize=10, loc="upper left", bbox_to_anchor=(0.0, 0.80), frameon=False)
fig.suptitle("Fig. 3  Kernel variants compared with the original (EVO-X2)", fontsize=12, x=0.01, ha="left")
clean(ax)
fig.tight_layout(rect=(0, 0, 1, 0.98))
save(fig, "prefill_fig3_candidates.png")

# Fig. 4: sharing the expanded KV
fig, axes = plt.subplots(1, 2, figsize=(10.5, 5.0))
for ax, per, ttl, times, c in ((axes[0], 1, "Before: shared across 8 tokens", "256 times", C5), (axes[1], 4, "After: shared across 32 tokens", "64 times", C1)):
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10.6)
    ax.axis("off")
    ax.text(5, 10.1, ttl, ha="center", va="center", fontsize=12.5, weight="bold", color=c)
    ax.text(1.65, 9.35, "Past KV (4-bit)", ha="center", fontsize=9.5)
    ax.text(5.15, 9.35, "Expand to 16-bit", ha="center", fontsize=9.5)
    ax.text(8.5, 9.35, "New input", ha="center", fontsize=9.5)
    box(ax, 0.4, 2.35, 2.5, 6.6, "The same KV\nis read from\nthe start\nevery time", fc="#fdf3e3", ec=C4, fs=11)
    n = 4 // per
    for g in range(4):
        top = 8.95 - g * 1.7
        ax.add_patch(Rectangle((7.3, top - 1.45), 2.4, 1.45, fc="#eaf1fa", ec="white"))
        ax.text(8.5, top - 0.725, "8 tokens", ha="center", va="center", fontsize=10.5)
    for g in range(n):
        top = 8.95 - g * 1.7 * per
        height = 1.7 * per - 0.25
        mid = top - height / 2
        if per == 4:
            ax.add_patch(Rectangle((7.2, top - height - 0.08), 2.6, height + 0.16, fc="none", ec=C1, lw=1.8))
        box(ax, 4.15, mid - 0.45, 2.0, 0.9, "Expand", fc=C4, ec=C4, fs=11)
        arrow(ax, 2.95, mid, 4.1, mid)
        arrow(ax, 6.2, mid, 7.15, mid)
    ax.text(5, 1.45, f"{times} per 2,048 tokens", ha="center", va="center", fontsize=13, weight="bold", color=c)
    ax.text(5, 0.6, "(32 tokens shown)", ha="center", va="center", fontsize=9.5, color="#555")
fig.suptitle("Fig. 4  How the expanded KV is shared", fontsize=12, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.97))
save(fig, "prefill_fig4_share.png")

# Fig. 5: read time before and after
L = ["32K", "128K", "254K", "512K"]
bef, aft = [50.8, 261.9, 662.2, 1909.2], [50.8, 251.3, 614.6, 1715.47]


def t(s):
    if s < 100:
        return f"{s:.0f} s"
    s = round(s)
    return f"{s // 60} min {s % 60} s"


fig, ax = plt.subplots(figsize=(9, 4.8))
w = 0.38
ax.bar([i - w / 2 for i in range(4)], [v / 60 for v in bef], w * 0.96, color=C5, label="Before")
ax.bar([i + w / 2 for i in range(4)], [v / 60 for v in aft], w * 0.96, color=C1, label="After")
for i in range(1, 4):
    ax.text(i + w / 2, aft[i] / 60 + 0.5, f"−{(1 - aft[i] / bef[i]) * 100:.0f}%", ha="center", fontsize=11, weight="bold", color=INK)
ticks = ["32K\n51 s (no change)"] + [f"{L[i]}\n{t(bef[i])}\n→ {t(aft[i])}" for i in range(1, 4)]
ax.set_xticks(range(4))
ax.set_xticklabels(ticks, fontsize=10.5)
ax.set_ylim(0, 35)
ax.set_ylabel("Time to read the input (min, shorter is better)")
ax.legend(fontsize=10.5, loc="upper left", frameon=False)
ax.set_title("Fig. 5  Time to read a long input (EVO-X2, one request)", fontsize=12, loc="left")
clean(ax)
fig.tight_layout()
save(fig, "prefill_fig5_result.png")

# Fig. 6: the date and the cache
fig, ax = plt.subplots(figsize=(10, 4.3))
ax.set_xlim(0, 10)
ax.set_ylim(0, 4.3)
ax.axis("off")
rows = [(3.15, "Dec 23", "Saved cache", None, LIGHT),
        (1.85, "Dec 24", "Before: a new date breaks the match from the very start", "Rereads everything", "#dddddd"),
        (0.55, "Dec 23", "After: the conversation keeps the date it began with", "Reads only the rest", LIGHT)]
for y, date, title, res, c in rows:
    ax.text(0.15, y + 0.78, title, fontsize=10.5, va="center")
    bad = date == "Dec 24"
    ax.add_patch(Rectangle((0.15, y), 1.0, 0.55, fc=C2 if bad else C4, ec="white"))
    ax.text(0.65, y + 0.275, date, ha="center", va="center", fontsize=11, color="white" if bad else INK, weight="bold")
    ax.add_patch(Rectangle((1.18, y), 5.2, 0.55, fc=c, ec="white"))
    ax.text(3.78, y + 0.275, "Conversation so far", ha="center", va="center", fontsize=10.5)
    if res:
        ax.add_patch(Rectangle((6.41, y), 1.05, 0.55, fc=C1, ec="white"))
        ax.text(6.935, y + 0.275, "Question", ha="center", va="center", fontsize=10.5, color="white")
        ax.text(7.65, y + 0.275, res, va="center", fontsize=11.5, weight="bold")
fig.suptitle("Fig. 6  Why a date change forces a full reread (order of the prompt)", fontsize=12, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.97))
save(fig, "prefill_fig6_date.png")

# Fig. 7: power modes
fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.3), gridspec_kw={"width_ratios": [1, 1.15]})
ax = axes[0]
items = [("Read time", -10.1), ("GPU power", 41.4), ("Energy per read", 26.7)]
for i, (n, v) in enumerate(items):
    ax.barh(i, v, 0.5, color=C1 if v < 0 else C4)
    ax.text(v + (1.2 if v > 0 else -1.2), i, f"{v:+.0f}%".replace("-", "−"), va="center", ha="left" if v > 0 else "right", fontsize=11, weight="bold")
ax.axvline(0, color=INK, lw=1)
ax.set_yticks(range(3))
ax.set_yticklabels([n for n, _ in items], fontsize=10.5)
ax.invert_yaxis()
ax.set_xlim(-22, 54)
ax.set_xticks([])
ax.set_title("Change from Balanced (128K)", fontsize=11)
for s in ["top", "right", "bottom"]:
    ax.spines[s].set_visible(False)
ax = axes[1]
temp = [90.8, 94.2, 94.9, 95.7, 95.6, 95.5, 96.0, 96.2, 96.4]
ax.plot(range(9), temp, color=C2, lw=2, marker="o", ms=6)
ax.text(8, 97.0, "96.4 °C", ha="center", fontsize=10)
ax.text(0.15, 90.0, "90.8 °C", ha="left", fontsize=10)
ax.axhline(77, color=C5, lw=1.4, ls="--")
ax.text(8.2, 77.6, "For reference: Balanced averages 77 °C (128K)", ha="right", fontsize=10)
ax.set_ylim(70, 102)
ax.set_xlim(-0.4, 8.6)
ax.set_xticks(range(9))
ax.set_xlabel("Time since the start of the read (min)")
ax.set_ylabel("GPU temperature (°C, 1-min mean)")
ax.set_title("Temperature while reading 254K in Performance", fontsize=11)
clean(ax)
fig.suptitle("Fig. 7  Performance mode: effect and temperature (EVO-X2)", fontsize=12, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.97))
save(fig, "prefill_fig7_power.png")
