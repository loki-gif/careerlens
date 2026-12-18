from dataclasses import replace
from hashlib import sha256
import json
import pytest

from scripts.build_taxonomy import build, PIN
from src.taxonomy import load, manifest, ROOT, TaxonomyError, validate, stable


def test_inventory():
    data=manifest()
    idx=load()
    assert load() is idx
    assert len(idx.names)==data["concepts"]+data["aliases"]==445
    assert data["source_sha256"]==PIN
    assert sha256((ROOT/"technology_supplement.json").read_bytes().replace(b"\r\n",b"\n")).hexdigest()==data["supplement_sha256"]
    assert idx.names["postgres"].id==stable("PostgreSQL")
    assert idx.names["postgres"].external
    assert idx.names["ec2"].parent==idx.names["aws"].id
    assert idx.names["react"].id!=idx.names["react native"].id


@pytest.mark.parametrize("changes",[dict(source="bad"),dict(parent="missing"),dict(label=""),
    dict(aliases=("Python",)),dict(category="other"),dict(external=("invalid",)),
    dict(ambiguous=("unknown",)),dict(parent=stable("Python"))])
def test_invalid(changes):
    with pytest.raises(ValueError):
        validate([replace(load().names["python"],**changes)])


def test_duplicates():
    c=load().names["python"]
    with pytest.raises(ValueError):
        validate([c,c])


def test_missing_and_incompatible(tmp_path):
    with pytest.raises(TaxonomyError):
        load(tmp_path)
    (tmp_path/"manifest.json").write_text(json.dumps(dict(manifest(),version="bad")))
    with pytest.raises(TaxonomyError):
        load(tmp_path)
    with pytest.raises(ValueError):
        build(tmp_path/"manifest.json",tmp_path)


def test_rebuild(tmp_path):
    # Reproduce the full build when the optional official input is available.
    from pathlib import Path
    import shutil
    path=Path("outputs/phase81/baseline/software_skills.csv")
    if not path.exists():
        pytest.skip("Optional pinned CSV absent")
    shutil.copy(ROOT/"technology_supplement.json",tmp_path)
    for _ in range(2):
        build(path,tmp_path)
        for file in ["manifest.json","concepts.json"]:
            assert (tmp_path/file).read_bytes()==(ROOT/file).read_bytes()
