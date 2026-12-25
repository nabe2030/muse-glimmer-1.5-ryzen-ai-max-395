"""Draws the figures of TREE.md. Usage: python scripts/make_figs_tree.py"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

plt.rcParams["font.family"] = "DejaVu Sans"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "figures"
C1, C2, C3, C4, C5 = "#1f5fa8", "#d1495b", "#2a9d8f", "#e9a03b", "#7a7a7a"
LIGHT, INK, GR = "#a9c4e8", "#222222", "#e4e4e4"


def col(name, *keys):
    rows = list(csv.DictReader(open(ROOT / "data" / name, encoding="utf-8")))
    return [[float(r[k]) for r in rows] for k in keys]


def clean(ax):
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)


def save(fig, name):
    fig.savefig(OUT / name, dpi=150, facecolor="white")
    plt.close(fig)


def node(ax, x, y, t, kind, w=1.0, h=0.62):
    fc, ec, tc = {"root": (C5, C5, "white"), "ok": (C1, C1, "white"), "ng": (GR, "#bbbbbb", "#555555"),
                  "new": ("white", C3, INK)}[kind]
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.1", fc=fc, ec=ec,
                                lw=2 if kind == "new" else 1.2, ls="--" if kind == "new" else "-", zorder=3))
    ax.text(x, y, t, ha="center", va="center", fontsize=11, color=tc, zorder=4)


def edge(ax, a, b, ok):
    ax.plot([a[0] + 0.5, b[0] - 0.5], [a[1], b[1]], color=C1 if ok else "#bbbbbb", lw=2.4 if ok else 1.4, zorder=1)


# Fig. 1
fig, ax = plt.subplots(figsize=(11, 6.0))
ax.set_xlim(0, 11)
ax.set_ylim(0, 6.6)
ax.axis("off")
X = [0.75 + 1.32 * i for i in range(8)]
ax.text(0.2, 6.25, "Chain: verifies a single path", fontsize=13, weight="bold", color=C5)
y = 5.35
ws = ["The", "weather", "was", "very", "nice", "and", "warm", "all"]
kd = ["root", "ok"] + ["ng"] * 6
for i, (w, k) in enumerate(zip(ws, kd)):
    node(ax, X[i], y, w, k)
    if i:
        edge(ax, (X[i - 1], y), (X[i], y), i == 1)
ax.text((X[2] + X[7]) / 2, y - 0.62, "Once 'was' is rejected, everything after it is wasted", ha="center", va="center", fontsize=10.5, color=INK)
node(ax, X[2], 4.0, "today", "new")
ax.plot([X[1] + 0.35, X[2] - 0.5], [y - 0.31, 4.0], color=C3, lw=1.8, ls="--", zorder=1)
ax.text(X[2] + 0.75, 4.0, "→ advances 2 tokens (1 accepted + 1 from the main model)", va="center", fontsize=11.5, weight="bold")
ax.plot([0.2, 10.8], [3.4, 3.4], color="#cccccc", lw=1)
ax.text(0.2, 3.0, "Tree: spends the same 8 tokens on the likeliest branches", fontsize=13, weight="bold", color=C1)
P = {0: (X[0], 1.75, "The", "root"), 1: (X[1], 2.2, "weather", "ok"), 7: (X[1], 1.3, "cat", "ng"), 2: (X[2], 2.2, "was", "ng"),
     3: (X[2], 1.3, "today", "ok"), 6: (X[3], 2.2, "very", "ng"), 4: (X[3], 1.3, "is", "ok"), 5: (X[4], 1.3, "fine", "ok")}
for a, b, ok in ((0, 1, 1), (0, 7, 0), (1, 2, 0), (1, 3, 1), (2, 6, 0), (3, 4, 1), (4, 5, 1)):
    edge(ax, P[a][:2], P[b][:2], ok)
for x, yy, t, k in P.values():
    node(ax, x, yy, t, k)
node(ax, X[5], 1.3, "and", "new")
ax.plot([X[4] + 0.5, X[5] - 0.5], [1.3, 1.3], color=C3, lw=1.8, ls="--", zorder=1)
ax.text(X[2] - 0.5, 0.62, "→ advances 5 tokens (4 accepted + 1 from the main model)", va="center", fontsize=11.5, weight="bold")
lx = 0.2
for k, t, w in (("root", "already final", 1.9), ("ok", "accepted", 1.6), ("ng", "rejected", 1.6), ("new", "token from the main model", 3)):
    node(ax, lx + 0.2, 0.12, "", k, 0.36, 0.22)
    ax.text(lx + 0.48, 0.12, t, va="center", fontsize=10)
    lx += w
fig.suptitle("Fig. 1  Chain and tree speculative decoding (illustration, 8 verified tokens each)", fontsize=12, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.97))
save(fig, "tree_fig1_chain_vs_tree.png")

# Fig. 2
fig, ax = plt.subplots(figsize=(11, 5.6))
ax.set_xlim(0, 11)
ax.set_ylim(0, 6.2)
ax.axis("off")
x0, cw = 3.0, 0.98


def row(y, cells):
    ax.add_patch(Rectangle((x0 - 2.1, y), 2.05, 0.62, fc=LIGHT, ec="white"))
    ax.text(x0 - 1.07, y + 0.31, "Earlier K/V", ha="center", va="center", fontsize=10.5)
    for i, (t, k) in enumerate(cells):
        fc, tc = {"a": (C1, "white"), "m": (GR, "#777777"), "e": ("white", INK)}[k]
        ax.add_patch(Rectangle((x0 + i * cw, y), cw - 0.05, 0.62, fc=fc, ec="#cccccc" if k == "e" else "white"))
        ax.text(x0 + i * cw + cw / 2 - 0.025, y + 0.31, t, ha="center", va="center", fontsize=11, color=tc)


H = [(5.55, "1. One token at a time (reference)", INK), (3.65, "2. Only masking the other branches", INK), (1.45, "3. This implementation: ancestors gathered at their own positions first", C1)]
for y, t, c in H:
    ax.text(0.9, y + 0.12, t, fontsize=12, weight="bold", color=c)
A = [("The", "a"), ("weather", "a"), ("today", "a"), ("is", "a"), ("fine", "a")]
row(4.75, A + [("", "e")] * 3)
row(2.85, [("The", "a"), ("weather", "a"), ("was", "m"), ("today", "a"), ("is", "a"), ("fine", "a"), ("very", "m"), ("cat", "m")])
ax.text(0.9, 2.42, "Same tokens, but at shifted positions: the order of additions changes, so the last bits can change", fontsize=10.5, va="center")
row(0.65, A + [("", "e")] * 3)
ax.text(0.9, 0.2, "Same values, positions and order of additions as 1: the result is bit-identical", fontsize=10.5, va="center")
fig.suptitle("Fig. 2  K/V read when verifying 'fine' (illustration)", fontsize=12, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.97))
save(fig, "tree_fig2_attention.png")


def pair(ax, labs, a, b, ymax, w=0.38):
    n = len(labs)
    ax.bar([i - w / 2 for i in range(n)], a, w * 0.95, color=C5, label="Chain")
    ax.bar([i + w / 2 for i in range(n)], b, w * 0.95, color=C1, label="Tree")
    for i in range(n):
        ax.text(i - w / 2, a[i] + ymax * 0.012, f"{a[i] + 1e-6:.1f}", ha="center", va="bottom", fontsize=10)
        ax.text(i + w / 2, b[i] + ymax * 0.012, f"{b[i] + 1e-6:.1f}", ha="center", va="bottom", fontsize=10, weight="bold")
        ax.text(i + w / 2, b[i] / 2, f"+{(b[i] / a[i] - 1) * 100:.0f}%", ha="center", va="center", fontsize=11, weight="bold", color="white")
    ax.set_xticks(range(n))
    ax.set_xticklabels(labs, fontsize=10.5)
    ax.set_ylim(0, ymax)
    ax.set_ylabel("Generation speed (tok/s, higher is better)")
    ax.legend(fontsize=10.5, loc="upper left", frameon=False, ncol=2)
    clean(ax)


# Fig. 3
fig, ax = plt.subplots(figsize=(9.5, 4.8))
pair(ax, ["All", "Server operations", "Code", "Japanese prose"], *col("tree_speed_topics.csv", "chain_tok_s", "tree_tok_s"), 60)
fig.suptitle("Fig. 3  Generation speed by topic (EVO-X2, c=1)", fontsize=12, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.98))
save(fig, "tree_fig3_speed_c1.png")

# Fig. 4
fig, ax = plt.subplots(figsize=(9.5, 4.8))
pair(ax, ["c=1\n(one user)", "c=2\n(main agent + 1 subagent)", "c=4\n(several subagents)"], *col("tree_speed_concurrency.csv", "chain_total_tok_s", "tree_total_tok_s"), 105)
fig.suptitle("Fig. 4  Total speed by concurrency (EVO-X2, 200 ShareGPT prompts, prefill included)", fontsize=12, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.98))
save(fig, "tree_fig4_concurrency.png")

# Fig. 5
m = col("tree_verify_cost.csv", "depth_2048_ms")[0]
fig, ax = plt.subplots(figsize=(9.5, 4.6))
ax.bar(range(1, 33), m, 0.8, color=[C1] * 16 + [C4] * 16)
ax.set_ylim(0, 112)
ax.set_xlim(0.2, 32.8)
ax.set_xticks([1, 4, 8, 12, 16, 17, 20, 24, 28, 32])
ax.set_xlabel("Tokens verified in one step (all requests together)")
ax.set_ylabel("Main model time (ms)")
for x, ha, dx in ((1, "left", -0.4), (16, "right", 0.4), (17, "left", -0.4), (32, "right", 0.4)):
    ax.text(x + dx, m[x - 1] + 1.5, f"{m[x - 1]:.1f}", ha=ha, va="bottom", fontsize=11, weight="bold")
ax.text(8.5, 86, "almost flat up to\n16 tokens", ha="center", va="center", fontsize=11, color=C1)
ax.text(24.5, 104.5, "the 17th token adds about 20 ms", ha="center", va="center", fontsize=11, color=INK)
fig.suptitle("Fig. 5  Time to verify a step (EVO-X2, at a depth of 2K tokens)", fontsize=12, x=0.01, ha="left")
clean(ax)
fig.tight_layout(rect=(0, 0, 1, 0.98))
save(fig, "tree_fig5_verify_cost.png")
