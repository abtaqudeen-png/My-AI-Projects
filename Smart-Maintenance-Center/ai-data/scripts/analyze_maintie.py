
import json
import re
import statistics
from collections import Counter
from pathlib import Path


# ============================================================
# 1. Configuration
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "ai-data"
    / "processed"
    / "maintie_gold.json"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "ai-data"
    / "documentation"
    / "maintie_analysis.md"
)

RARE_ENTITY_THRESHOLD = 5
TOP_SURFACE_FORMS = 20


# ============================================================
# 2. Load dataset
# ============================================================

def load_dataset(file_path: Path) -> list:

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {file_path}"
        )

    try:
        with file_path.open("r", encoding="utf-8") as file:
            records = json.load(file)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON: {error}"
        ) from error

    if not isinstance(records, list) or not records:
        raise ValueError(
            "Dataset must be a non-empty list."
        )

    return records


# ============================================================
# 3. Validate records
# ============================================================

def validate_records(records: list) -> None:

    record_ids = set()

    for index, record in enumerate(records, start=1):

        if not isinstance(record, dict):
            raise ValueError(
                f"Record {index} must be a dictionary."
            )

        required = {
            "record_id",
            "text",
            "tokens",
            "entities",
            "relations",
        }

        missing = required - record.keys()

        if missing:
            raise ValueError(
                f"Record {index} missing fields: {sorted(missing)}"
            )

        record_id = record["record_id"]

        if not isinstance(record_id, str) or not record_id:
            raise ValueError(
                f"Record {index} has invalid record_id."
            )

        if record_id in record_ids:
            raise ValueError(
                f"Duplicate record ID: {record_id}"
            )

        record_ids.add(record_id)

        if not isinstance(record["text"], str):
            raise ValueError(
                f"{record_id}: text must be a string."
            )

        if not isinstance(record["tokens"], list):
            raise ValueError(
                f"{record_id}: tokens must be a list."
            )

        if not all(
            isinstance(token, str)
            for token in record["tokens"]
        ):
            raise ValueError(
                f"{record_id}: invalid token."
            )

        if not isinstance(record["entities"], list):
            raise ValueError(
                f"{record_id}: entities must be a list."
            )

        if not isinstance(record["relations"], list):
            raise ValueError(
                f"{record_id}: relations must be a list."
            )

        for entity_index, entity in enumerate(record["entities"]):

            if not isinstance(entity, dict):
                raise ValueError(
                    f"{record_id}: invalid entity {entity_index}."
                )

            if not isinstance(entity.get("text"), str):
                raise ValueError(
                    f"{record_id}: invalid entity text."
                )

            if not isinstance(entity.get("type"), str):
                raise ValueError(
                    f"{record_id}: invalid entity type."
                )

            if not entity["type"]:
                raise ValueError(
                    f"{record_id}: empty entity type."
                )

            start = entity.get("start")
            end = entity.get("end")

            if (
                not isinstance(start, int)
                or isinstance(start, bool)
                or not isinstance(end, int)
                or isinstance(end, bool)
                or not (0 <= start < end <= len(record["tokens"]))
            ):
                raise ValueError(
                    f"{record_id}: invalid entity boundaries."
                )

        for relation_index, relation in enumerate(record["relations"]):

            if not isinstance(relation, dict):
                raise ValueError(
                    f"{record_id}: invalid relation {relation_index}."
                )

            head = relation.get("head")
            tail = relation.get("tail")

            if (
                not isinstance(head, int)
                or isinstance(head, bool)
                or not isinstance(tail, int)
                or isinstance(tail, bool)
                or not (
                    0 <= head < len(record["entities"])
                    and 0 <= tail < len(record["entities"])
                )
            ):
                raise ValueError(
                    f"{record_id}: invalid relation references."
                )

            if not isinstance(relation.get("type"), str) or not relation["type"]:
                raise ValueError(
                    f"{record_id}: invalid relation type."
                )


# ============================================================
# 4. Statistical analysis
# ============================================================

def analyze_dataset(records: list) -> dict:

    entity_types = Counter()
    relation_types = Counter()
    surface_forms = Counter()

    token_lengths = []
    text_lengths = []

    records_with_entities = 0
    records_without_entities = 0

    records_with_relations = 0
    records_without_relations = 0

    total_entities = 0
    total_relations = 0

    for record in records:

        tokens = record["tokens"]
        entities = record["entities"]
        relations = record["relations"]

        token_lengths.append(len(tokens))
        text_lengths.append(len(record["text"]))

        if entities:
            records_with_entities += 1
        else:
            records_without_entities += 1

        if relations:
            records_with_relations += 1
        else:
            records_without_relations += 1

        for entity in entities:

            entity_types[entity["type"]] += 1

            normalized_text = re.sub(
                r"\s+",
                " ",
                entity["text"].strip().casefold()
            )

            if normalized_text:
                surface_forms[normalized_text] += 1

        for relation in relations:
            relation_types[relation["type"]] += 1

        total_entities += len(entities)
        total_relations += len(relations)

    rare_entity_types = {
        entity_type: count
        for entity_type, count in entity_types.items()
        if count < RARE_ENTITY_THRESHOLD
    }

    return {
        "total_records": len(records),
        "total_entities": total_entities,
        "total_relations": total_relations,

        "records_with_entities": records_with_entities,
        "records_without_entities": records_without_entities,

        "records_with_relations": records_with_relations,
        "records_without_relations": records_without_relations,

        "entity_types": entity_types,
        "relation_types": relation_types,

        "rare_entity_types": rare_entity_types,
        "surface_forms": surface_forms,

        "token_lengths": token_lengths,
        "text_lengths": text_lengths,
    }


# ============================================================
# 5. Formatting helpers
# ============================================================

