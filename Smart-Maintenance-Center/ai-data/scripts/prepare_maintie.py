
import json
from pathlib import Path
from collections import Counter


# ============================================================
# 1. Project configuration
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SOURCE_FILE = (
    PROJECT_ROOT
    / "ai-data"
    / "raw"
    / "public"
    / "maintie"
    / "data"
    / "gold_release.json"
)

OUTPUT_DIR = PROJECT_ROOT / "ai-data" / "processed"

OUTPUT_FILE = OUTPUT_DIR / "maintie_gold.json"

SOURCE_NAME = "MaintIE"
SOURCE_SPLIT = "gold"

EXPECTED_FIELDS = {
    "text",
    "tokens",
    "entities",
    "relations",
}


# ============================================================
# 2. Load dataset
# ============================================================

def load_dataset(file_path: Path) -> list:
    """Load and validate the source JSON dataset."""

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset file not found: {file_path}"
        )

    try:
        with file_path.open("r", encoding="utf-8") as file:
            records = json.load(file)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON file: {error}"
        ) from error

    if not isinstance(records, list):
        raise ValueError(
            "Dataset must contain a JSON list."
        )

    if not records:
        raise ValueError(
            "Dataset is empty."
        )

    return records


# ============================================================
# 3. Validate source record structure
# ============================================================

def validate_source_record(record: dict, index: int) -> None:
    """Validate the required fields and data types."""

    if not isinstance(record, dict):
        raise ValueError(
            f"Record {index} must be a dictionary."
        )

    missing_fields = EXPECTED_FIELDS - record.keys()

    if missing_fields:
        raise ValueError(
            f"Record {index} is missing fields: "
            f"{sorted(missing_fields)}"
        )

    if not isinstance(record["text"], str):
        raise ValueError(
            f"Record {index}: text must be a string."
        )

    if not isinstance(record["tokens"], list):
        raise ValueError(
            f"Record {index}: tokens must be a list."
        )

    if not all(isinstance(token, str) for token in record["tokens"]):
        raise ValueError(
            f"Record {index}: every token must be a string."
        )

    if not isinstance(record["entities"], list):
        raise ValueError(
            f"Record {index}: entities must be a list."
        )

    if not isinstance(record["relations"], list):
        raise ValueError(
            f"Record {index}: relations must be a list."
        )


# ============================================================
# 4. Extract entities
# ============================================================

def extract_entities(record: dict) -> list:
    """Extract entity text using token start/end positions."""

    tokens = record["tokens"]
    extracted = []

    for entity_index, entity in enumerate(record["entities"]):

        if not isinstance(entity, dict):
            raise ValueError(
                f"Entity {entity_index} must be a dictionary."
            )

        required = {"start", "end", "type"}

        if not required.issubset(entity):
            raise ValueError(
                f"Entity {entity_index} has missing fields."
            )

        start = entity["start"]
        end = entity["end"]
        entity_type = entity["type"]

        if (
            not isinstance(start, int)
            or isinstance(start, bool)
            or not isinstance(end, int)
            or isinstance(end, bool)
        ):
            raise ValueError(
                f"Entity {entity_index}: positions must be integers."
            )

        if not isinstance(entity_type, str) or not entity_type:
            raise ValueError(
                f"Entity {entity_index}: invalid entity type."
            )

        if not (0 <= start < end <= len(tokens)):
            raise ValueError(
                f"Invalid entity positions: {start}, {end}"
            )

        extracted.append({
            "text": " ".join(tokens[start:end]),
            "type": entity_type,
            "start": start,
            "end": end,
        })

    return extracted


# ============================================================
# 5. Extract relations
# ============================================================

def extract_relations(record: dict) -> list:
    """Extract and validate relationships between entities."""

    entities = record["entities"]
    extracted = []

    for relation_index, relation in enumerate(record["relations"]):

        if not isinstance(relation, dict):
            raise ValueError(
                f"Relation {relation_index} must be a dictionary."
            )

        required = {"head", "tail", "type"}

        if not required.issubset(relation):
            raise ValueError(
                f"Relation {relation_index} has missing fields."
            )

        head = relation["head"]
        tail = relation["tail"]
        relation_type = relation["type"]

        if (
            not isinstance(head, int)
            or isinstance(head, bool)
            or not isinstance(tail, int)
            or isinstance(tail, bool)
        ):
            raise ValueError(
                f"Relation {relation_index}: indexes must be integers."
            )

        if not (
            0 <= head < len(entities)
            and 0 <= tail < len(entities)
        ):
            raise ValueError(
                f"Invalid relation indexes: {head}, {tail}"
            )

        if not isinstance(relation_type, str) or not relation_type:
            raise ValueError(
                f"Relation {relation_index}: invalid relation type."
            )

        extracted.append({
            "head": head,
            "tail": tail,
            "type": relation_type,
        })

    return extracted


