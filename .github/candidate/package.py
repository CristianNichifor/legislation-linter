"""Package an already built public site and bind it to this GitHub run."""

import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path

REPOSITORY = "CristianNichifor/legislation-linter"


def package(site: Path, output: Path) -> None:
    env = os.environ
    sha = env["GITHUB_SHA"]
    if env["GITHUB_REPOSITORY"] != REPOSITORY or env["GITHUB_REF"] != "refs/heads/dev":
        raise ValueError("Expected this repository's dev branch")
    if (
        not re.fullmatch("[a-f0-9]{40}", sha)
        or sha != subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    ):
        raise ValueError("Checkout does not match the run")
    for field in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"):
        if not re.fullmatch("[1-9][0-9]*", env[field]):
            raise ValueError(field)

    if site.is_symlink() or not site.is_dir():
        raise ValueError("Expected a site directory")
    files = []
    for path in sorted(site.rglob("*")):
        if path.is_symlink() or path.name.startswith("."):
            raise ValueError(f"Unexpected link or hidden path: {path}")
        if path.is_dir():
            continue
        if not path.is_file() or path.stat().st_nlink != 1 or path.stat().st_size > 25 * 1024**2:
            raise ValueError(f"Invalid static file: {path}")
        files.append(path)

    app = site / "legislation-linter"
    manifest = json.loads((app / "data/manifest.json").read_text())
    if manifest["stare_date"] != "demonstrative" or manifest["acte"] != 4:
        raise ValueError("Expected the four-act fixture dataset")
    html = (app / "index.html").read_text()
    endpoint = "/legislation-linter/api/rewrite"
    if (
        "https://projects-dev.cristian-nichifor.com" + endpoint not in html
        or "https://projects.cristian-nichifor.com" + endpoint in html
    ):
        raise ValueError("Expected the preview rewrite endpoint")
    for name in ("worker.js", "bundle.zip", "data/index.json", "sw.js"):
        if not (app / name).stat().st_size:
            raise ValueError(name)
    output.mkdir()
    archive = output / "candidate.tar.gz"
    with tarfile.open(archive, "x:gz") as payload:
        for path in files:
            payload.add(path, arcname=path.relative_to(site), recursive=False)
    metadata = {
        "schema": 1,
        "repository": REPOSITORY,
        "source_ref": env["GITHUB_REF"],
        "commit": sha,
        "artifact_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
        "gate": "staging",
        "run_id": env["GITHUB_RUN_ID"],
        "run_attempt": env["GITHUB_RUN_ATTEMPT"],
    }
    (output / "candidate.json").write_text(json.dumps(metadata, indent=2) + "\n")


if __name__ == "__main__":
    package(Path(sys.argv[1]), Path(sys.argv[2]))
