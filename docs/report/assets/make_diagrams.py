"""Generate the report's architecture and replay state diagrams."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).resolve().parent
INK = "#1f2937"
MUTED = "#4b5563"
ACCENT = "#0f766e"
BLUE = "#1d4ed8"
GOLD = "#92400e"
RED = "#991b1b"
FILLS = ("#e8f3f1", "#e8eefc", "#fdf3e3", "#fbe9e9", "#f3f4f6")


def box(axis, x, y, width, height, title, lines=(), fill="#ffffff", edge=INK, title_size=10, body_size=8.4):
    patch = FancyBboxPatch(
        (x, y), width, height, boxstyle="round,pad=0.012,rounding_size=0.035",
        linewidth=1.2, edgecolor=edge, facecolor=fill,
    )
    axis.add_patch(patch)
    axis.text(x + width / 2, y + height - 0.035, title, ha="center", va="top",
              fontsize=title_size, weight="bold", color=INK)
    if lines:
        axis.text(x + width / 2, y + height - 0.12, "\n".join(lines), ha="center", va="top",
                  fontsize=body_size, color=MUTED, linespacing=1.35)


def arrow(axis, start, end, color=INK, style="-|>", width=1.2, connection="arc3,rad=0", dashed=False):
    axis.add_patch(FancyArrowPatch(start, end, arrowstyle=style, mutation_scale=11,
                                   linewidth=width, color=color, connectionstyle=connection,
                                   linestyle="--" if dashed else "-"))


def architecture():
    figure, axis = plt.subplots(figsize=(11.6, 6.2))
    axis.set_xlim(0, 1)
    axis.set_ylim(0, 1)
    axis.axis("off")

    # Data plane
    box(axis, 0.02, 0.70, 0.25, 0.22, "Data sources",
        ["NSL-KDD training file", "NSL-KDD test file", "CSV upload (2 MiB / 5,000 rows)"], FILLS[0], ACCENT)
    box(axis, 0.02, 0.40, 0.25, 0.22, "Validation and cleaning",
        ["Header and row checks", "41-feature schema", "finite, nonnegative values"], FILLS[0], ACCENT)
    box(axis, 0.02, 0.10, 0.25, 0.22, "Feature transformation",
        ["One-hot: protocol, service, flag", "StandardScaler: 38 numeric", "fit on training rows only"], FILLS[0], ACCENT)

    # Inference plane
    box(axis, 0.37, 0.52, 0.25, 0.36, "Two-model cascade",
        ["Binary XGBoost gate", "Normal vs Attack", "", "Five-class XGBoost", "Normal, DoS, Probe, R2L, U2R",
         "both fitted on 41 features"], FILLS[1], BLUE)
    box(axis, 0.37, 0.12, 0.25, 0.26, "Decision and alert rules",
        ["binary decision gates the alert", "category limited to attack classes", "raw category score retained",
         "severity from category"], FILLS[1], BLUE)

    # Serving plane
    box(axis, 0.70, 0.68, 0.27, 0.22, "SQLite store",
        ["predictions · alerts", "alert_context (record + scores)", "schema_meta · indexes"], FILLS[2], GOLD)
    box(axis, 0.70, 0.39, 0.27, 0.22, "FastAPI service",
        ["REST endpoints · health", "security headers · rate limit", "CSV validation · export"], FILLS[2], GOLD)
    box(axis, 0.70, 0.10, 0.27, 0.22, "Dashboard",
        ["Overview · Alerts · CSV upload", "Model performance · About", "Chart.js · responsive themes"], FILLS[2], GOLD)

    # Data-plane flow
    arrow(axis, (0.145, 0.70), (0.145, 0.62), color=ACCENT)
    arrow(axis, (0.145, 0.40), (0.145, 0.32), color=ACCENT)
    # Split the transformed features toward both model purposes.
    axis.plot([0.27, 0.32], [0.21, 0.21], color=ACCENT, linewidth=1.2)
    axis.plot([0.32, 0.32], [0.21, 0.70], color=ACCENT, linewidth=1.2)
    arrow(axis, (0.32, 0.70), (0.37, 0.70), color=ACCENT)

    # Inference flow
    arrow(axis, (0.495, 0.52), (0.495, 0.38), color=BLUE)
    # Persist the decision in the serving plane.
    axis.plot([0.62, 0.66], [0.25, 0.25], color=GOLD, linewidth=1.2)
    axis.plot([0.66, 0.66], [0.25, 0.74], color=GOLD, linewidth=1.2)
    arrow(axis, (0.66, 0.74), (0.70, 0.74), color=GOLD)
    axis.text(0.665, 0.50, "persist predictions and alerts", rotation=90, va="center", ha="left",
              fontsize=7.6, color=MUTED)

    # Serving flow
    arrow(axis, (0.835, 0.68), (0.835, 0.61), color=GOLD)
    arrow(axis, (0.835, 0.39), (0.835, 0.32), color=GOLD)

    axis.text(0.145, 0.965, "DATA PLANE", ha="center", fontsize=9, weight="bold", color=ACCENT)
    axis.text(0.495, 0.965, "INFERENCE PLANE", ha="center", fontsize=9, weight="bold", color=BLUE)
    axis.text(0.835, 0.965, "SERVING PLANE", ha="center", fontsize=9, weight="bold", color=GOLD)
    figure.tight_layout()
    figure.savefig(OUT / "architecture.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(figure)


def state_machine():
    figure, axis = plt.subplots(figsize=(8.8, 5.4))
    axis.set_xlim(0, 1)
    axis.set_ylim(0, 1)
    axis.axis("off")

    positions = {
        "Idle": (0.05, 0.55, 0.14, 0.13),
        "Running": (0.31, 0.55, 0.16, 0.13),
        "Paused": (0.31, 0.29, 0.16, 0.13),
        "Completed": (0.62, 0.72, 0.18, 0.13),
        "Stopped": (0.62, 0.38, 0.18, 0.13),
        "Error": (0.31, 0.05, 0.18, 0.13),
    }
    fills = {"Idle": FILLS[4], "Running": FILLS[0], "Paused": FILLS[1],
             "Completed": FILLS[2], "Stopped": FILLS[3], "Error": FILLS[3]}
    edges = {"Idle": ACCENT, "Running": ACCENT, "Paused": BLUE,
             "Completed": GOLD, "Stopped": RED, "Error": RED}
    for name, (x, y, w, h) in positions.items():
        box(axis, x, y, w, h, name, (), fills[name], edges[name], title_size=13)

    # Initial state
    axis.plot([0.01, 0.05], [0.615, 0.615], color=INK, linewidth=1.2)
    axis.text(0.01, 0.645, "initial", fontsize=8, color=MUTED)

    arrow(axis, (0.19, 0.615), (0.31, 0.615), color=ACCENT)
    axis.text(0.25, 0.665, "start(count,\nspeed)", ha="center", va="bottom", fontsize=7.6, color=MUTED,
              linespacing=1.2)

    arrow(axis, (0.39, 0.55), (0.39, 0.42), color=BLUE)
    axis.text(0.405, 0.485, "pause()", ha="left", fontsize=8.2, color=MUTED)

    arrow(axis, (0.46, 0.42), (0.46, 0.55), color=ACCENT)
    axis.text(0.475, 0.485, "start() → resume", ha="left", fontsize=8.0, color=MUTED)

    arrow(axis, (0.47, 0.66), (0.62, 0.785), color=GOLD)
    axis.text(0.535, 0.755, "last row written", ha="left", fontsize=8.0, color=MUTED)

    arrow(axis, (0.47, 0.60), (0.62, 0.455), color=RED)
    axis.text(0.545, 0.565, "stop()", ha="left", fontsize=8.2, color=MUTED)

    arrow(axis, (0.47, 0.33), (0.62, 0.405), color=RED)
    axis.text(0.545, 0.365, "stop()", ha="left", fontsize=8.2, color=MUTED)

    # Failure path leaves the running loop and lands below the paused state.
    axis.plot([0.31, 0.26], [0.585, 0.585], color=RED, linewidth=1.1, linestyle="--")
    axis.plot([0.26, 0.26], [0.585, 0.115], color=RED, linewidth=1.1, linestyle="--")
    arrow(axis, (0.26, 0.115), (0.31, 0.115), color=RED, dashed=True)
    axis.text(0.275, 0.37, "inference / write failure", rotation=90, va="center", ha="left",
              fontsize=7.6, color=MUTED)

    # Reset is a documented transition from every terminal state; listing it avoids crossing arrows.
    axis.text(0.05, 0.08, "reset():  Completed → Idle\nStopped → Idle\nError → Idle",
              ha="left", va="bottom", fontsize=8.2, color=MUTED, linespacing=1.5)

    axis.text(0.5, 0.965, "Replay / ingestion controller state machine", ha="center",
              fontsize=13, weight="bold", color=INK)
    figure.tight_layout()
    figure.savefig(OUT / "state_machine.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(figure)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    architecture()
    state_machine()
    print("Wrote report diagrams to", OUT)
