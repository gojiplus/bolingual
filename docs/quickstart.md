# Quickstart

## Installation

```bash
pip install bolingual
```

Or with uv:

```bash
uv add bolingual
```

## Basic Usage

```{include} ../README.md
:start-after: <!-- quickstart-start -->
:end-before: <!-- quickstart-end -->
```

## Running Experiments in Python

```python
from bolingual import evaluate_benchmark, summarize_results

results = evaluate_benchmark(benchmark, split="test")
print(summarize_results(results))
```

Use `split="dev"` for tuning. The CLI writes development outputs under
`results/dev/` and test outputs under `results/` by default.
