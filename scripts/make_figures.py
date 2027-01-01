"""Generate every figure in figures/."""

from pathlib import Path

from qrs.data import load_record
from qrs.plots import plot_annotated_segment

FIGURES_DIR = Path("figures")


def main() -> None:
    FIGURES_DIR.mkdir(exist_ok=True)
    figure = plot_annotated_segment(load_record("100"), start_s=0, duration_s=10)
    figure.savefig(FIGURES_DIR / "record_100_annotations.png", dpi=150)


if __name__ == "__main__":
    main()
