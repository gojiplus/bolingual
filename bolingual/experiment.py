from __future__ import annotations

import json
import math
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from .models import CandidateIndex
from .phonetics import coarse_match_key_for_english, coarse_match_key_for_hindi


@dataclass(frozen=True)
class ExperimentConfig:
    top_k: int = 200
    alpha: float = 0.5
    schwa_cost: float = 0.3


DEFAULT_EXPERIMENT = ExperimentConfig()


def rank_of_word(ranking: Iterable[tuple[float, str]], gold: str) -> float:
    for rank, (_, word) in enumerate(ranking, start=1):
        if word == gold:
            return float(rank)
    return math.inf


def metrics_from_ranks(ranks: pd.Series) -> dict[str, float]:
    if ranks.empty or ranks.isna().any() or (ranks < 1).any():
        raise ValueError("Ranks must be positive. Use infinity for missed candidates.")
    finite = ranks.apply(lambda value: 0.0 if value == math.inf else 1.0 / float(value))
    return {
        "top1": float((ranks <= 1).mean()),
        "top5": float((ranks <= 5).mean()),
        "top10": float((ranks <= 10).mean()),
        "mrr": float(finite.mean()),
    }


def summarize_results(results: pd.DataFrame) -> dict[str, Any]:
    if not pd.api.types.is_bool_dtype(results["hard"]):
        raise ValueError("Expected a Boolean hard column")
    overall = {
        "orthographic": metrics_from_ranks(results["orth_rank"]),
        "phonetic_topk": metrics_from_ranks(results["phonetic_rank"]),
        "hybrid_topk": metrics_from_ranks(results["hybrid_rank"]),
    }
    hard = results[results["hard"]].copy()
    hard_summary: dict[str, Any] = {"n": len(hard)}
    if not hard.empty:
        hard_summary.update(
            orthographic=metrics_from_ranks(hard["orth_rank"]),
            phonetic_topk=metrics_from_ranks(hard["phonetic_rank"]),
            hybrid_topk=metrics_from_ranks(hard["hybrid_rank"]),
        )
    return {
        "n": int(len(results)),
        "overall": overall,
        "hard_subset": hard_summary,
    }


def evaluate_benchmark(
    benchmark: pd.DataFrame,
    split: str = "test",
    config: ExperimentConfig = DEFAULT_EXPERIMENT,
) -> pd.DataFrame:
    eval_rows = benchmark[benchmark["split"] == split].copy().reset_index(drop=True)
    if split not in {"dev", "test"} or eval_rows.empty:
        raise ValueError(f"Expected a nonempty dev or test split, got {split!r}")
    index = CandidateIndex.from_words(benchmark["gold"].unique())
    outputs: list[dict[str, object]] = []

    for _, row in eval_rows.iterrows():
        rankings = index.hybrid_ranking(
            hindi_text=str(row["hindi"]),
            top_k=config.top_k,
            alpha=config.alpha,
            schwa_cost=config.schwa_cost,
        )
        orthographic = rankings["orthographic"]
        phonetic = rankings["phonetic"]
        hybrid = rankings["hybrid"]
        outputs.append(
            {
                "hindi": row["hindi"],
                "gold": row["gold"],
                "votes": int(row["votes"]),
                "total_votes": int(row["total_votes"]),
                "q_raw": row["q_raw"],
                "q_coarse": row["q_coarse"],
                "hard": coarse_match_key_for_hindi(str(row["hindi"]))
                != coarse_match_key_for_english(str(row["gold"])),
                "orth_rank": rank_of_word(orthographic, str(row["gold"])),
                "phonetic_rank": rank_of_word(phonetic, str(row["gold"])),
                "hybrid_rank": rank_of_word(hybrid, str(row["gold"])),
                "orth_top5": "|".join(word for _, word in orthographic[:5]),
                "phonetic_top5": "|".join(word for _, word in phonetic[:5]),
                "hybrid_top5": "|".join(word for _, word in hybrid[:5]),
            }
        )
    return pd.DataFrame(outputs)


