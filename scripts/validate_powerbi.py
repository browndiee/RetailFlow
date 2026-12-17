"""Check all PBIR and PBIP documents against Microsoft's cached JSON schemas."""

import argparse
import json
from pathlib import Path

from jsonschema import Draft7Validator
from referencing import Registry, Resource

from src.data.loader import ROOT
from src.utils.journal import observed


def validate(folder):
    schemas = {}
    for path in (ROOT / "artifacts/schemas").glob("*.json"):
        schema = json.loads(path.read_text(encoding="utf-8-sig"))
        schemas[schema["$id"]] = schema
    registry = Registry().with_resources(
        (url, Resource.from_contents(schema)) for url, schema in schemas.items()
    )
    # Microsoft uses a hyphen in the file URL and a dot in some embedded $id values.
    for url, schema in schemas.items():
        if url.endswith("schema.embedded.json"):
            registry = registry.with_resource(
                url.replace("schema.embedded.json", "schema-embedded.json"),
                Resource.from_contents(schema),
            )
    checked = 0
    for file in sorted(folder.rglob("*")):
        if file.suffix not in (".pbip", ".pbir", ".pbism", ".json") or ".pbi" in file.parts:
            continue
        doc = json.loads(file.read_text(encoding="utf-8-sig"))
        if "$schema" not in doc:
            raise ValueError(f"missing schema: {file}")
        schema = schemas[doc["$schema"]]
        validator = Draft7Validator(schema, registry=registry)
        for error in validator.iter_errors(doc):
            raise ValueError(f"{file.name} {error.json_path}: {error.message[:450]}")
        checked += 1
    if not checked:
        raise ValueError("no report files")
    return {"validated_files": checked, "schemas": len(schemas)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ROOT / "powerbi")
    args = parser.parse_args()
    print(observed("python -m scripts.validate_powerbi", lambda: validate(args.folder)))
