#!/usr/bin/env python3
"""Cribl release and build identity comes from the homelab-contracts catalog."""

import json
import re
import unittest
from pathlib import Path

import yaml

from health_probes_check_mode_support import role_file

ROOT = Path(__file__).resolve().parent.parent
CRIBL_STREAM_DEFAULTS = role_file("roles/cribl_stream") / "defaults" / "main" / "00-install.yml"
RENOVATE_JSON = ROOT / "renovate.json"

# A literal version, build hash, or sha256 digest assigned to a variable
# (not appearing only in a comment or documentation string). Matches
# `key: "4.20.0"`, `key: "cee79842"`, or a 64-hex digest on a non-comment
# line.
_LITERAL_VERSION_HASH_RE = re.compile(
    r'^\s*[A-Za-z0-9_]+:\s*"(?:\d+\.\d+\.\d+|[0-9a-f]{8}|[0-9a-f]{64})"\s*$'
)


def _non_comment_lines(path: Path):
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("#"):
            yield line


class CriblNoLiteralVersionOrHash(unittest.TestCase):
    def test_no_literal_version_hash_or_sha_under_cribl_stream(self):
        for path in sorted(role_file("roles/cribl_stream").rglob("*.yml")):
            for line in _non_comment_lines(path):
                self.assertNotRegex(
                    line,
                    _LITERAL_VERSION_HASH_RE,
                    f"{path} hardcodes a version/hash/sha256 "
                    f"literal ({line.strip()!r}) -- read cribl_version instead "
                    "of declaring a role-local pin.",
                )


class CriblConsumersReadTheSharedCatalog(unittest.TestCase):
    def test_cribl_stream_uses_full_build_id_in_its_url(self):
        defaults = yaml.safe_load(CRIBL_STREAM_DEFAULTS.read_text(encoding="utf-8"))
        self.assertIn("cribl_version", defaults["cribl_stream_version"])
        url = defaults["cribl_stream_tarball_url"]
        self.assertIn("cribl_stream_version.split('-')[0]", url)
        self.assertIn("cribl_stream_version", url)
        self.assertNotIn("latest", url)


class CriblVersionIsNotDuplicatedInRenovate(unittest.TestCase):
    def test_renovate_has_no_separate_cribl_version_manager(self):
        renovate_config = json.loads(RENOVATE_JSON.read_text(encoding="utf-8"))
        managers = renovate_config.get("customManagers", [])
        self.assertFalse(
            any(manager.get("depNameTemplate") == "cribl/cribl" for manager in managers)
        )
        self.assertFalse(
            any("cribl_version" in json.dumps(manager) for manager in managers)
        )


if __name__ == "__main__":
    unittest.main()
