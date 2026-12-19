import pytest
from src.learning import Catalog, catalog


def test_reviewed_catalog():
    db = catalog()
    assert db.lookup("Postgres").id == "pg"
    assert db.lookup("Kafka").id == "kafka"
    assert db.lookup("Made up") is None
    assert [r.id for r in db.path("fast", {"py"})] == ["rest", "fast"]
    assert all(x.instructions and x.check and x.deliverable for x in db.nodes.values())


@pytest.mark.parametrize("error", ["duplicate", "cycle", "missing", "repeat", "taxonomy", "type"])
def test_graph_errors(error):
    rows = [r.model_copy(deep=True) for r in catalog().nodes.values()]
    with pytest.raises(ValueError):
        if error == "duplicate":
            rows.append(rows[0])
        elif error == "taxonomy":
            rows[0].taxonomy_id = "bogus"
        elif error == "type":
            rows[0] = type(rows[0])(**rows[0].model_dump(), invented_edge=["sql"])
        else:
            rows[0].requires = {"cycle": ["py"], "missing": ["invalid"], "repeat": ["sql", "sql"]}[error]
        Catalog(rows)
