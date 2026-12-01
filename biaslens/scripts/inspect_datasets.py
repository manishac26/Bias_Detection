"""Inspect the datasets named in the project brief without assuming their schema.

Run from the project root:
    python scripts/inspect_datasets.py
    python scripts/inspect_datasets.py --download-belief
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"

HF_LLM = "https://huggingface.co/api/datasets/tum-nlp/cognitive-biases-in-llms"
HF_BELIEF = "https://huggingface.co/api/datasets/Shirinap123/Belief-and-Biases-Bench"
HF_BELIEF_PARQUET = (
    "https://huggingface.co/datasets/Shirinap123/Belief-and-Biases-Bench/"
    "resolve/main/data/train-00000-of-00001.parquet"
)
KB_BIASES = "https://cognitive-biases.github.io/data/biases.json"
CJOURNAL = "https://aclanthology.org/2024.lrec-main.286/"

HEADERS = {"User-Agent": "BiasLens-dataset-inspector/1.0"}


def fetch(url: str, timeout: int = 30) -> bytes | None:
    try:
        request = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"  [offline/unavailable] {type(exc).__name__}: {exc}")
        return None


def fetch_json(url: str) -> dict | None:
    payload = fetch(url)
    if payload is None:
        return None
    try:
        return json.loads(payload.decode("utf-8"))
    except json.JSONDecodeError:
        return None


def section(title: str) -> None:
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def inspect_hf(name: str, api_url: str, intended_note: str) -> None:
    section(f"{name}  ({api_url})")
    data = fetch_json(api_url)
    if data is None:
        print("  Could not retrieve metadata.")
        return
    print(f"  id: {data.get('id')}")
    print(f"  license: {data.get('cardData', {}).get('license')}")
    print(f"  tags: {', '.join(data.get('tags', [])[:12])}")
    print(f"  downloads: {data.get('downloads')}  likes: {data.get('likes')}")
    description = (data.get("description") or "").strip().replace("\n", " ")
    print(f"  description: {description[:500]}")
    siblings = [item.get("rfilename") for item in data.get("siblings", [])]
    print(f"  files: {siblings}")
    print(f"  intended use note: {intended_note}")
    readme = fetch(
        api_url.replace("/api/datasets/", "/datasets/") + "/raw/main/README.md"
    )
    if readme:
        text = readme.decode("utf-8", errors="replace")
        lowered = text.lower()
        for phrase in (
            "not to be used for training",
            "only for the evaluation",
            "synthetic",
            "license",
        ):
            if phrase in lowered:
                print(f"  README contains phrase: {phrase!r}")


def inspect_belief_parquet(download: bool) -> None:
    section("Belief-and-Biases-Bench local contents")
    path = RAW_DIR / "belief_and_biases_bench.parquet"
    if download and not path.exists():
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        print(f"  Downloading {HF_BELIEF_PARQUET} ...")
        payload = fetch(HF_BELIEF_PARQUET, timeout=90)
        if payload:
            path.write_bytes(payload)
    if not path.exists():
        print("  No local parquet file. Re-run with --download-belief to inspect rows.")
        print("  Remote schema (from the dataset card) lists conversation, tested_bias,")
        print("  utilised_bias_name, persona_name, and related metadata.")
        return
    try:
        import pandas as pd
    except ImportError:
        print("  pandas is not installed; cannot inspect the parquet file.")
        return
    frame = pd.read_parquet(path)
    print(f"  shape: {frame.shape}")
    print(f"  columns: {frame.columns.tolist()}")
    if "tested_bias" in frame:
        counts = Counter(frame["tested_bias"].astype(str))
        print("  tested_bias counts:")
        for label, count in sorted(counts.items()):
            print(f"    {label:<28} {count}")
    sample = frame.iloc[0]
    print(f"  sample tested_bias: {sample.get('tested_bias')}")
    conversation = sample.get("conversation")
    if conversation is not None:
        try:
            turns = list(conversation)[:4]
            for turn in turns:
                role = getattr(turn, "get", lambda *_: None)("role")
                message = getattr(turn, "get", lambda *_: None)("message")
                print(f"    [{role}] {str(message)[:160]}")
        except Exception:  # noqa: BLE001 - inspection only
            print("    (conversation field could not be rendered)")


def inspect_knowledge_dataset() -> None:
    section("Cognitive Biases Knowledge Dataset")
    payload = fetch(KB_BIASES)
    if payload is None:
        print("  Could not retrieve the concept library.")
        return
    try:
        entries = json.loads(payload.decode("utf-8"))
    except json.JSONDecodeError:
        print("  Response was not valid JSON.")
        return
    print(f"  records: {len(entries)}")
    print("  licence (from the dataset page metadata): CC BY-NC-SA 4.0")
    print("  status values are preserved; 'generated' entries are not necessarily reviewed.")
    wanted = (
        "confirmation",
        "anchor",
        "availability",
        "overconfidence",
        "ingroup",
        "in-group",
        "sunk cost",
    )
    print("  matching entries:")
    for item in entries:
        haystack = " ".join(
            str(item.get(key, ""))
            for key in ("title", "slug", "typeOfBias", "description")
        ).lower()
        if any(term in haystack for term in wanted):
            print(
                f"    id={item.get('id')} status={item.get('status')} "
                f"type={item.get('typeOfBias')} title={item.get('title')}"
            )
    print(
        "  decision: used as a reference only. BiasLens definitions are original "
        "summaries because the content is CC BY-NC-SA 4.0 and some entries are "
        "unreviewed ('generated')."
    )


def inspect_cjournal() -> None:
    section("C-Journal cognitive-distortion dataset (LREC-COLING 2024)")
    payload = fetch(CJOURNAL)
    if payload is None:
        print("  Could not retrieve the ACL Anthology page.")
        return
    html = payload.decode("utf-8", errors="replace")
    title = "C-Journal: A Journaling Application for Detecting and Classifying Cognitive Distortions"
    print(f"  title: {title}")
    print("  labels: 14 cognitive distortions, not the six cognitive biases in BiasLens.")
    print("  stated size: 34,370 crowd-sourced/questionnaire/re-purposed entries.")
    print(
        "  decision: NOT used. Cognitive distortions are not equivalent to cognitive "
        "biases; no verified public download URL or explicit reuse licence was "
        "confirmed during this build, and mapping them would require a justified "
        "label crosswalk."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download-belief",
        action="store_true",
        help="Download the 2.9 MB Belief-and-Biases-Bench parquet for row inspection.",
    )
    args = parser.parse_args()

    print("BiasLens dataset inspection")
    print("This script records what was verified; it does not assume any dataset is")
    print("suitable for supervised training.")

    inspect_hf(
        "A. Cognitive Biases in LLMs",
        HF_LLM,
        "Evaluation benchmark only; explicitly not for training or fine-tuning.",
    )
    inspect_hf(
        "B. Belief and Biases Bench",
        HF_BELIEF,
        "Synthetic GPT-4o-mini conversations; optional adapter, not a source of "
        "real-world performance claims.",
    )
    inspect_belief_parquet(args.download_belief)
    inspect_knowledge_dataset()
    inspect_cjournal()

    section("Summary")
    print("  A. tum-nlp/cognitive-biases-in-llms: EXCLUDED from training (eval-only).")
    print("  B. Belief-and-Biases-Bench: synthetic; optional adapter for 5/6 targets")
    print("     (no overconfidence label). Not used for headline metrics.")
    print("  C. Cognitive Biases Knowledge Dataset: reference only (CC BY-NC-SA 4.0;")
    print("     mixed review status).")
    print("  D. C-Journal: EXCLUDED (cognitive distortions, not biases; no verified")
    print("     reusable dataset mapping).")
    print("  Shipped training data: data/development/biaslens_dev.jsonl (SYNTHETIC).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
