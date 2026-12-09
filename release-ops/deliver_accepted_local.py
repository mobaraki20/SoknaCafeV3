"""Materialize a Local delivery from a reviewed Git receipt and an existing ZIP.

Run in the trusted project checkout. Supply the immutable receipt commit and
path selected by the release owner, the intended baseline and the candidate.
The destination is a private delivery directory, never an installation path.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile


def deliver(revision, receipt_path, baseline, candidate, directory):
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("An exact reviewed receipt commit is required")
    raw = subprocess.check_output(["git", "show", f"{revision}:{receipt_path}"])
    receipt = json.loads(raw)
    if (receipt.get("status") != "PASS_EXACT_CONTROLLED_LOCAL_OPERATOR_DELIVERY"
            or receipt.get("controlled_operator_delivery_authorized") is not True):
        raise ValueError("Missing controlled Local delivery approval")
    local = receipt["local"]
    filename = local["delivery_filename"]
    if local["required_baseline"] != baseline:
        raise ValueError("Receipt does not cover requested baseline")
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.zip", filename):
        raise ValueError("Invalid delivery filename")

    directory.mkdir(parents=True, exist_ok=True)
    target = directory / filename
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as staged:
        temp = Path(staged.name)
    try:
        with candidate.open("rb") as source, temp.open("wb") as dest:
            shutil.copyfileobj(source, dest)
        with temp.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != local["sha256"]:
            raise ValueError("Candidate differs from the accepted package")
        with zipfile.ZipFile(temp) as archive:
            manifest = json.loads(archive.read("release-set.json"))
            if (manifest.get("release_type") != "local_only"
                    or manifest.get("for_install") is not True
                    or manifest.get("production_pass") is not True):
                raise ValueError("Archive is not an installable Local update")
        os.link(temp, target)
        return target, digest
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("revision", "receipt_path", "baseline"):
        parser.add_argument(key)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    target, digest = deliver(**vars(args))
    print(digest, target)
