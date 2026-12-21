import hashlib
import io
import json
import plistlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from generate import BUNDLE, REPO, generate, write_source


def fixture(build="83", extra=None, **changes):
    plist = dict(CFBundleIdentifier=BUNDLE, CFBundleVersion=build,
                 CFBundleShortVersionString="1.1.0", MinimumOSVersion="15.0",
                 NSCameraUsageDescription="Scan a receipt.")
    plist.update(changes)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as ipa:
        ipa.writestr("Payload/Runner.app/Info.plist", plistlib.dumps(plist, fmt=plistlib.FMT_BINARY))
        if extra:
            ipa.writestr("Payload/Runner.app/" + extra, b"test")
    data = buffer.getvalue()
    asset = dict(name="Tabby.ipa", size=len(data), state="uploaded",
                 digest="sha256:" + hashlib.sha256(data).hexdigest(),
                 browser_download_url=f"https://github.com/{REPO}/releases/download/v1.1.0%2B{build}/Tabby.ipa")
    release = dict(tag_name=f"v1.1.0+{build}", draft=False, prerelease=False,
                   published_at="2026-12-21T02:25:29Z", assets=[asset])
    return release, lambda url, limit: data


class FeedTests(unittest.TestCase):
    def test_metadata_and_embedded_framework(self):
        app = generate(*fixture(extra="Frameworks/App.framework/_CodeSignature/CodeResources"))["apps"][0]
        version, = app["versions"]
        self.assertEqual((version["version"], version["buildVersion"]), ("1.1.0", "83"))
        self.assertEqual(version["minOSVersion"], "15.0")
        self.assertEqual(version["date"], "2026-12-21")
        self.assertEqual(app["appPermissions"]["privacy"], {"NSCameraUsageDescription": "Scan a receipt."})
        self.assertEqual(app["downloadURL"], version["downloadURL"])
        self.assertEqual(app["size"], version["size"])

    def test_non_public_or_missing(self):
        release, download = fixture()
        for change in [dict(draft=True), dict(prerelease=True), dict(tag_name="latest"),
                       dict(assets=[]), dict(assets=release["assets"] * 2)]:
            with self.assertRaises(ValueError):
                generate(release | change, download)

    def test_bad_asset(self):
        for change in [dict(digest="invalid"), dict(size=1), dict(state="new"),
                       dict(browser_download_url="https://example.org/Tabby.ipa")]:
            release, download = fixture()
            release["assets"][0].update(change)
            with self.assertRaises(ValueError):
                generate(release, download)

    def test_mismatched_identity(self):
        for change in [dict(CFBundleIdentifier="other"), dict(CFBundleShortVersionString="1.2.0"),
                       dict(CFBundleVersion="99"), dict(extra="PlugIns/Widget.appex/Info.plist"),
                       dict(extra="_CodeSignature/CodeResources")]:
            with self.assertRaises(ValueError):
                generate(*fixture(**change))

    def test_new_build_same_version_and_rollback_guard(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source.json"
            first = generate(*fixture())
            second = generate(*fixture("84"))
            write_source(path, first)
            write_source(path, second)
            write_source(path, second)
            with self.assertRaises(ValueError):
                write_source(path, first)
            with self.assertRaises(ValueError):
                write_source(path, generate(*fixture("84", NSCameraUsageDescription="Different")))
            self.assertEqual(json.loads(path.read_text()), second)
