import json
import math
from pathlib import Path

import pandas as pd
import pytest

from bolingual.experiment import (
    ExperimentConfig,
    evaluate_benchmark,
    metrics_from_ranks,
    save_experiment_outputs,
    summarize_results,
    write_markdown_report,
)
from bolingual.models import CandidateIndex
from bolingual.phonetics import coarse_match_key_for_english, coarse_match_key_for_hindi

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def benchmark() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data/processed/benchmark.csv", keep_default_na=False)


def test_comparison_matches_saved_ranks_and_labels(tmp_path: Path) -> None:
    data = benchmark()
    results = pd.read_csv(RESULTS / "test_results.csv", keep_default_na=False)
    test = data[data["split"] == "test"].reset_index(drop=True)
    pd.testing.assert_frame_equal(results[test.columns.drop("split")], test.drop(columns="split"))
    mismatch = results["hindi"].map(coarse_match_key_for_hindi) != results["gold"].map(
        coarse_match_key_for_english
    )
    assert mismatch.equals(results["hard"])
    assert len(results) == 740
    assert mismatch.sum() == 639
    hard = results.loc[mismatch, ["orth_rank", "phonetic_rank", "hybrid_rank"]]
    assert (hard == 1).sum().tolist() == [299, 380, 426]
    assert (hard <= 5).sum().tolist() == [418, 490, 507]

    summary = summarize_results(results)
    saved = json.loads((RESULTS / "metrics_summary.json").read_text())
    for group in ["overall", "hard_subset"]:
        for method in ["orthographic", "phonetic_topk", "hybrid_topk"]:
            assert summary[group][method] == pytest.approx(saved[group][method])
    assert saved["hard_subset"]["n"] == 639
    assert saved["n"] == 740

    config = json.loads((RESULTS / "config.json").read_text())
    assert config.pop("split") == "test"
    report = tmp_path / "report.md"
    write_markdown_report(data, results, summary, report, ExperimentConfig(**config))
    assert report.read_text() == (RESULTS / "report.md").read_text()
    readme = (ROOT / "README.md").read_text()
    assert (
        readme.split("<!-- comparison-start -->\n")[1].split("<!-- comparison-end -->")[0]
        == report.read_text().split("\n\n", 1)[1]
    )


def test_dev_outputs_and_text_labels(tmp_path: Path) -> None:
    data = benchmark().groupby(["split", "hard"]).head(2).astype(str)
    dev = evaluate_benchmark(data, split="dev")
    assert dev["hard"].tolist() == [False, False, True, True]
    save_experiment_outputs(data, dev, tmp_path)
    assert (tmp_path / "dev/dev_results.csv").exists()
    assert "dev split" in (tmp_path / "dev/report.md").read_text()
    assert not (tmp_path / "test_results.csv").exists()
    with pytest.raises(ValueError):
        evaluate_benchmark(data, split="typo")


def test_no_hard_examples_and_missing_ranks(tmp_path: Path) -> None:
    data = benchmark().query("split == 'test' and not hard").head(1)
    results = evaluate_benchmark(data)
    summary = save_experiment_outputs(data, results, tmp_path)
    assert summary["hard_subset"] == {"n": 0}
    json.dumps(summary, allow_nan=False)
    with pytest.raises(ValueError):
        metrics_from_ranks(pd.Series([1.0, math.nan]))


def test_empty_romanization_is_a_miss() -> None:
    ranking = CandidateIndex.from_words(["cat", "dog"]).hybrid_ranking("1")
    assert all(not words for words in ranking.values())


def test_sweep_uses_development_queries_only() -> None:
    sweep = pd.read_csv(RESULTS / "config_sweep.csv")
    assert set(sweep["split"]) == {"dev"}
    assert set(sweep["n"]) == {len(benchmark().query("split == 'dev'"))}
    config = json.loads((RESULTS / "config.json").read_text())
    best = sweep.sort_values(["top1", "mrr"], ascending=False).iloc[0]
    assert (best["top_k"], best["alpha"]) == (config["top_k"], config["alpha"])
