#!/usr/bin/env python3
"""Check Airtable configuration or refresh the local mapping using metadata."""
import argparse
import json
from pathlib import Path

from sync_links import API_ROOT, SCHEMA_PATH, SPEC_PATH, get_token, load_schema, request_json, validate_schema


def refresh(schema, token):
    live = request_json(f"{API_ROOT}/meta/bases/{schema['baseId']}/tables", token)["tables"]
    spec = json.loads(Path(SPEC_PATH).read_text(encoding="utf-8"))
    current = schema["tables"]
    tables = {}
    for expected in spec["tables"]:
        key = expected["key"]
        previous = current.get(key, {})
        table = next((t for t in live if t["id"] == previous.get("id")), None)
        if table is None:
            table = next((t for t in live if t["name"] == expected["name"]), None)
        if table is None:
            raise SystemExit(f"Missing Airtable table {expected['name']!r}")
        by_id = {field["id"]: field for field in table["fields"]}
        by_name = {field["name"]: field for field in table["fields"]}
        fields = {}
        for definition in expected["fields"]:
            field_key = definition["key"]
            old_id = previous.get("fields", {}).get(field_key)
            field = by_id.get(old_id) or by_name.get(definition["name"])
            if field is None:
                raise SystemExit(f"{table['name']}: missing field {definition['name']!r}")
            accepted = {definition["type"]}
            if field_key == "description":
                accepted.add("richText")
            if field["type"] not in accepted:
                raise SystemExit(
                    f"{table['name']}.{field['name']} has type {field['type']!r}. "
                    f"Expected {', '.join(sorted(accepted))}."
                )
            fields[field_key] = field["id"]
        tables[key] = {"id": table["id"], "fields": fields}

    updated = {**schema, "tables": tables}
    validate_schema(updated)
    Path(SCHEMA_PATH).write_text(json.dumps(updated, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Updated the local Airtable field mapping.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--online", action="store_true", help="verify read access to both tables")
    mode.add_argument("--refresh", action="store_true", help="refresh local IDs (requires schema.bases:read)")
    args = parser.parse_args()

    schema = load_schema()
    if args.refresh:
        refresh(schema, get_token())
        return

    validate_schema(schema)
    print("Airtable mapping covers all required field keys.")
    if args.online:
        token = get_token()
        for key, table in schema["tables"].items():
            url = f"{API_ROOT}/{schema['baseId']}/{table['id']}?maxRecords=1"
            request_json(url, token)
            print(f"Airtable table {key} is readable.")


if __name__ == "__main__":
    main()
