"""Draw the figures in ../figures. Needs matplotlib.
Usage: python3 scripts/make_figs.py [output_dir]   (default: figures/ in this repository)
The numbers are the ones in ../data/*.csv."""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False
out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "figures"
out_dir.mkdir(parents=True, exist_ok=True)
OUT = f"{out_dir}/"
C1, C2, C3, C4, C5 = "#1f5fa8", "#d1495b", "#2a9d8f", "#e9a03b", "#7a7a7a"

# Fig. 1: Artificial Analysis Intelligence Index v5.1
names = ["Muse Glimmer 1.0 (30B)", "Mistral Large 4 (1.05T)", "Qwen4-35B-A3B (35B, xhigh)",
         "MiMo-V2.6-Pro (1.02T)", "Muse Glimmer 1.5 (30B)"]
vals = [6, 24, 24, 27, 31]
cols = [C5, C5, C3, C5, C1]
fig, ax = plt.subplots(figsize=(8, 3.8))
y = range(len(names))
ax.barh(y, vals, color=cols, height=0.6)
for i, v in zip(y, vals):
    ax.text(v + 0.5, i, str(v), va="center", fontsize=11)
ax.set_yticks(list(y)); ax.set_yticklabels(names, fontsize=10.5)
ax.set_xlim(0, 36)
ax.set_xlabel("Artificial Analysis Intelligence Index v5.1 (higher is better)")
ax.set_title("Fig. 1  Where Muse Glimmer 1.5 stands (parameter count)", fontsize=12, loc="left")
for s in ["top", "right"]: ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(OUT + "fig1_positioning.png", dpi=150); plt.close(fig)

# Fig. 2: dense vs. MoE, weights read per token and the rough speed ceiling
labels = ["Muse Glimmer 1.5\n(dense 30B, INT4)", "Qwen4-35B-A3B\n(MoE, ~3B active)"]
read = [15.7, 2.0]
bw = 256
ceil = [bw / r for r in read]
meas = [13.2, 80.2]
fig, axes = plt.subplots(1, 2, figsize=(9, 3.9))
ax = axes[0]
ax.bar([0, 1], read, color=[C1, C3], width=0.55)
for i, v in enumerate(read):
    ax.text(i, v + 0.4, f"~{v:g} GB", ha="center", fontsize=11)
ax.set_xticks([0, 1]); ax.set_xticklabels(labels, fontsize=10)
ax.set_ylim(0, 19); ax.set_ylabel("Weights read per token (GB)")
ax.set_title("Data read for every output token", fontsize=11.5)
ax = axes[1]
x = [0, 1]; w = 0.36
ax.bar([i - w/2 for i in x], ceil, w, color="#c9d6e8", label="Rough ceiling")
ax.bar([i + w/2 for i in x], meas, w, color=[C1, C3], label="Measured (c=1)")
for i in x:
    ax.text(i - w/2, ceil[i] + 3, f"{ceil[i]:.0f}", ha="center", fontsize=10.5)
    ax.text(i + w/2, meas[i] + 3, f"{meas[i]:g}", ha="center", fontsize=10.5)
ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=10)
ax.set_ylim(0, 150); ax.set_ylabel("tok/s")
ax.set_title("Rough speed ceiling vs. measured", fontsize=11.5)
ax.legend(fontsize=9, loc="upper left", frameon=False)
for a in axes:
    for s in ["top", "right"]: a.spines[s].set_visible(False)
fig.suptitle("Fig. 2  Dense vs. MoE (EVO-X2, 256 GB/s memory bandwidth)", fontsize=12, x=0.01, ha="left")
fig.text(0.01, 0.01, "Rough ceiling = 256 GB/s bandwidth ÷ data read per token (Qwen4 figure is approximate).\nMeasured: Glimmer 1.5 without drafter, reasoning low; Qwen4 on Gufo with MTP, no reasoning.",
         fontsize=8.5, color="#555")