def select_improvement_examples(results: pd.DataFrame, limit: int = 15) -> pd.DataFrame:
    subset = results[(results["orth_rank"] > 5) & (results["hybrid_rank"] <= 3)].copy()
    subset = subset.sort_values(
        ["hybrid_rank", "orth_rank", "hindi"], ascending=[True, False, True]
    )
    return subset.head(limit).reset_index(drop=True)


def _split(benchmark: pd.DataFrame, results: pd.DataFrame) -> str:
    splits = benchmark.set_index("hindi").loc[results["hindi"], "split"].unique()
    if len(splits) != 1 or splits[0] not in {"dev", "test"}:
        raise ValueError("Results must come from a single dev or test split")
    return str(splits[0])


def _table(metrics: dict[str, Any]) -> list[str]:
    lines = [
        "| Method | Top-1 | Top-5 | Top-10 | MRR |",
        "|---|---:|---:|---:|---:|",
    ]
    for key, label in [
        ("orthographic", "Orthographic"),
        ("phonetic_topk", "Phonetic"),
        ("hybrid_topk", "Hybrid"),
    ]:
        m = metrics[key]
        lines.append(
            f"| {label} | {m['top1']:.1%} | {m['top5']:.1%} | {m['top10']:.1%} | {m['mrr']:.3f} |"
        )
    return lines


def write_markdown_report(
    benchmark: pd.DataFrame,
    results: pd.DataFrame,
    summary: dict[str, Any],
    output_path: str | Path,
    config: ExperimentConfig = DEFAULT_EXPERIMENT,
) -> None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    hard = summary["hard_subset"]
    examples = select_improvement_examples(results, limit=5)
    split = _split(benchmark, results)
    lines = [
        "# Hindi-English sound matching experiment",
        "",
        f"The {split} split contains {len(results):,} queries. Each method searches the same",
        f"{benchmark['gold'].nunique():,} English answers from both splits. The phonetic and",
        f"hybrid methods rerank the first {config.top_k} spelling matches",
        f"(orthographic weight {config.alpha}, schwa cost {config.schwa_cost}).",
        "MRR averages the reciprocal of the answer's rank, with zero for a miss.",
        "",
        *_table(summary["overall"]),
        "",
        f"The spelling keys of the Romanized query and the English answer differ for "
        f"{hard['n']:,} queries.",
    ]
    if hard["n"]:
        lines.extend(["", *_table(hard)])
    if not examples.empty:
        lines.extend(
            [
                "",
                "### Examples where the hybrid rank improves",
                "",
                "| Hindi | Answer | Orthographic rank | Hybrid rank |",
                "|---|---|---:|---:|",
            ]
        )
        for _, row in examples.iterrows():
            lines.append(
                f"| {row['hindi']} | {row['gold']} | "
                f"{int(row['orth_rank'])} | {int(row['hybrid_rank'])} |"
            )
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def save_experiment_outputs(
    benchmark: pd.DataFrame,
    results: pd.DataFrame,
    output_dir: str | Path,
    config: ExperimentConfig = DEFAULT_EXPERIMENT,
) -> dict[str, Any]:
    split = _split(benchmark, results)
    output_dir = Path(output_dir)
    if split == "dev":
        output_dir = output_dir / "dev"
    output_dir.mkdir(parents=True, exist_ok=True)
    summary = summarize_results(results)
    results.to_csv(output_dir / f"{split}_results.csv", index=False)
    select_improvement_examples(results, limit=15).to_csv(
        output_dir / "example_improvements.csv", index=False
    )
    with (output_dir / "metrics_summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, ensure_ascii=False, indent=2)
    with (output_dir / "config.json").open("w", encoding="utf-8") as handle:
        json.dump(
            {
                "split": split,
                "top_k": config.top_k,
                "alpha": config.alpha,
                "schwa_cost": config.schwa_cost,
            },
            handle,
            ensure_ascii=False,
            indent=2,
        )
    write_markdown_report(benchmark, results, summary, output_dir / "report.md", config=config)
    return summary
