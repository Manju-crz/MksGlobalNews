import json
import os
from collections import deque

from util.llmUtil.similarityCheckerUtil import compare_texts_batch
from util.configUtil import ConfigUtil

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUMPS_FOLDER = os.path.join(PROJECT_ROOT, "Dumps_MaithiliNews")


def _resolve_dump_file(filename: str) -> str:
    if (
        not filename
        or os.path.basename(filename) != filename
        or filename in (".", "..")
        or not filename.lower().endswith(".json")
    ):
        raise ValueError("Filename must be a plain .json filename")
    return os.path.join(DUMPS_FOLDER, filename)


def _read_headlines(headlines_file: str) -> list[dict[str, str]]:
    input_path = _resolve_dump_file(headlines_file)
    with open(input_path, "r", encoding="utf-8") as input_file:
        headlines = json.load(input_file)

    if not isinstance(headlines, list):
        raise ValueError(f"Expected a list of headline records in {input_path}")

    for index, record in enumerate(headlines):
        if (
            not isinstance(record, dict)
            or not isinstance(record.get("headline"), str)
            or not record["headline"].strip()
            or not isinstance(record.get("source"), str)
            or not record["source"].strip()
        ):
            raise ValueError(
                f"Invalid headline record at index {index} in {input_path}"
            )
    return headlines


def _build_groups(
    headlines: list[dict[str, str]],
    similarity_pairs: list[tuple[int, int, float]],
    similarity_threshold: float,
) -> dict[str, dict[str, list[str]]]:
    connections = [set() for _ in headlines]
    for first_index, second_index, score in similarity_pairs:
        if score >= similarity_threshold:
            connections[first_index].add(second_index)
            connections[second_index].add(first_index)

    groups = {}
    visited = set()
    group_number = 1

    for start_index in range(len(headlines)):
        if start_index in visited:
            continue

        component = []
        pending = deque([start_index])
        visited.add(start_index)
        while pending:
            current_index = pending.popleft()
            component.append(current_index)
            for neighbor in sorted(connections[current_index]):
                if neighbor not in visited:
                    visited.add(neighbor)
                    pending.append(neighbor)

        component.sort()
        group_headlines = [headlines[index]["headline"] for index in component]
        group_sources = list(
            dict.fromkeys(headlines[index]["source"] for index in component)
        )
        groups[str(group_number)] = {
            "headlines": group_headlines,
            "sources": group_sources,
        }
        group_number += 1

    return groups


def segregate_headlines(
    headlines_file: str,
    segregated_headlines_file: str,
) -> dict[str, dict[str, list[str]]]:
    """Group headlines using the threshold configured in Config.json."""
    similarity_threshold = (
        ConfigUtil.get_minimum_headline_similarity_percent()
    )
    print(
        "Grouping headlines with minimum similarity "
        f"{similarity_threshold:.1f}%."
    )

    headline_records = _read_headlines(headlines_file)
    if len(headline_records) > 1:
        similarity_pairs = compare_texts_batch(
            [record["headline"] for record in headline_records]
        )
    else:
        similarity_pairs = []

    groups = _build_groups(
        headline_records,
        similarity_pairs,
        float(similarity_threshold),
    )
    output_path = _resolve_dump_file(segregated_headlines_file)
    os.makedirs(DUMPS_FOLDER, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as output_file:
        json.dump(groups, output_file, indent=2, ensure_ascii=False)
        output_file.write("\n")

    print(f"Saved {len(groups)} headline groups to {output_path}.")
    return groups
