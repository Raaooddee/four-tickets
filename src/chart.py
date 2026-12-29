"""Main chart for the README and report."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
b = json.loads((ROOT / "docs/data/results.json").read_text())["bins"]
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 12, "svg.fonttype": "none"})
fig, ax = plt.subplots(figsize=(10, 5.2), dpi=160)
x = [i + .5 for i in range(20)]
ax.bar(x, b["after"], width=.72, color="#257de0", label="2026, first weighted lottery", zorder=2)
ax.fill_between(x, b["low"], b["high"], color="#191919", alpha=.12, lw=0, zorder=3, label="Range, 2022 to 2025")
ax.plot(x, b["before"], color="#191919", lw=2, zorder=4, label="Average, 2022 to 2025")
ax.annotate(f"{b['after'][0]:.0f}% of offers land less than 1%\nabove the cutoff, up from {b['before'][0]:.0f}%", (0.95, 15.6), (2.2, 14.1), color="#191919", fontsize=13)
ax.set(xlim=(0, 20), ylim=(0, 18.5), xlabel="How far the offer is above the wage cutoff it reached")
ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
ax.set_xticks(range(0, 21, 2))
ax.set_yticks([0, 5, 10, 15])
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
ax.grid(axis="y", color="#e6e6e6", lw=1, zorder=0)
ax.set_axisbelow(True)
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.tick_params(length=0, colors="#666666")
ax.xaxis.label.set_color("#666666")
ax.legend(frameon=False, loc="upper right", bbox_to_anchor=(1, .8), fontsize=11)
fig.suptitle("After the lottery started favoring higher wage levels, offers piled up just over the line", x=.012, y=.985, ha="left", fontsize=14.5, fontweight="bold", color="#191919")
ax.set_title("Share of offers that reach a level above the one the job requires, by distance from that level's cutoff", loc="left", fontsize=11, color="#666666", pad=8, x=-.04)
fig.tight_layout(rect=(0, 0, 1, .97))
fig.savefig(ROOT / "reports/main_chart.png")
