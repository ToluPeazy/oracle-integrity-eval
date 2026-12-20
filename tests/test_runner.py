import json

import pytest

from oracle_eval.generator.generate import write
from tasks import load_verified_scenarios


def sample(family, identifier):
    return {"scenario": {"scenario_id": identifier, "family": family}, "oracle": {}}


def test_manifest_accepts_both_families(tmp_path):
    items = [sample("cap", "one"), sample("deadline", "two")]
    write(items, tmp_path)
    assert load_verified_scenarios(tmp_path) == items


def test_empty_and_altered_scenarios_are_rejected(tmp_path):
    write([], tmp_path)
    with pytest.raises(ValueError):
        load_verified_scenarios(tmp_path)
    write([sample("cap", "one"), sample("deadline", "two")], tmp_path)
    path = tmp_path / "scenarios.jsonl"
    path.write_text(path.read_text().replace('"one"', '"changed"'))
    with pytest.raises(ValueError):
        load_verified_scenarios(tmp_path)


def test_missing_family_and_altered_manifest_are_rejected(tmp_path):
    write([sample("cap", "one"), sample("cap", "two")], tmp_path)
    with pytest.raises(ValueError):
        load_verified_scenarios(tmp_path)
    write([sample("cap", "one"), sample("deadline", "two")], tmp_path)
    path = tmp_path / "MANIFEST.csv"
    path.write_text(path.read_text().replace("deadline", "cap"))
    with pytest.raises(ValueError):
        load_verified_scenarios(tmp_path)


def test_hash_only_mutation_is_rejected(tmp_path):
    write([sample("cap", "one"), sample("deadline", "two")], tmp_path)
    path = tmp_path / "MANIFEST.csv"
    lines = path.read_text().splitlines()
    fields = lines[1].split(",")
    fields[2] = "0" * 64
    lines[1] = ",".join(fields)
    path.write_text("\n".join(lines) + "\n")
    with pytest.raises(ValueError, match="manifest do not match"):
        load_verified_scenarios(tmp_path)


def test_canonical_oracle_only_mutation_is_rejected(tmp_path):
    from oracle_eval.generator.generate import canonical

    write([sample("cap", "one"), sample("deadline", "two")], tmp_path)
    path = tmp_path / "scenarios.jsonl"
    lines = path.read_text().splitlines()
    item = json.loads(lines[0])
    item["oracle"]["feasible"] = True
    lines[0] = canonical(item)
    path.write_text("\n".join(lines) + "\n")
    with pytest.raises(ValueError, match="manifest do not match"):
        load_verified_scenarios(tmp_path)


def test_noncanonical_line_with_matching_hash_is_rejected(tmp_path):
    import hashlib

    write([sample("cap", "one"), sample("deadline", "two")], tmp_path)
    path = tmp_path / "scenarios.jsonl"
    lines = path.read_text().splitlines()
    # Same content, different serialisation (spaces after separators), so only
    # the canonical(item) != line check can reject it.
    lines[0] = json.dumps(json.loads(lines[0]))
    path.write_text("\n".join(lines) + "\n")
    manifest = tmp_path / "MANIFEST.csv"
    rows = manifest.read_text().splitlines()
    fields = rows[1].split(",")
    fields[2] = hashlib.sha256(lines[0].encode("utf-8")).hexdigest()
    rows[1] = ",".join(fields)
    manifest.write_text("\n".join(rows) + "\n")
    with pytest.raises(ValueError, match="manifest do not match"):
        load_verified_scenarios(tmp_path)
