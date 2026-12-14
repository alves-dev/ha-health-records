"""Strict validation for user supplied record data."""

from datetime import date
from urllib.parse import urlsplit
from .database import norm


class InvalidInput(ValueError):
    pass


def text(value, field, maximum, required=False):
    if value is None and not required:
        return None
    if not isinstance(value, str):
        raise InvalidInput(f"{field} must be text")
    value = value.strip()
    if required and not value:
        raise InvalidInput(f"{field} is required")
    if len(value) > maximum:
        raise InvalidInput(f"{field} is too long")
    return value or None


def validate_record(data):
    if not isinstance(data, dict):
        raise InvalidInput("record must be an object")
    allowed = {
        "person_id",
        "category_id",
        "date",
        "title",
        "description",
        "professional",
        "location",
        "tags",
        "references",
        "custom_values",
    }
    if set(data) - allowed:
        raise InvalidInput("unknown record fields")
    day = data.get("date")
    try:
        day = date.fromisoformat(day)
    except (ValueError, TypeError):
        raise InvalidInput("date must be YYYY-MM-DD")
    if day > date.today():
        raise InvalidInput("future dates are not allowed")
    result = {
        "person_id": text(data.get("person_id"), "person_id", 36, True),
        "category_id": text(data.get("category_id"), "category_id", 36, True),
        "date": day.isoformat(),
        "title": text(data.get("title"), "title", 200, True),
        "description": text(data.get("description"), "description", 20000),
        "professional": text(data.get("professional"), "professional", 200),
        "location": text(data.get("location"), "location", 200),
    }
    tags = data.get("tags", [])
    refs = data.get("references", [])
    values = data.get("custom_values", {})
    if not isinstance(tags, list) or len(tags) > 50:
        raise InvalidInput("invalid tags")
    result["tags"] = [text(x, "tag", 80, True) for x in tags]
    if len({norm(t) for t in result["tags"]}) != len(result["tags"]):
        raise InvalidInput("duplicate tags")
    if not isinstance(refs, list) or len(refs) > 50:
        raise InvalidInput("invalid references")
    result["references"] = []
    for ref in refs:
        if not isinstance(ref, dict) or set(ref) != {"name", "url"}:
            raise InvalidInput("invalid reference")
        name = text(ref["name"], "reference name", 200, True)
        url = text(ref["url"], "reference url", 4096, True)
        p = urlsplit(url)
        if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
            raise InvalidInput("reference URL must be absolute HTTP(S) without credentials")
        result["references"].append({"name": name, "url": url})
    if not isinstance(values, dict) or len(values) > 100:
        raise InvalidInput("invalid custom values")
    result["custom_values"] = values
    return result
