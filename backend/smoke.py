"""Run a one-worker loopback server and exercise synthetic requests without providers."""
import json
import os
import socket
from pathlib import Path
import subprocess
import sys
from time import perf_counter, sleep

import httpx


def main():
    base = "http://127.0.0.1:8000"
    resource = "/api/v1/analyses"
    timings = {}
    with httpx.Client(base_url=base, trust_env=False, timeout=180) as client:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 8000))

        def call(label, path, method="GET", expected=200, **kwargs):
            start = perf_counter()
            response = client.request(method, path, **kwargs)
            timings[label] = (response.status_code, round((perf_counter()-start)*1000, 2), len(response.content))
            assert response.status_code == expected, (label, response.status_code)
            assert response.headers["x-request-id"] and response.headers["cache-control"] == "no-store"
            return response

        start = perf_counter()
        env = {**os.environ, "HF_HUB_OFFLINE": "1"}
        env.pop("GROQ_API_KEY", None)
        process = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.app.main:app",
                                    "--host", "127.0.0.1", "--port", "8000", "--workers", "1",
                                    "--no-access-log"], env=env,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            while process.poll() is None and perf_counter()-start < 120:
                try:
                    client.get("/health", timeout=.25).raise_for_status()
                    break
                except (httpx.ConnectError, httpx.TimeoutException):
                    sleep(.05)
            else:
                raise RuntimeError("Server failed to become ready")
            print("Startup through first health (ms)", round((perf_counter()-start)*1000, 2))
            call("health", "/health")
            call("configuration", "/api/v1/configuration")
            call("Swagger", "/docs")
            schema = call("schema", "/openapi.json").json()
            assert resource in schema["paths"]
            if "--schema" in sys.argv:
                Path("docs/openapi.json").write_text(json.dumps(schema, sort_keys=True, indent=2)+"\n",
                                                     encoding="utf8")
            for label in ("cold", "warm"):
                data = call(label, resource, "POST", 201, files={"resume": ("lab.txt",
                            b"Projects\nLab\n- Built Python services for invoices.", "text/plain")},
                            data={"job_text": "Required: Python and SQL"}).json()
                url = resource + "/" + data["analysis_id"]
                assert data["alignment"]["assessable_alignment"] == .5
                if label == "cold":
                    call("cold delete", url, "DELETE", 204)
            call("analysis", url)
            call("evidence", url+"/evidence/E1")
            rec = call("local recommendations", url+"/recommendations", "POST", json={}).json()
            guide = rec["recommendations"][0]["guidance_refs"][0]
            call("guidance", "/api/v1/guidance/"+guide)
            call("preview", url+"/recommendations/preview", "POST")
            assert call("export", url+"/export").json()["recommendations"] == rec
            call("delete", url, "DELETE", 204)
            call("deleted", url, expected=404)
            print(json.dumps(timings))
        finally:
            process.terminate()
            process.wait(timeout=30)


if __name__ == "__main__":
    main()