# ============================================================
# 6. Transform one record
# ============================================================

def transform_record(record: dict, index: int) -> dict:
    """Convert one source record to the unified format."""

    validate_source_record(record, index)

    return {
        "record_id": f"maintie_gold_{index:06d}",
        "text": record["text"],
        "tokens": record["tokens"],
        "entities": extract_entities(record),
        "relations": extract_relations(record),
        "source": SOURCE_NAME,
        "source_split": SOURCE_SPLIT,
    }


# ============================================================
# 7. Validate processed dataset
# ============================================================

def validate_dataset(records: list) -> dict:
    """Validate the integrity of all processed records."""

    if not records:
        raise ValueError(
            "Processed dataset is empty."
        )

    record_ids = set()

    entity_types = Counter()
    relation_types = Counter()

    total_entities = 0
    total_relations = 0

    for record in records:

        record_id = record["record_id"]

        if record_id in record_ids:
            raise ValueError(
                f"Duplicate record ID: {record_id}"
            )

        record_ids.add(record_id)

        tokens = record["tokens"]
        entities = record["entities"]
        relations = record["relations"]

        for entity in entities:

            start = entity["start"]
            end = entity["end"]

            if not (0 <= start < end <= len(tokens)):
                raise ValueError(
                    f"Invalid entity boundaries in {record_id}."
                )

            extracted_text = " ".join(
                tokens[start:end]
            )

            if extracted_text != entity["text"]:
                raise ValueError(
                    f"Entity text mismatch in {record_id}."
                )

            entity_types[entity["type"]] += 1

        for relation in relations:

            head = relation["head"]
            tail = relation["tail"]

            if not (
                0 <= head < len(entities)
                and 0 <= tail < len(entities)
            ):
                raise ValueError(
                    f"Invalid relation reference in {record_id}."
                )

            relation_types[relation["type"]] += 1

        total_entities += len(entities)
        total_relations += len(relations)

    return {
        "records": len(records),
        "entities": total_entities,
        "relations": total_relations,
        "entity_types": entity_types,
        "relation_types": relation_types,
    }


# ============================================================
# 8. Save processed dataset safely
# ============================================================

def save_dataset(records: list, output_file: Path) -> None:
    """Save processed data as UTF-8 JSON."""

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary_file = output_file.with_suffix(".tmp")

    try:
        with temporary_file.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                records,
                file,
                ensure_ascii=False,
                indent=2
            )

            file.write("\n")

        temporary_file.replace(output_file)

    except Exception:
        if temporary_file.exists():
            temporary_file.unlink()

        raise


# ============================================================
# 9. Print processing report
# ============================================================

def print_report(stats: dict) -> None:
    """Display dataset processing and validation statistics."""

    print("\n" + "=" * 55)
    print("MAINTIE DATASET PROCESSING REPORT")
    print("=" * 55)

    print(f"Total records: {stats['records']}")
    print(f"Total entities: {stats['entities']}")
    print(f"Total relations: {stats['relations']}")

    print("\nTop 15 entity types:")

    for entity_type, count in stats["entity_types"].most_common(15):
        print(f"{count:>5} | {entity_type}")

    print("\nRelation types:")

    for relation_type, count in stats["relation_types"].most_common():
        print(f"{count:>5} | {relation_type}")

    print("\nAll validation checks passed.")
    print("=" * 55)


# ============================================================
# 10. Main execution
# ============================================================

def main():

    print("Loading MaintIE dataset...")

    raw_records = load_dataset(SOURCE_FILE)

    print(f"Loaded records: {len(raw_records)}")

    print("\nProcessing records...")

    processed_records = []

    for index, record in enumerate(raw_records, start=1):

        processed_record = transform_record(
            record,
            index
        )

        processed_records.append(processed_record)

    print(f"Processed records: {len(processed_records)}")

    print("\nValidating processed dataset...")

    stats = validate_dataset(processed_records)

    print("\nSaving processed dataset...")

    save_dataset(
        processed_records,
        OUTPUT_FILE
    )

    print_report(stats)

    print(f"\nOutput file: {OUTPUT_FILE}")

    print("\nFirst processed record:")

    print(
        json.dumps(
            processed_records[0],
            ensure_ascii=False,
            indent=2
        )
    )


# ============================================================
# 11. Program entry point
# ============================================================

if __name__ == "__main__":

    try:
        main()

    except (FileNotFoundError, ValueError, KeyError, TypeError) as error:

        print(f"\nERROR: {error}")

        raise SystemExit(1)