fig.tight_layout(rect=(0, 0.09, 1, 0.93)); fig.savefig(OUT + "fig2_dense_vs_moe.png", dpi=150); plt.close(fig)

# Fig. 3: software layers, CUDA and the three routes on AMD
fig, ax = plt.subplots(figsize=(10, 5.2))
ax.set_xlim(0, 10); ax.set_ylim(0, 6.2); ax.axis("off")
def box(x, y, w, h, text, fc, fs=10, tc="black"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec="#444", lw=1))
    ax.text(x + w/2, y + h/2, text, ha="center", va="center", fontsize=fs, color=tc)
ax.text(1.4, 5.85, "NVIDIA", ha="center", fontsize=12, weight="bold")
ax.text(6.4, 5.85, "AMD (Ryzen AI Max+ 395)", ha="center", fontsize=12, weight="bold")
ax.plot([2.95, 2.95], [0.2, 6.0], color="#999", lw=1, ls="--")
# rows: app / engine / API / hardware
box(0.2, 4.4, 2.5, 1.0, "llama.cpp, vLLM,\nSGLang, etc.", "#e8eef7")
box(0.2, 2.9, 2.5, 1.2, "CUDA\n(cuBLAS, FlashAttention\ntuned by NVIDIA)", "#cfdcf0")
box(0.2, 0.4, 2.5, 1.9, "NVIDIA GPU\n(DGX Spark, RTX)", "#b7c9e6")
# AMD columns
xs = [3.2, 5.45, 7.7]; wcol = 2.1
box(xs[0], 4.4, wcol, 1.0, "llama.cpp\n(Vulkan build)", "#fde8d0")
box(xs[1], 4.4, wcol, 1.0, "llama.cpp (HIP build)\nvLLM (ROCm)\nmuse-inference (Meta)", "#fde8d0", fs=9.5)
box(xs[2], 4.4, wcol, 1.0, "Gufo (dedicated engine)\n1.5 only via community\npackage / extension", "#fde8d0", fs=9.5)
box(xs[0], 2.9, wcol, 1.2, "Vulkan\n(cross-vendor graphics\nAPI, separate code)", "#f8d2a8")
box(xs[1], 2.9, wcol, 1.2, "HIP / ROCm\n(CUDA source compiled\nfor AMD)", "#f8d2a8")
box(xs[2], 2.9, wcol, 1.2, "HIP / ROCm\n+ per-model\ncustom kernels", "#f8d2a8")
box(3.2, 0.4, 6.6, 1.9, "Radeon 8060S (GPU)\nMemory shared with the CPU (96 GiB assigned to the GPU)", "#f3bd85")
ax.text(xs[0]+wcol/2, 2.7, "Runs on any GPU", ha="center", va="top", fontsize=8.5, color="#7a3e00")
ax.text(xs[1]+wcol/2, 2.7, "Reuses CUDA-side tuning", ha="center", va="top", fontsize=8.5, color="#7a3e00")
ax.text(xs[2]+wcol/2, 2.7, "Fast for supported models only", ha="center", va="top", fontsize=8.5, color="#7a3e00")
ax.set_title("Fig. 3  NVIDIA CUDA vs. the three routes on AMD", fontsize=12, loc="left")
fig.tight_layout(); fig.savefig(OUT + "fig3_stack.png", dpi=150); plt.close(fig)

# Fig. 4: speed
c = [1, 4, 8]
series = [
    ("HIP, no drafter", [13.16, 35.09, 51.64], C1, "-", "o"),
    ("Vulkan, no drafter", [13.18, 38.14, 52.15], C2, "-", "o"),
    ("HIP, drafter (length 4)", [21.84, 38.77, 45.02], C1, "--", "s"),
    ("Vulkan, drafter (length 4)", [23.13, 27.70, 34.23], C2, "--", "s"),
    ("HIP, drafter (length 15, Meta default)", [22.80, 30.06, 32.51], C4, ":", "^"),
    ("Ref.: vLLM (BF16), drafter", [10.04, 31.81, 48.63], C5, "-.", "D"),
]
fig, ax = plt.subplots(figsize=(8.5, 5))
for name, v, col, ls, mk in series:
    ax.plot(c, v, color=col, ls=ls, marker=mk, lw=2, ms=6, label=name)
