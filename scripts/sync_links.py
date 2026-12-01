#!/usr/bin/env python3
"""Validate and normalize Links CMS records for an Eleventy build."""
import argparse
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

API_ROOT = "https://api.airtable.com/v0"
HERE = os.path.dirname(__file__)
SCHEMA_PATH = os.path.join(HERE, "..", "data", "airtable-schema.json")
SPEC_PATH = os.path.join(HERE, "..", "data", "airtable-spec.json")


def get_token():
    token = os.environ.get("AIRTABLE_TOKEN")
    if token:
        return token
    raise SystemExit("AIRTABLE_TOKEN is not set. Use the Cloudflare build secret or the offline fixture build.")


def load_schema():
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        return json.load(f)


def validate_schema(schema):
    with open(SPEC_PATH, encoding="utf-8") as f:
        spec = json.load(f)
    missing = []
    for table in spec["tables"]:
        key = table["key"]
        mapping = schema.get("tables", {}).get(key, {})
        if not mapping.get("id"):
            missing.append(key)
        missing.extend(
            f"{key}.{field['key']}" for field in table["fields"]
            if not mapping.get("fields", {}).get(field["key"])
        )
    if not schema.get("baseId") or missing:
        details = ", ".join(missing) or "baseId"
        raise ValueError(f"Missing Airtable mapping for {details}. Run python3 scripts/doctor.py --refresh.")


def request_json(url, token):
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Airtable returned HTTP {e.code} for {url}") from None


def fetch_table(base_id, table_id, token):
    """Page through one table, returning every record."""
    records = []
    offset = None
    while True:
        params = {"pageSize": "100", "returnFieldsByFieldId": "true"}
        if offset:
            params["offset"] = offset
        url = f"{API_ROOT}/{base_id}/{table_id}?" + urllib.parse.urlencode(params)
        payload = request_json(url, token)
        records.extend(payload["records"])
        offset = payload.get("offset")
        if not offset:
            return records


def load_tables(schema, token):
    return {
        key: fetch_table(schema["baseId"], schema["tables"][key]["id"], token)
        for key in ("sections", "items")
    }


def load_fixture(path, schema):
    with open(path, encoding="utf-8") as f:
        records = json.load(f)
    # The synthetic fixture uses logical field names, so actual ID changes
    # do not require editing test data.
    mappings = {
        key: {"fields": {field: field for field in table["fields"]}}
        for key, table in schema["tables"].items()
    }
    return records, {"tables": mappings}


def value(record, field_id, default=""):
    return record.get("fields", {}).get(field_id, default)


def text(record, field_id):
    return (value(record, field_id) or "").strip()


def link_target(record, field_id):
    """First linked record ID, or None. Link fields are always arrays."""
    linked = value(record, field_id, [])
    return linked[0] if linked else None


def search_terms(record, field_id, fallback):
    return text(record, field_id) or fallback.lower()


def parse_accent_color(raw):
    if not raw:
        return None
    match = re.fullmatch(r"(?:[a-zA-Z0-9_-]+\s+)?(#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}))", raw)
    if not match:
        raise ValueError(f"Invalid section accent: {raw!r}")
    return match.group(1).lower()


def build_sections(records, fields):
    sections = {}
    for record in records:
        slug = text(record, fields["slug"])
        title = text(record, fields["title"])
        if not slug or not title:
            raise ValueError(f"Section {record['id']} is missing a slug or title")

        sec_data = {
            "id": slug,
            "title": title,
            "open": bool(value(record, fields["open"], False)),
            "items": [],
        }

        subtitle = text(record, fields.get("subtitle", ""))
        if subtitle:
            sec_data["subtitle"] = subtitle

        accent = parse_accent_color(text(record, fields.get("accentColor", "")))
        if accent:
            sec_data["accentHex"] = accent

        sections[record["id"]] = {
            "order": value(record, fields["order"], 0) or 0,
            "section": sec_data,
        }

    return sections


def validate_url(url, title, label, *, https_only=False):
    if not url:
        return
    try:
        parsed = urllib.parse.urlsplit(url)
        valid = parsed.hostname and parsed.scheme in (("https",) if https_only else ("http", "https"))
    except ValueError:
        valid = False
    if not valid or any(c.isspace() or ord(c) < 32 for c in url):
        raise ValueError(f"Item {title!r} has an invalid {label} URL")


