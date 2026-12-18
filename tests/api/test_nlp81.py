from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from backend.app.main import create_app
from src.evaluate_documents import ZeroEncoder
from src.provider import Groq


@pytest.mark.parametrize("mode,allow", [("local",True), ("hybrid",False), ("hybrid",True)])
def test_permissions(monkeypatch,mode,allow):
    monkeypatch.setenv("GROQ_API_KEY","fixture")
    stub=Mock(return_value={"requirements":[]})
    monkeypatch.setattr(Groq,"extract",stub)
    with TestClient(create_app(model=ZeroEncoder()),base_url="http://127.0.0.1") as api:
        config=api.get("/api/v1/configuration").json()
        assert config["taxonomy_available"] and mode in config["extraction_modes"]
        result=api.post("/api/v1/analyses", files={"resume":("file.txt","Projects\nLedger\n- Built Python tools for taxes.")},
            data={"job_text":"Required:\nPython\nExperience with NimbusForge","extraction_mode":mode,
                  "allow_external_job":str(allow).lower()})
        assert result.status_code==201
        info=result.json()["metadata"]["extraction"]
        assert info["method"]=="local" and info["local"]["version"]==config["taxonomy_version"]
        if mode=="hybrid" and allow:
            stub.assert_called_once_with({3:"Experience with NimbusForge"})
        else:
            stub.assert_not_called()
