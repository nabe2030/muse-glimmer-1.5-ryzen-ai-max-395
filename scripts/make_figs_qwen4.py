"""Draws the figures of QWEN4.md. Usage: python scripts/make_figs_qwen4.py"""
import csv
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "DejaVu Sans"
ROOT = Path(__file__).resolve().parent.parent
Q, QL, G, GL, INK = "#c97a10", "#f3cf94", "#1f5fa8", "#a9c4e8", "#222222"
SETUPS = ["Qwen4-35B-A3B + Gufo 0.45.0", "Glimmer 1.5 + Gufo with tree drafts"]
NAMES = ["Qwen4-35B-A3B", "Muse Glimmer 1.5"]


def read(name):
    rows = list(csv.DictReader(open(ROOT / "data" / name, encoding="utf-8")))
    return [[r for r in rows if r["setup"] == s] for s in SETUPS]


def clean(ax):
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)


def save(fig, name):
    fig.savefig(ROOT / "figures" / name, dpi=150, facecolor="white")
    plt.close(fig)


# Fig. 1 scores
labels = [("T1", "Audit"), ("T2", "Forensics"), ("T3", "Upgrade\nplan"), ("T3b", "Plan\nrevision"), ("T4", "Upgrade"),
          ("T5", "Containment"), ("T6", "Search fix")]
fig, ax = plt.subplots(figsize=(11, 5.3))
for k, (rows, color) in enumerate(zip(read("qwen4_runs.csv"), (Q, G))):
    pts = []
    for t, _ in labels:
        sel = [r for r in rows if r["task"] == t[:2]]
        a, b = ("plan_revision_score", "plan_revision_max") if t == "T3b" else ("score", "max_score")
        pts.append((int(median(int(r[a]) for r in sel)), int(sel[0][b])))
    for i, (a, b) in enumerate(pts):
        x = i + (k - 0.5) * 0.38
        ax.bar(x, a / b * 100, 0.36, color=color, label=f"{NAMES[k]} (total {sum(p[0] for p in pts)})" if i == 0 else None)
        ax.text(x, a / b * 100 + 1.5, f"{a}/{b}", ha="center", fontsize=9.5, color=INK)
ax.set_xticks(range(7), [f"{t}\n{n}" for t, n in labels], fontsize=10)
ax.set_ylim(0, 112)
ax.set_yticks(range(0, 101, 20))
ax.set_ylabel("Share of maximum score (%)")
clean(ax)
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, fontsize=11)
fig.suptitle("Fig. 1  GembaBench scores (median of 3 runs, maximum 166)", x=0.01, ha="left", fontsize=12)
fig.tight_layout(rect=(0, 0, 1, 0.98))
save(fig, "qwen4_fig1_score.png")

# Fig. 2 speed, tokens, time
tot = [r[0] for r in read("qwen4_totals.csv")]
f = lambda k: [float(r[k]) for r in tot]
hm = lambda s: "%d:%02d" % divmod(round(s / 60), 60)
gen, rea = f("generated_tokens"), f("reasoning_tokens")
tg, tp = f("generation_s"), f("prefill_s")
panels = [("Generation speed (tok/s)", [f("generation_tok_s")], [""], lambda v: f"{v:.1f}", 1, 145),
          ("Generated tokens (thousands, 18 runs)", [rea, [a - b for a, b in zip(gen, rea)]], ["reasoning", "other"],
           lambda v: f"{v / 1000:,.0f}K", 1000, 2250),
          ("Model time (hours, 18 runs)", [tg, tp], ["generation", "prefill"], hm, 3600, 5.4)]
fig, axes = plt.subplots(1, 3, figsize=(12, 5))
for ax, (title, parts, names, fmt, unit, ymax) in zip(axes, panels):
    for i, cs in enumerate(((Q, QL), (G, GL))):
        b = 0
        for k, p in enumerate(parts):
            h = p[i] / unit
            ax.bar(i, h, 0.58, bottom=b, color=cs[k], edgecolor="white", lw=1.5)
            if len(parts) > 1:
                sep = "\n" if h > ymax * 0.1 else " "
                big = h > ymax * 0.06
                ax.text(i, b + h / 2, f"{names[k]}{sep}{fmt(p[i])}" if big else fmt(p[i]), ha="center", va="center",
                        fontsize=9.5 if sep == "\n" else 8, color="white" if k == 0 else INK)
            b += h
        ax.text(i, b + ymax * 0.02, fmt(sum(p[i] for p in parts)), ha="center", fontsize=13, weight="bold", color=INK)
    ax.set_xticks([0, 1], ["Qwen4", "Glimmer 1.5"], fontsize=11)
    ax.set_xlim(-0.55, 1.55)
    ax.set_ylim(0, ymax)
    ax.set_title(title, fontsize=11.5)
    clean(ax)
fig.suptitle("Fig. 2  3x the speed, 3.65x the tokens, about the same time", x=0.01, ha="left", fontsize=12)
fig.tight_layout(rect=(0, 0, 1, 0.97))
save(fig, "qwen4_fig2_speed_tokens_time.png")

# Fig. 3 speed by prompt length
data = read("qwen4_speed_by_prompt.csv")
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
for ax, title, key, ymax in ((axes[0], "Generation (tok/s)", "generation_tok_s", 150),
                             (axes[1], "Prefill (tok/s)", "prefill_tok_s", 3500)):
    for rows, color, name in zip(data, (Q, G), NAMES):
        v = [float(r[key]) for r in rows]
        ax.plot(range(5), v, color=color, lw=2.4, marker="o", ms=8)
        for i, y in enumerate(v):
            ax.text(i, y + ymax * 0.035, f"{y:,.0f}", ha="center", fontsize=10, color=INK)
        ax.text(2, v[2] + ymax * 0.10, name, ha="center", fontsize=11, weight="bold", color=INK)
    ax.set_xticks(range(5), ["<20K", "20-50K", "50-100K", "100-150K", "150K+"], fontsize=10)
    ax.set_xlabel("Prompt length (tokens)")
    ax.set_xlim(-0.4, 4.4)
    ax.set_ylim(0, ymax)
    ax.set_title(title, fontsize=11.5)
    ax.grid(axis="y", color="#eeeeee")
    ax.set_axisbelow(True)
    clean(ax)
fig.suptitle("Fig. 3  Speed by prompt length (server logs during GembaBench)", x=0.01, ha="left", fontsize=12)
fig.tight_layout(rect=(0, 0, 1, 0.97))
save(fig, "qwen4_fig3_prompt_length.png")
