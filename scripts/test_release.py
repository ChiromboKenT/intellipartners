import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

# The poll function is portable. Cron uses Linux flock only at the CLI entry point.
if sys.platform == "win32":
    from types import ModuleType
    sys.modules.setdefault("fcntl", ModuleType("fcntl"))

spec = importlib.util.spec_from_file_location("poller", Path(__file__).with_name("poll-release.py"))
poller = importlib.util.module_from_spec(spec)
spec.loader.exec_module(poller)


class ReleaseTest(unittest.TestCase):
    def test_handoff(self):
        revision = "a" * 40
        tag = f"cpanel-{revision}-1-1"
        bundle = io.BytesIO()
        with ZipFile(bundle, "w") as output:
            for name in poller.API_FILES:
                output.writestr(name, "test")
            output.writestr("REVISION", revision)
            output.writestr("dist/index.html", "test homepage")
        archive = bundle.getvalue()
        manifest = hashlib.sha256(archive).hexdigest() + "  release.zip"
        metadata = dict(tag_name=tag, draft=False, prerelease=False,
                        assets=[dict(name="release.zip", id=1), dict(name="release.sha256", id=2)])
        responses = {"latest": json.dumps(metadata).encode(), "1": archive, "2": manifest.encode()}

        with tempfile.TemporaryDirectory() as tmp, patch.object(poller, "STATE", Path(tmp)), patch.object(
            poller, "github", side_effect=lambda url, *args: io.BytesIO(responses[url.split("/")[-1]])
        ), patch.object(poller.subprocess, "run") as deploy, patch.object(poller, "verify") as verify:
            state = Path(tmp)
            (state / "config.json").write_text(json.dumps(dict(repository="org/app", site="https://example.org")))
            responses["1"] = b"damaged"
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                poller.poll()
            deploy.assert_not_called()
            responses["1"] = archive
            verify.side_effect = RuntimeError("offline")
            with self.assertRaises(RuntimeError):
                poller.poll()
            self.assertFalse((state / "deployed").exists())
            verify.side_effect = None
            poller.poll()
            self.assertEqual((state / "deployed").read_text().strip(), tag)
            verify.assert_called_with("https://example.org", b"test homepage", revision)
            poller.poll()
            self.assertEqual(deploy.call_count, 2)


if __name__ == "__main__":
    unittest.main()