ax.set_xticks(c)
ax.set_xticklabels(["c=1\n(single user)", "c=4", "c=8\n(team, shared server)"], fontsize=10)
ax.set_ylabel("Total tok/s (incl. reasoning, higher is better)")
ax.set_ylim(0, 60); ax.set_xlim(0.5, 8.5)
ax.grid(axis="y", color="#ddd")
ax.legend(fontsize=9.5, loc="upper left", frameon=False)
ax.set_title("Fig. 4  Muse Glimmer 1.5 speed (EVO-X2, 200 ShareGPT prompts, reasoning low)", fontsize=12, loc="left")
for s in ["top", "right"]: ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(OUT + "fig4_speed.png", dpi=150); plt.close(fig)

# Fig. 5: time per draft-verify step vs. columns computed at once
cols_n = [1, 4, 5, 8, 9, 16, 20, 40]
hip = [71, 106, 99, 136, 131, 151, 243, 396]
vk = [70, 97, 92, 132, 322, 280, 330, 515]
fig, ax = plt.subplots(figsize=(8.5, 4.8))
ax.axvspan(8.5, 45, color="#f4f4f4")
ax.axvline(8.5, color="#888", ls="--", lw=1)
ax.text(9.3, 560, "9+ columns", fontsize=10, color="#555", va="top")
ax.text(7.7, 560, "Up to 8 columns", fontsize=10, color="#555", va="top", ha="right")
ax.plot(cols_n, hip, color=C1, marker="o", lw=2, label="HIP")
ax.plot(cols_n, vk, color=C2, marker="o", lw=2, label="Vulkan")
ax.set_xscale("log")
ax.set_xticks(cols_n); ax.set_xticklabels([str(n) for n in cols_n])
ax.minorticks_off()
ax.set_xlim(0.8, 45); ax.set_ylim(0, 580)
ax.set_xlabel("Columns computed at once (concurrency × (draft length + 1))")
ax.set_ylabel("Time per draft-verify step (ms, lower is better)")
ax.grid(axis="y", color="#ddd")
ax.legend(fontsize=10, loc="upper left", bbox_to_anchor=(0.0, 0.88), frameon=False)
ax.set_title("Fig. 5  Where HIP and Vulkan trade places", fontsize=12, loc="left")
fig.text(0.01, 0.01, "9 and 16 columns are from a 6-prompt pilot; the rest from the 200-prompt run.", fontsize=8.5, color="#555")
for s in ["top", "right"]: ax.spines[s].set_visible(False)
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(OUT + "fig5_hip_vulkan.png", dpi=150); plt.close(fig)
print("ok")


# Fig. 6: prefill speed at long context
L = [32, 128, 254, 512]
fig, ax = plt.subplots(figsize=(8.5, 4.8))
ax.plot(L, [388, 320, 259, 187], color=C1, marker="o", lw=2, label="llama.cpp HIP")
ax.plot(L, [306, 177, 113, 64], color=C4, marker="s", lw=2, label="muse-inference (Meta)")
ax.plot(L[:3], [540, 415, 319], color=C3, marker="^", lw=2, label="Gufo + community Loom package")
ax.text(262, 322, "Loom is capped\nat 262,144 tokens", fontsize=9, color=C3, va="center")
ax.text(600, 250, "~46 min to\nread 512K", fontsize=9, color=C1, ha="right", va="bottom")
ax.text(500, 50, "~2 h 13 min", fontsize=9, color=C4, ha="right", va="top")
ax.set_xscale("log", base=2)
ax.set_xticks(L); ax.set_xticklabels(["32K", "128K", "256K", "512K"])
ax.minorticks_off()
ax.set_xlim(26, 640); ax.set_ylim(0, 600)
ax.set_xlabel("Input length (tokens)")
ax.set_ylabel("Prefill speed (tok/s, higher is better)")
ax.grid(axis="y", color="#ddd")
ax.legend(fontsize=9.5, loc="upper right", frameon=False)
ax.set_title("Fig. 6  Prefill speed at long context (EVO-X2, single request)", fontsize=12, loc="left")
for sp in ["top", "right"]: ax.spines[sp].set_visible(False)
fig.tight_layout(); fig.savefig(OUT + "fig6_longctx_prefill.png", dpi=150); plt.close(fig)

