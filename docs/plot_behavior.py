"""Erzeugt die Verhaltens-Grafiken fuer die README (docs/behavior_light.png, _dark.png).

Nutzt dieselben Szenarien und dasselbe Modell wie Tests und FMU, die Grafik zeigt also
immer den tatsaechlichen Stand. Nur fuer die Doku, daher nicht in requirements.txt:

    pip install matplotlib
    python docs/plot_behavior.py
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

DOCS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DOCS_DIR.parent / "src"))

from scenarios import SCENARIOS, simulate  # noqa: E402
from spring_mass_damper import SpringMassDamper  # noqa: E402

THEMES = {
    "light": {
        "surface": "#fcfcfb",
        "ink": "#0b0b0b",
        "ink2": "#52514e",
        "grid": "#e4e3df",
        "output": "#2a78d6",
        "input": "#52514e",
    },
    "dark": {
        "surface": "#1a1a19",
        "ink": "#f0efec",
        "ink2": "#c3c2b7",
        "grid": "#383835",
        "output": "#3987e5",
        "input": "#c3c2b7",
    },
}
TITLES = {"step": "Sprung: F = 1 N ab t = 1 s", "sine": "Sinus: F = 2 N · sin(2π · 0,5 Hz · t)"}


def draw(theme_name: str) -> None:
    theme = THEMES[theme_name]
    reference = SpringMassDamper()
    x_static = 1.0 / reference.k

    fig, axes = plt.subplots(
        2, 2, figsize=(10, 5.6), sharex=True, gridspec_kw={"height_ratios": [1, 2]}
    )
    fig.patch.set_facecolor(theme["surface"])

    for col, scenario in enumerate(SCENARIOS):
        rows = simulate(scenario)
        t = [r[0] for r in rows]
        force = [r[1] for r in rows]
        pos = [r[2] for r in rows]

        ax_in, ax_out = axes[0][col], axes[1][col]
        ax_in.plot(t, force, color=theme["input"], linewidth=1.8, drawstyle="steps-post")
        ax_out.plot(t, pos, color=theme["output"], linewidth=1.8)
        ax_in.set_title(TITLES[scenario], color=theme["ink"], fontsize=11, loc="left", pad=8)

        if scenario == "step":
            ax_out.axhline(x_static, color=theme["ink2"], linewidth=1, linestyle=(0, (4, 3)))
            # Label im freien Bereich vor dem Sprung, damit es die Kurve nicht schneidet.
            ax_out.annotate(
                f"x = F/k\n{x_static:.2f} m".replace(".", ","),
                xy=(0.1, x_static),
                xytext=(0, 4),
                textcoords="offset points",
                ha="left",
                va="bottom",
                color=theme["ink2"],
                fontsize=9,
            )

        for ax in (ax_in, ax_out):
            ax.set_facecolor(theme["surface"])
            ax.grid(True, color=theme["grid"], linewidth=0.8)
            ax.set_axisbelow(True)
            ax.tick_params(colors=theme["ink2"], labelsize=9, length=0)
            for side in ("top", "right", "left", "bottom"):
                ax.spines[side].set_visible(False)
        ax_out.set_xlabel("Zeit t [s]", color=theme["ink2"], fontsize=10)

    axes[0][0].set_ylabel("Eingang F [N]", color=theme["ink2"], fontsize=10)
    axes[1][0].set_ylabel("Ausgang x [m]", color=theme["ink2"], fontsize=10)
    fig.tight_layout()
    fig.savefig(DOCS_DIR / f"behavior_{theme_name}.png", dpi=150, facecolor=theme["surface"])
    plt.close(fig)


if __name__ == "__main__":
    for name in THEMES:
        draw(name)
    print("Grafiken geschrieben in", DOCS_DIR)
