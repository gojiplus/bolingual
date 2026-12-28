"""Keep the benchmark tables and examples in sync with the saved test report."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- comparison-start -->"
END = "<!-- comparison-end -->"


def main() -> None:
    path = ROOT / "README.md"
    readme = path.read_text(encoding="utf-8")
    output = ROOT / "results"
    if json.loads((output / "config.json").read_text())["split"] != "test":
        raise ValueError("The README requires the test report")
    report = (output / "report.md").read_text(encoding="utf-8").split("\n\n", 1)[1]
    before, rest = readme.split(START)
    _, after = rest.split(END)
    path.write_text(f"{before}{START}\n{report}{END}{after}", encoding="utf-8")


if __name__ == "__main__":
    main()
