"""Validation tests for private user supplied records."""

import pytest
from custom_components.health_records.validators import InvalidInput, validate_record

BASE = {"person_id": "p", "category_id": "c", "date": "2026-01-01", "title": "Checkup"}


def test_record_requires_valid_core_fields():
    assert validate_record(BASE)["title"] == "Checkup"
    with pytest.raises(InvalidInput):
        validate_record({**BASE, "unknown": True})


def test_external_references_reject_credentials_and_non_http():
    with pytest.raises(InvalidInput):
        validate_record({**BASE, "references": [{"name": "file", "url": "javascript:alert(1)"}]})
    with pytest.raises(InvalidInput):
        validate_record(
            {**BASE, "references": [{"name": "private", "url": "https://user:pass@example.com"}]}
        )


def test_tags_are_normalized_for_duplicate_detection():
    with pytest.raises(InvalidInput):
        validate_record({**BASE, "tags": ["Routine", " routine "]})
