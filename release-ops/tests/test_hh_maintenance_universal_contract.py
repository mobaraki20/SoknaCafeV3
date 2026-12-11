#!/usr/bin/env python3
"""HH Local-only Maintenance version-contract regression.

Checks the *actual immutable ZIP*, not a copied sample manifest.
A green result proves version-range contract only; it cannot prove that
a future binary implements the required recovery/backup/slot APIs.
"""
from __future__ import annotations

import argparse
import json
import re
import zipfile
from pathlib import Path

VERSION = re.compile(r"^[0-9]+(?:\.[0-9]+){1,3}$")
VERSION_KEYS = ("maintenance_supervisor_min", "update_engine_min")
FORBIDDEN_KEYS = {
    "maintenance_supervisor_exact", "maintenance_supervisor_max",
    "maintenance_supervisor_version", "maintenance_supervisor_allowed_versions",
    "update_engine_exact", "update_engine_max", "update_engine_version",
    "update_engine_allowed_versions",
}


def parse_version(value: str) -> tuple[int, ...]:
    if not isinstance(value, str) or not VERSION.fullmatch(value):
        raise ValueError(f"INVALID_VERSION_SYNTAX:{value!r}")
    return tuple(int(x) for x in value.split(".")) + (0,) * (4 - len(value.split(".")))


def allows_version(actual: str, minimum: str) -> bool:
    """Emulate the numeric minimum-version part of the .NET preflight."""
    return parse_version(actual) >= parse_version(minimum)


def inspect(path: Path) -> dict:
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("CORRUPT_OUTER_ARCHIVE")
        if set(archive.namelist()) != {"release-set.json", "artifacts/local/web.zip"}:
            raise ValueError("INVALID_LOCAL_ONLY_ARCHIVE_SHAPE")
        manifest = json.loads(archive.read("release-set.json"))

    if manifest.get("release_type") != "local_only":
        raise ValueError("UNEXPECTED_RELEASE_TYPE")
    requirements = manifest.get("requirements")
    if not isinstance(requirements, dict):
        raise ValueError("REQUIREMENTS_MISSING")
    if FORBIDDEN_KEYS.intersection(requirements):
        raise ValueError("MAINTENANCE_EXACT_OR_UPPER_VERSION_PIN_FOUND")
    if set(requirements).difference(set(VERSION_KEYS) | {
        "backup_recovery_engine_min", "public_maintenance_kernel_min",
    }):
        raise ValueError("UNKNOWN_VERSION_REQUIREMENTS_CHECK_UNIVERSALITY")
    for key in VERSION_KEYS:
        value = requirements.get(key)
        parse_version(value)
        if value != "0.3.29":
            # If genuine future capability requirements require changing the
            # minimum, this test and release qualification need conscious revision.
            raise ValueError(f"UNEXPECTED_HH_MINIMUM:{key}:{value}")

    scenarios = [
        ("0.3.28", "0.3.34", False),
        ("0.3.29", "0.3.29", True),
        ("0.3.30", "0.3.31", True),
        ("0.3.31", "0.3.31", True),
        ("0.3.32", "0.3.33", True),
        ("0.3.33", "0.3.34", True),
        ("0.3.34", "0.3.33", True),
        ("0.4.0", "0.4.0", True),
        ("1.0.0", "1.0.0", True),
        ("0.3.34", "0.3.28", False),
    ]
    for supervisor, engine, expected in scenarios:
        actual = (allows_version(supervisor, requirements["maintenance_supervisor_min"])
                  and allows_version(engine, requirements["update_engine_min"]))
        if actual is not expected:
            raise ValueError(f"MAINTENANCE_VERSION_MATRIX_FAILED:{supervisor}/{engine}")

    baselines = manifest.get("supported_baselines")
    if not isinstance(baselines, list) or len(baselines) != 1:
        raise ValueError("EXACT_LOCAL_HB_BASELINE_REQUIRED")
    baseline = baselines[0].get("local") or {}
    if baseline.get("managed_tree_sha256") != (
        "55a51530640f8805910efa22738dfaa8c8d16abc7ca8606c302e339878ec01a0"
    ):
        raise ValueError("HISTORICAL_HB_TREE_DRIFT")
    return {
        "status": "PASS_VERSION_RANGE_CONTRACT_ONLY",
        "local_source_baseline": "231HB exact managed-tree SHA256",
        "maintenance_supervisor_min": requirements["maintenance_supervisor_min"],
        "update_engine_min": requirements["update_engine_min"],
        "version_scenarios": len(scenarios),
        "max_maintenance_version": None,
        "specific_maintenance_release_pinned": False,
        "physical_preflight_verified": False,
        "future_runtime_capability_verified": False,
        "hh_activation_verified_by_this_test": False,
        "production_authorized": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(inspect(args.archive), indent=2, sort_keys=True))
