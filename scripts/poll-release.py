"""Poll the latest approved cPanel release. Run under the hosting account's cron."""
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tempfile
import time
from urllib.request import Request, urlopen
from zipfile import ZipFile

STATE = Path.home() / ".intellipartners-releases"
API_FILES = {"api_backend/" + name for name in
             ("app.py", "passenger_wsgi.py", "lead_jobs.py", "requirements.txt")}


def github(url, token, binary=False):
    req = Request(url, headers={"Accept": "application/octet-stream" if binary else "application/vnd.github+json",
                                "User-Agent": "intellipartners-release-poller"})
    if token:
        # GitHub redirects asset downloads to signed URLs on another host.
        req.add_unredirected_header("Authorization", "Bearer " + token)
    return urlopen(req, timeout=60)


def unpack(archive, directory, revision):
    with ZipFile(archive) as bundle:
        entries = bundle.infolist()
        if sum(entry.file_size for entry in entries) > 128 * 1024 * 1024:
            raise ValueError("Release exceeds unpacked size limit")
        seen = set()
        for entry in entries:
            path = PurePosixPath(entry.filename)
            if path.is_absolute() or ".." in path.parts or "\\" in entry.filename:
                raise ValueError("Unsafe release path")
            if entry.is_dir():
                continue
            name = str(path)
            if name in seen:
                raise ValueError("Duplicate release file")
            seen.add(name)
            if name not in API_FILES | {"REVISION"} and path.parts[0] != "dist":
                raise ValueError("Unexpected release file")
            output = directory / path
            output.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(entry) as src, output.open("xb") as dest:
                shutil.copyfileobj(src, dest)
        if not API_FILES.union({"REVISION", "dist/index.html"}) <= seen:
            raise ValueError("Incomplete release")
        if (directory / "REVISION").read_text().strip() != revision:
            raise ValueError("Revision mismatch")


def verify(site, expected, revision):
    for attempt in range(6):
        try:
            with urlopen(f"{site}/api/health", timeout=15) as response:
                data = json.load(response)
            with urlopen(f"{site}/?release={revision}", timeout=15) as response:
                actual = response.read(len(expected) + 1)
            if data.get("ok") is True and data.get("service") == "intellipartners-python-api" and actual == expected:
                return
        except (OSError, ValueError):
            pass
        if attempt < 5:
            time.sleep(4)
    raise RuntimeError("Public homepage or API health verification failed")


def poll():
    config = json.loads((STATE / "config.json").read_text())
    repo = config["repository"]
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError("Invalid repository")
    api = f"https://api.github.com/repos/{repo}/releases"
    token = config.get("token", "")
    with github(api + "/latest", token) as response:
        release = json.load(response)
    tag = release["tag_name"]
    match = re.fullmatch(r"cpanel-([0-9a-f]{40})-\d+-\d+", tag)
    if not match or release["draft"] or release["prerelease"]:
        raise ValueError("Latest release is not a published production bundle")
    marker = STATE / "deployed"
    if marker.exists() and marker.read_text().strip() == tag:
        return
    revision = match[1]
    assets = {asset["name"]: int(asset["id"]) for asset in release["assets"]}
    with tempfile.TemporaryDirectory(dir=STATE) as tmp:
        directory = Path(tmp)
        with github(f"{api}/assets/{assets['release.sha256']}", token, True) as response:
            checksum = response.read(256).decode().strip()
        if not re.fullmatch(r"[a-f0-9]{64}  release\.zip", checksum):
            raise ValueError("Invalid checksum manifest")
        archive = directory / "release.zip"
        with github(f"{api}/assets/{assets['release.zip']}", token, True) as response, archive.open("wb") as dest:
            shutil.copyfileobj(response, dest)
        with archive.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        if digest != checksum[:64]:
            raise ValueError("Release checksum mismatch")
        unpack(archive, directory, revision)
        marker.unlink(missing_ok=True)
        subprocess.run(["bash", str(Path(__file__).with_name("deploy-cpanel.sh")), str(directory)], check=True)
        verify(config["site"].rstrip("/"), (directory / "dist/index.html").read_bytes(), revision)
        pending = STATE / "deployed.tmp"
        pending.write_text(tag + "\n")
        pending.replace(marker)
        print("Verified deployment", tag)


if __name__ == "__main__":
    os.umask(0o077)
    with (STATE / "poll.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit(0)
        poll()

