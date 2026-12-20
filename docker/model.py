"""Build-only download. Verify a fixed allowlist against the audited MiniLM snapshot."""
from hashlib import sha256
import json
from pathlib import Path
from time import sleep
from urllib.request import urlopen

REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
URL = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/" + REVISION
ROOT = Path("/opt/minilm")


def download(name, digest):
    target = ROOT / name
    target.parent.mkdir(exist_ok=True, parents=True)
    for attempt in range(3):
        try:
            with urlopen(f"{URL}/{name}", timeout=100) as response, target.open("wb") as out:
                checksum = sha256()
                while chunk := response.read(1024 * 1024):
                    checksum.update(chunk)
                    out.write(chunk)
            if checksum.hexdigest() != digest:
                raise ValueError(f"Unexpected digest for {name}")
            return
        except OSError:
            if attempt == 2:
                raise RuntimeError(f"Unable to retrieve {name}") from None
            sleep(2**attempt)


if __name__ == "__main__":
    for filename, digest in json.loads(Path("model.json").read_bytes()).items():
        download(filename, digest)
    (ROOT / "REVISION").write_text(REVISION + "\n")