# Fig. 8: Aider Polyglot
models = ["Muse Glimmer 1.0\n(DGX Spark)", "Qwen4-35B-A3B\n(EVO-X2, Gufo)", "Muse Glimmer 1.5\n(EVO-X2, llama.cpp)"]
first = [20.4, 22.2, 31.6]; fixed = [48.0, 60.0, 78.2]
x = [0, 1, 2]; w = 0.36
fig, ax = plt.subplots(figsize=(8.5, 4.6))
ax.bar([i - w/2 for i in x], first, w, color="#9fb7d9", label="Pass on first attempt")
ax.bar([i + w/2 for i in x], fixed, w, color=[C5, C3, C1], label="Pass after fixes")
for i in x:
    ax.text(i - w/2, first[i] + 1.5, f"{first[i]:.1f}%", ha="center", fontsize=10)
    ax.text(i + w/2, fixed[i] + 1.5, f"{fixed[i]:.1f}%", ha="center", fontsize=10)
ax.set_xticks(x); ax.set_xticklabels(models, fontsize=10)
ax.set_ylim(0, 100); ax.set_ylabel("Pass rate (225 problems, higher is better)")
ax.legend(fontsize=9.5, loc="upper left", frameon=False)
ax.set_title("Fig. 8  Aider Polyglot (reasoning high)", fontsize=12, loc="left")
fig.text(0.01, 0.01, "Temperature: 1.0 for 1.5 (recommended), 0 for the others. Output cap: 8,192 for 1.0 only (32,768 for the others).", fontsize=8.5, color="#555")
for sp in ["top", "right"]: ax.spines[sp].set_visible(False)
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(OUT + "fig8_aider.png", dpi=150); plt.close(fig)

# Fig. 7: image-reading time
cats = ["Description", "JSON extraction", "PPE check"]
series = [("1.5 high", [128.4, 73.3, 71.9], C1), ("1.5 medium", [91.3, 42.6, 36.1], "#5b8fd0"),
          ("1.5 low", [65.8, 23.7, 20.7], "#a9c4e8"), ("Glimmer 1.0", [49.0, 29.0, 31.5], C5),
          ("Qwen4 + Gufo", [10.7, 2.4, 3.2], C3)]
fig, ax = plt.subplots(figsize=(9, 4.8))
n = len(series); w = 0.16
for k, (name, v, col) in enumerate(series):
    xs_ = [i + (k - (n-1)/2) * w for i in range(3)]
    ax.bar(xs_, v, w, color=col, label=name)
    for xx, vv in zip(xs_, v):
        ax.text(xx, vv + 2, f"{vv:.0f}", ha="center", fontsize=8.5)
ax.set_xticks(range(3)); ax.set_xticklabels(cats, fontsize=10.5)
ax.set_ylim(0, 150); ax.set_ylabel("Mean response time (s, lower is better)")
ax.legend(fontsize=9.5, loc="upper right", frameon=False)
ax.set_title("Fig. 7  Image-reading response time (13 tasks, all conditions scored 100%)", fontsize=12, loc="left")
fig.text(0.01, 0.01, "Glimmer 1.0 on DGX Spark, others on EVO-X2. Qwen4 without reasoning; 1.0 with no reasoning setting.", fontsize=8.5, color="#555")
for sp in ["top", "right"]: ax.spines[sp].set_visible(False)
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(OUT + "fig7_image_time.png", dpi=150); plt.close(fig)
