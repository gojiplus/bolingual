# bolingual

[![PyPI](https://img.shields.io/pypi/v/bolingual.svg)](https://pypi.org/project/bolingual/)
[![Python](https://img.shields.io/pypi/pyversions/bolingual.svg)](https://pypi.org/project/bolingual/)
[![CI](https://github.com/gojiplus/bolingual/actions/workflows/ci.yml/badge.svg)](https://github.com/gojiplus/bolingual/actions/workflows/ci.yml)
[![Documentation](https://img.shields.io/badge/docs-GitHub%20Pages-blue)](https://gojiplus.github.io/bolingual)

Reproducible Hindi-English sound-matching benchmark and retrieval baselines.

<!-- docs-intro-start -->
Find English words that sound similar to Hindi words written in Devanagari. The package includes:
- A curated benchmark of 2,959 Hindi-English pairs from Xlit-Crowd
- Three retrieval methods: orthographic, phonetic, and hybrid
- CLI tools and Python API for evaluation and querying
<!-- docs-intro-end -->

## Installation

```bash
pip install bolingual
```

Or with [uv](https://docs.astral.sh/uv/):

```bash
uv add bolingual
```

### Streamlit App

To use the interactive web app:

```bash
pip install bolingual[app]
```

Then run:

```bash
bolingual-app
```

Or directly with streamlit:

```bash
streamlit run bolingual/app.py
```

## Method Comparison

<!-- comparison-start -->
The test split contains 740 queries. Each method searches the same
2,673 English answers from both splits. The phonetic and
hybrid methods rerank the first 200 spelling matches
(orthographic weight 0.5, schwa cost 0.3).
MRR averages the reciprocal of the answer's rank, with zero for a miss.

| Method | Top-1 | Top-5 | Top-10 | MRR |
|---|---:|---:|---:|---:|
| Orthographic | 53.1% | 70.1% | 74.3% | 0.609 |
| Phonetic | 61.9% | 79.1% | 82.3% | 0.694 |
| Hybrid | 70.3% | 82.0% | 84.2% | 0.757 |

The spelling keys of the Romanized query and the English answer differ for 639 queries.

| Method | Top-1 | Top-5 | Top-10 | MRR |
|---|---:|---:|---:|---:|
| Orthographic | 46.8% | 65.4% | 70.3% | 0.552 |
| Phonetic | 59.5% | 76.7% | 80.0% | 0.669 |
| Hybrid | 66.7% | 79.3% | 81.8% | 0.725 |

### Examples where the hybrid rank improves

| Hindi | Answer | Orthographic rank | Hybrid rank |
|---|---|---:|---:|
| सर्किट्स | circuits | 164 | 1 |
| कैम | came | 126 | 1 |
| न्यू | new | 122 | 1 |
| थैचर | thatcher | 116 | 1 |
| डेटन | dayton | 104 | 1 |
<!-- comparison-end -->

This is a closed-vocabulary retrieval benchmark. The [development sweep](results/config_sweep.csv)
compares five settings on 2,219 queries. The [earlier sweep](results/test_config_sweep.csv)
also compared settings on the test set, so the scores above are descriptive.
An input with no Romanizable letters counts as a miss. This includes one test query, the digit `1`.

## Quick Start

<!-- quickstart-start -->

```python
from importlib.resources import files

import pandas as pd

from bolingual import CandidateIndex

with files("bolingual.data").joinpath("benchmark.csv").open("rb") as stream:
    benchmark = pd.read_csv(stream, keep_default_na=False)
index = CandidateIndex.from_words(benchmark["gold"].unique())

# Query with Hindi word
rankings = index.hybrid_ranking("वॉटसन", top_k=200)
for score, word in rankings["hybrid"][:5]:
    print(f"{word}: {score:.3f}")
```

## CLI Usage

The query and experiment commands use the packaged benchmark by default.
From the repository root you can also rebuild the benchmark from the raw file.

Build benchmark:
```bash
bolingual-build-benchmark --raw data/raw/crowd_transliterations.hi-en.txt --output benchmark.csv
```

Run experiments:
```bash
bolingual-run-experiment --benchmark benchmark.csv --output-dir results/
```

Query interactively:
```bash
bolingual-query --hindi "वॉटसन" --show 10
```

<!-- quickstart-end -->

## How It Works

1. **Orthographic**: Romanize Hindi → normalize to coarse keys → rank with Jaro-Winkler similarity
2. **Phonetic**: Rerank orthographic shortlist using weighted edit distance over Hindi pronunciation variants and CMUdict pronunciations
3. **Hybrid**: Combine orthographic and phonetic scores (α=0.5 weighting)

Key features:
- Hindi schwa deletion handling (multiple pronunciation variants)
- Phonetic similarity groups for soft consonant/vowel matching
- CMUdict-backed English pronunciations

## Benchmark Details

- **Source**: [Xlit-Crowd](https://github.com/anoopkunchukuttan/crowd-indic-transliteration-data) ([Khapra et al., 2014](https://aclanthology.org/L14-1713/))
- **Size**: 2,959 items (2,219 dev / 740 test)
- **Vocabulary**: 2,673 unique English words
- **Construction**: For each Hindi input, take the most frequent cleaned Roman spelling.
  Break ties alphabetically and keep the pair when that spelling is in CMUdict.
  A hit means recovering this spelling. Other plausible spellings receive no credit.

## Development

```bash
git clone https://github.com/gojiplus/bolingual
cd bolingual
uv sync --all-extras
uv run pytest
uv run ruff check bolingual tests scripts
uv run bash scripts/reproduce.sh
```

## License

The software uses the MIT license. Mitesh Khapra's Xlit-Crowd corpus and the
benchmark derived from it use [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
