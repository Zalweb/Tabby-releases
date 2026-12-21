"""Build SideStore metadata only from the latest published Tabby IPA."""
import hashlib
import io
import json
import plistlib
import re
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

REPO = "Zalweb/Tabby-releases"
BASE = f"https://raw.githubusercontent.com/{REPO}/main"
ICON = f"{BASE}/assets/tabby-launcher.png"
SOURCE = f"{BASE}/sidestore.json"
BUNDLE = "com.zalweb.tabby"
MAX_IPA = 256 * 1024 * 1024


def fetch(url, limit):
    request = urllib.request.Request(url, headers={"User-Agent": "Tabby-SideStore"})
    with urllib.request.urlopen(request, timeout=90) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Unexpected download size")
    return data


def generate(release, download=fetch):
    tag = release["tag_name"]
    match = re.fullmatch(r"v(\d+\.\d+\.\d+)\+([1-9]\d*)", tag)
    if not match or release["draft"] or release["prerelease"]:
        raise ValueError("Expected a stable Tabby release")
    version, build = match.groups()
    date = datetime.fromisoformat(release["published_at"].replace("Z", "+00:00"))
    asset, = [item for item in release["assets"] if item["name"] == "Tabby.ipa"]
    url = f"https://github.com/{REPO}/releases/download/{tag.replace('+', '%2B')}/Tabby.ipa"
    if asset["browser_download_url"] != url or asset["state"] != "uploaded":
        raise ValueError("Unexpected IPA asset")
    size = asset["size"]
    if not 0 < size <= MAX_IPA:
        raise ValueError("Invalid IPA size")
    data = download(url, size)
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != size or asset["digest"] != "sha256:" + digest:
        raise ValueError("IPA size or SHA-256 mismatch")

    with zipfile.ZipFile(io.BytesIO(data)) as ipa:
        # Embedded frameworks can carry their own signatures in an unsigned IPA.
        if any(".appex/" in path or path.startswith("Payload/Runner.app/_CodeSignature/")
               for path in ipa.namelist()):
            raise ValueError("Review entitlements before listing signed apps or extensions")
        info, = [item for item in ipa.infolist() if item.filename == "Payload/Runner.app/Info.plist"]
        if info.file_size > 1024 * 1024:
            raise ValueError("Oversized app metadata")
        plist = plistlib.loads(ipa.read(info))
    if (plist["CFBundleIdentifier"], plist["CFBundleShortVersionString"],
            str(plist["CFBundleVersion"])) != (BUNDLE, version, build):
        raise ValueError("IPA identity does not match the release")
    privacy = {key: value for key, value in plist.items() if key.endswith("UsageDescription")}
    current = {
        "version": version,
        "buildVersion": build,
        "date": date.date().isoformat(),
        "downloadURL": url,
        "size": size,
        "sha256": digest,
        "minOSVersion": plist["MinimumOSVersion"],
    }
    return {
        "name": "Tabby",
        "identifier": "com.zalweb.tabby.source",
        "sourceURL": SOURCE,
        "iconURL": ICON,
        "apps": [{
            "name": "Tabby",
            "bundleIdentifier": BUNDLE,
            "developerName": "Zalweb",
            "subtitle": "Keep tabs. Settle up.",
            "localizedDescription": "Split expenses with friends, track shared balances and record payments in Philippine pesos.",
            "iconURL": ICON,
            "appPermissions": {"entitlements": [], "privacy": privacy},
            "versions": [current],
            # Older source readers expect these fields on the app.
            "version": version,
            "versionDate": current["date"],
            "downloadURL": url,
            "size": size,
        }],
        "news": [],
    }


def main():
    path = Path("sidestore.json")
    release = json.loads(fetch(f"https://api.github.com/repos/{REPO}/releases/latest", 1024 * 1024))
    source = generate(release)
    write_source(path, source)


def write_source(path, source):
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))["apps"][0]["versions"][0]
        new = source["apps"][0]["versions"][0]
        if int(new["buildVersion"]) < int(old["buildVersion"]):
            raise ValueError("Refusing a build downgrade")
        if new["buildVersion"] == old["buildVersion"] and new["sha256"] != old["sha256"]:
            raise ValueError("Build number reused with different IPA bytes")
    path.write_text(json.dumps(source, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
