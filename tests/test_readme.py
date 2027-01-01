from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_readme_contains_the_current_results() -> None:
    summary = (ROOT / "results" / "summary.md").read_text()

    assert summary in (ROOT / "README.md").read_text()
