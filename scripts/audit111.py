"""Audit local Git blobs without printing contents. Optional public package metadata only."""
import argparse
import concurrent.futures
import hashlib
import importlib.metadata
import json
from pathlib import Path
import re
import subprocess
import urllib.request

ROOT = Path("outputs/phase111")


def save(name, data):
    target = ROOT / (name + ".json")
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_text(json.dumps(data, indent=2), encoding="utf8")


def history():
    return {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in Path("outputs").rglob("*") if p.is_file() and ROOT not in p.parents}


def integrity():
    before = json.loads((ROOT/"baseline/history.json").read_bytes())
    after = history()
    save("diagnostics/after", after)
    old = json.loads(Path("outputs/phase10/baseline/history.json").read_text(encoding="utf-8-sig"))
    assert all(after[k.replace("\\", "/")] == v.lower() for k, v in old.items())
    assert before == after
    print("unchanged", len(after), "including", len(old))


def secrets():
    pattern = re.compile(rb"(?:gsk_|gh[pousr]_|sk-)[a-zA-Z0-9_-]{24,}|AKIA[A-Z0-9]{16}|"
                         rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|"
                         rb"(?i:api[_-]?key|password|access_token)\s*[:=]\s*['\"]?[\w.-]{24,}")
    paths = re.compile(r"(^|/)(\.env($|\.)|uploads/|resumes/|outputs/|models/|credentials)|\.(pdf|docx|key|pem|sqlite|db)$", re.I)
    lines = subprocess.check_output(["git", "rev-list", "--objects", "--all"]).decode().splitlines()
    flags = set()
    count = 0
    with subprocess.Popen(["git", "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as git:
        for line in lines:
            oid, _, path = line.partition(" ")
            if paths.search(path) and path != ".env.example":
                flags.add(("path", path))
            git.stdin.write((oid+"\n").encode())
            git.stdin.flush()
            _, kind, size = git.stdout.readline().split()
            blob = git.stdout.read(int(size)+1)
            if kind == b"blob":
                count += 1
                if pattern.search(blob):
                    flags.add(("pattern", path))
        git.stdin.close()
    assert git.returncode == 0
    result = dict(blobs=count, flags=sorted(flags))
    save("privacy/history", result)
    print("blobs", count, "flags", len(flags))


def advisory(pair):
    name, version = pair
    try:
        with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=10) as r:
            data = json.load(r)
        return [dict(id=v["id"], fixed=v["fixed_in"], link=v["link"])
                for v in data["vulnerabilities"] if not v.get("withdrawn")]
    except Exception as exc:
        return type(exc).__name__


def packages():
    pairs = sorted({(d.name, d.version) for d in importlib.metadata.distributions()})
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        results = {f"{n}=={v}": a for (n,v), a in zip(pairs, pool.map(advisory, pairs))}
    save("dependencies/pypi", results)
    print(len(results), "failed", sum(isinstance(a, str) for a in results.values()),
          "findings", [p for p,a in results.items() if isinstance(a,list) and a])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["packages", "secrets", "baseline", "integrity"])
    action = parser.parse_args().action
    if action == "baseline":
        (ROOT/"baseline").mkdir(parents=True, exist_ok=True)
        with (ROOT/"baseline/history.json").open("x") as f:
            json.dump(history(), f)
    else:
        globals()[action]()