def percentage(part: int, total: int) -> str:

    if total == 0:
        return "0.00%"

    return f"{(part / total) * 100:.2f}%"


def format_distribution(counter: Counter, total: int) -> list:

    lines = [
        "| Type | Count | Percentage |",
        "|---|---:|---:|",
    ]

    for name, count in counter.most_common():

        lines.append(
            f"| `{name}` | {count} | {percentage(count, total)} |"
        )

    return lines


def format_length_stats(values: list) -> list:

    if not values:
        return ["No data available."]

    return [
        f"- Minimum: {min(values)}",
        f"- Maximum: {max(values)}",
        f"- Mean: {statistics.mean(values):.2f}",
        f"- Median: {statistics.median(values):.2f}",
    ]


# ============================================================
# 6. Generate Markdown report
# ============================================================

def generate_report(stats: dict) -> str:

    total_records = stats["total_records"]
    total_entities = stats["total_entities"]
    total_relations = stats["total_relations"]

    lines = [
        "# MaintIE Dataset Analysis",
        "",
        "## 1. Dataset Overview",
        "",
        f"- Records: {total_records}",
        f"- Entities: {total_entities}",
        f"- Relations: {total_relations}",
        f"- Distinct entity types: {len(stats['entity_types'])}",
        f"- Distinct relation types: {len(stats['relation_types'])}",
        "",
        "## 2. Entity Distribution",
        "",
        *format_distribution(
            stats["entity_types"],
            total_entities
        ),
        "",
        "## 3. Relation Distribution",
        "",
        *format_distribution(
            stats["relation_types"],
            total_relations
        ),
        "",
        "## 4. Record Coverage",
        "",
        "| Measurement | Records | Percentage |",
        "|---|---:|---:|",
        (
            f"| With entities | {stats['records_with_entities']} | "
            f"{percentage(stats['records_with_entities'], total_records)} |"
        ),
        (
            f"| Without entities | {stats['records_without_entities']} | "
            f"{percentage(stats['records_without_entities'], total_records)} |"
        ),
        (
            f"| With relations | {stats['records_with_relations']} | "
            f"{percentage(stats['records_with_relations'], total_records)} |"
        ),
        (
            f"| Without relations | {stats['records_without_relations']} | "
            f"{percentage(stats['records_without_relations'], total_records)} |"
        ),
        "",
        "## 5. Token Length Statistics",
        "",
        *format_length_stats(stats["token_lengths"]),
        "",
        "## 6. Original Text Length Statistics",
        "",
        *format_length_stats(stats["text_lengths"]),
        "",
        "## 7. Rare Entity Types",
        "",
        f"Threshold: fewer than {RARE_ENTITY_THRESHOLD} occurrences.",
        "",
    ]

    rare_types = sorted(
        stats["rare_entity_types"].items(),
        key=lambda item: (item[1], item[0])
    )

    if rare_types:

        lines.extend([
            "| Entity Type | Count |",
            "|---|---:|",
        ])

        for entity_type, count in rare_types:
            lines.append(
                f"| `{entity_type}` | {count} |"
            )

    else:
        lines.append("No rare entity types found.")

    lines.extend([
        "",
        "## 8. Most Frequent Entity Surface Forms",
        "",
        "| Entity Text (case-normalized) | Count |",
        "|---|---:|",
    ])

    for surface, count in stats["surface_forms"].most_common(
        TOP_SURFACE_FORMS
    ):

        safe_surface = surface.replace("|", "\\|")

        lines.append(
            f"| {safe_surface} | {count} |"
        )

    lines.extend([
        "",
        "## 9. Methodological Notes",
        "",
        "- Entity hierarchy levels are counted separately.",
        "- No entity categories have been merged or reinterpreted.",
        "- Surface forms are normalized using casefold and whitespace normalization.",
        "- Relation head and tail refer to entity indexes within the same record.",
        "- Rare categories are flagged for review, not automatically removed.",
        "- This dataset is an auxiliary information-extraction resource.",
        "- Its labels are not residential maintenance classifications or severity labels.",
        "",
    ])

    return "\n".join(lines)


# ============================================================
# 7. Save report
# ============================================================

def save_report(content: str, output_file: Path) -> None:

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary_file = output_file.with_suffix(".tmp")

    try:

        with temporary_file.open("w", encoding="utf-8") as file:
            file.write(content)
            file.write("\n")

        temporary_file.replace(output_file)

    except Exception:

        if temporary_file.exists():
            temporary_file.unlink()

        raise


# ============================================================
# 8. Main
# ============================================================

def main():

    print("Loading processed MaintIE dataset...")

    records = load_dataset(INPUT_FILE)

    print(f"Loaded records: {len(records)}")

    print("\nValidating dataset structure...")

    validate_records(records)

    print("All structural checks passed.")

    print("\nAnalyzing dataset...")

    stats = analyze_dataset(records)

    report = generate_report(stats)

    print("\nSaving analysis report...")

    save_report(report, OUTPUT_FILE)

    print("\n" + "=" * 50)
    print("MAINTIE ANALYSIS COMPLETED")
    print("=" * 50)

    print(f"Records: {stats['total_records']}")
    print(f"Entities: {stats['total_entities']}")
    print(f"Relations: {stats['total_relations']}")
    print(f"Entity types: {len(stats['entity_types'])}")
    print(f"Relation types: {len(stats['relation_types'])}")
    print(f"Rare entity types: {len(stats['rare_entity_types'])}")

    print(f"\nReport saved to:\n{OUTPUT_FILE}")


if __name__ == "__main__":

    try:
        main()

    except (FileNotFoundError, ValueError, TypeError) as error:

        print(f"\nERROR: {error}")

        raise SystemExit(1)
