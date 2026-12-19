"""Replay earlier suites under a fresh root, keeping all historical files read-only."""
import json
import os
from unittest.mock import patch

from . import evaluate831 as run, verify83 as checks

if __name__ == "__main__":
    assert os.getenv("HF_HUB_OFFLINE") == "1"
    old = json.loads((checks.ev.ROOT / "current/metrics.json").read_bytes())
    checks.ev.ROOT = run.ROOT / "replay83"
    checks.ev.ROOT.mkdir(exist_ok=True)
    with patch("http.client.HTTPSConnection", side_effect=AssertionError()) as guard:
        checks.ev.run("current")
        checks.report("current")
        checks.ablate()
        results = dict(taxonomy=checks.verify_taxonomy(), columns=checks.layout(),
                       review=checks.review(), support=checks.support())
        guard.assert_not_called()
    new = json.loads((checks.ev.ROOT / "current/metrics.json").read_bytes())
    for key in ("development", "holdout"):
        assert old[key] == new[key], key
    for key in ("81dev", "81hold", "811dev", "811hold"):
        assert old[key]["metrics"]["canonical"] == new[key]["metrics"]["canonical"]
    manifest = json.loads((run.ROOT / "baseline/history.json").read_bytes())
    assert manifest == run.history()
    results.update(external=guard.call_count, history=len(manifest)-1)
    run.save("diagnostics/verification", results)
    print(results)