def build_items(records, fields):
    items = []
    for record in records:
        title = text(record, fields["title"])
        if not title:
            raise ValueError(f"Item {record['id']} has no title")

        section_id = link_target(record, fields["section"])
        if not section_id:
            raise ValueError(f"Item {title!r} has no section")

        search = search_terms(record, fields["search"], title)
        primary_url = text(record, fields["primaryUrl"])
        primary_label = text(record, fields["primaryUrlLabel"])
        validate_url(primary_url, title, "primary")
        if primary_url and not primary_label:
            primary_label = title

        extra_links = []
        for num in (1, 2, 3):
            url_val = text(record, fields[f"link{num}Url"])
            label_val = text(record, fields[f"link{num}Label"])
            if url_val and not label_val:
                raise ValueError(
                    f"item '{title}' has Link{num} URL '{url_val}' but is missing Link{num} URL Label"
                )
            if url_val:
                validate_url(url_val, title, f"Link{num}")
                extra_links.append({"label": label_val, "url": url_val})

        if not primary_url and not extra_links:
            raise ValueError(f"Item {title!r} has no destination")

        item_data = {"id": record["id"], "title": title, "search": search}
        description = text(record, fields.get("description"))
        if description:
            item_data["description"] = description
        presentation = text(record, fields.get("presentation")).casefold()
        if presentation == "featured":
            item_data["presentation"] = presentation
        elif presentation not in ("", "standard"):
            raise ValueError(f"Item {title!r} has an unknown Presentation: {presentation!r}")
        image_url = text(record, fields.get("imageUrl"))
        if image_url:
            validate_url(image_url, title, "image", https_only=True)
            item_data["imageUrl"] = image_url
        for flag in ("isProject", "favorite"):
            if value(record, fields.get(flag), False):
                item_data[flag] = True
        if primary_url:
            item_data["primaryUrl"] = primary_url
            item_data["primaryUrlLabel"] = primary_label
        if extra_links:
            item_data["links"] = extra_links

        items.append({
            "section": section_id,
            "order": value(record, fields["order"], 0) or 0,
            "data": item_data,
        })
    return items


def build(tables, schema):
    t = schema["tables"]
    sections = build_sections(tables["sections"], t["sections"]["fields"])
    items = build_items(tables["items"], t["items"]["fields"])

    for item in items:
        entry = sections.get(item["section"])
        if entry is None:
            raise ValueError(f"Item {item['data']['title']!r} points at a missing section")
        entry["section"]["items"].append(item)

    favorites = {}
    ordered = []
    section_ids = set()

    for entry in sorted(sections.values(), key=lambda s: (s["order"], s["section"]["id"])):
        sec = entry["section"]
        if sec["id"] in section_ids:
            raise ValueError(f"Duplicate section slug: {sec['id']!r}")
        section_ids.add(sec["id"])
        sorted_items = [
            i["data"] for i in sorted(
                sec["items"], key=lambda i: (i["order"], i["data"]["title"].casefold(), i["data"]["id"])
            )
        ]
        if not sorted_items:
            continue
        sec["items"] = sorted_items
        ordered.append(sec)

        for item in sorted_items:
            if not item.get("favorite"):
                continue
            primary = item.get("primaryUrl")
            url = primary or item["links"][0]["url"]
            label = item.get("primaryUrlLabel", item["title"]) if primary else item["title"]
            favorites.setdefault(url, {
                "id": item["id"], "label": label, "url": url, "search": item["search"],
            })

    return {"favorites": list(favorites.values()), "sections": ordered}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", help="read synthetic Airtable responses from a JSON file")
    parser.add_argument("output", help="path for normalized build data")
    args = parser.parse_args()

    schema = load_schema()
    validate_schema(schema)
    if args.fixture:
        tables, schema = load_fixture(args.fixture, schema)
    else:
        tables = load_tables(schema, get_token())
    try:
        data = build(tables, schema)
    except ValueError as e:
        raise SystemExit(f"Airtable data is invalid: {e}") from None

    out_path = args.output
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")

    item_count = sum(len(s["items"]) for s in data["sections"])
    print(f"Wrote {out_path}: {len(data['favorites'])} favorites, "
          f"{len(data['sections'])} sections, {item_count} items")


if __name__ == "__main__":
    main()
