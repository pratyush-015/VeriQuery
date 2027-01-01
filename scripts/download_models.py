"""Prefetch only the pinned public model files we need. No token or runtime network."""

import hashlib
from pathlib import Path
from time import sleep
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1] / "models"
MODELS = {
    "mini": (
        "sentence-transformers/all-MiniLM-L6-v2",
        "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    ),
    "qa": ("deepset/roberta-base-squad2", "adc3b06f79f797d1c575d5479d6f5efe54a9e3b4"),
}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def download(name, expected):
    target = ROOT / name
    if target.is_file() and digest(target) == expected:
        return
    target.parent.mkdir(exist_ok=True, parents=True)
    tmp = target.with_suffix(".part")
    model, file = name.split("/", 1)
    repo, revision = MODELS[model]
    print("Downloading", name, flush=True)
    for attempt in range(3):
        try:
            ref = revision if attempt < 2 else "main"
            with urlopen(
                f"https://huggingface.co/{repo}/resolve/{ref}/{file}", timeout=120
            ) as response, tmp.open("wb") as f:
                while block := response.read(1024 * 1024):
                    f.write(block)
            if digest(tmp) != expected:
                raise ValueError(f"Checksum mismatch for {name}")
            tmp.replace(target)
            return
        except (OSError, ValueError):
            tmp.unlink(missing_ok=True)
            if attempt == 2:
                raise
            sleep(1 + attempt)


if __name__ == "__main__":
    for line in Path(__file__).with_name("models.sha256").read_text().splitlines():
        checksum, filename = line.split()
        download(filename, checksum)
    print("Model files verified.")
