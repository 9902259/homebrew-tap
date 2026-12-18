"""Check the tap's upstream releases and update their Homebrew definitions."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

CLI_RELEASE = "https://github.com/krakenfx/kraken-cli/archive/refs/tags/"
DESKTOP_RELEASE = "https://desktop-downloads.kraken.com/latest"
FREEFALL_REPO = "walidboulanouar/freefall"
OPENMONO_REPO = "anomalyco/openmono"
FONTS = {
    "font-openmono": "OpenMono",
    "font-openmono-kinky": "OpenMonoKinky",
    "font-openmono-nerd": "OpenMonoNerd",
}


def latest_release(repo):
    release = subprocess.check_output(
        ["gh", "api", f"repos/{repo}/releases/latest"]
    )
    return json.loads(release)


def fetch(url, destination):
    subprocess.run(
        [
            "curl", "--fail", "--silent", "--show-error", "--location",
            "--proto", "=https", "--proto-redir", "=https",
            "--retry", "3", "--max-time", "300", "--output", destination, url,
        ],
        check=True,
    )


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def version_parts(version, components):
    if not re.fullmatch(rf"[0-9]+(?:\.[0-9]+){{{components - 1}}}", version):
        raise ValueError(f"Unexpected release version: {version!r}")
    return tuple(map(int, version.split(".")))


def newer(version, current, components):
    return version_parts(version, components) > version_parts(current, components)


def replace_field(recipe, field, value):
    pattern = rf'^  {field} "[^"\n]+"$'
    result, count = re.subn(
        pattern, lambda _: f'  {field} "{value}"', recipe, flags=re.MULTILINE
    )
    if count != 1:
        raise ValueError(f"Expected one {field} stanza, found {count}")
    return result


def cask_version(recipe):
    return re.search(r'^  version "([^"]+)"$', recipe, re.MULTILINE)[1]


def update_cli(downloads, updates):
    path = Path("Formula/kraken.rb")
    recipe = path.read_text()
    current = re.search(
        rf'^  url "{re.escape(CLI_RELEASE)}v([^"]+)\.tar\.gz"$',
        recipe,
        re.MULTILINE,
    )[1]
    version = latest_release("krakenfx/kraken-cli")["tag_name"].removeprefix("v")
    if not newer(version, current, 3):
        return

    url = f"{CLI_RELEASE}v{version}.tar.gz"
    archive = downloads / "kraken-source.tar.gz"
    fetch(url, archive)
    updates[path] = replace_field(replace_field(recipe, "url", url), "sha256", sha256(archive))


def update_desktop(downloads, updates):
    path = Path("Casks/kraken-desktop.rb")
    recipe = path.read_text()
    metadata = downloads / "kraken-desktop.json"
    fetch(f"{DESKTOP_RELEASE}.json", metadata)
    release = json.loads(metadata.read_text())
    version = release["version"]
    if not newer(version, cask_version(recipe), 3):
        return

    asset = release["files"]["macos"]
    name = "kraken-universal-apple-darwin.zip"
    if asset["filename"] != name or f'  url "{DESKTOP_RELEASE}/{name}"' not in recipe:
        raise ValueError("Kraken Desktop archive name or cask URL changed")
    archive = downloads / name
    fetch(f"{DESKTOP_RELEASE}/{name}", archive)
    if sha256(archive) != asset["sha256"]:
        raise ValueError("Kraken Desktop archive does not match the release manifest")
    with ZipFile(archive) as installer:
        if installer.getinfo("Kraken Desktop.pkg").file_size == 0:
            raise ValueError("Kraken Desktop installer is empty")
    # The rolling URL cannot be pinned without breaking installs between updates.
    updates[path] = replace_field(recipe, "version", version)


def update_freefall(downloads, updates):
    path = Path("Casks/freefall.rb")
    recipe = path.read_text()
    release = latest_release(FREEFALL_REPO)
    version = release["tag_name"].removeprefix("v")
    if not newer(version, cask_version(recipe), 3):
        return

    name = "Freefall-macOS.dmg"
    release_url = f"https://github.com/{FREEFALL_REPO}/releases/download"
    url = f"{release_url}/v{version}/{name}"
    url_stanza = f'{release_url}/v#{{version}}/{name}'
    asset = next((asset for asset in release["assets"] if asset["name"] == name), None)
    if asset is None or asset["browser_download_url"] != url or f'  url "{url_stanza}"' not in recipe:
        raise ValueError("Freefall disk image or cask URL changed")

    archive = downloads / name
    fetch(url, archive)
    checksum = sha256(archive)
    if asset.get("digest") != f"sha256:{checksum}":
        raise ValueError(f"{name} does not match the GitHub release digest")
    updates[path] = replace_field(replace_field(recipe, "version", version), "sha256", checksum)


def update_fonts(downloads, updates):
    release = latest_release(OPENMONO_REPO)
    version = release["tag_name"].removeprefix("v")
    assets = {asset["name"]: asset for asset in release["assets"]}
    for token, family in FONTS.items():
        path = Path(f"Casks/{token}.rb")
        recipe = path.read_text()
        if not newer(version, cask_version(recipe), 2):
            continue

        name = f"{family}-{version}.zip"
        asset = assets[name]
        url = f"https://github.com/{OPENMONO_REPO}/releases/download/v{version}/{name}"
        if asset["browser_download_url"] != url:
            raise ValueError(f"Unexpected release URL for {name}")
        url_stanza = f'https://github.com/{OPENMONO_REPO}/releases/download/v#{{version}}/{family}-#{{version}}.zip'
        if f'  url "{url_stanza}"' not in recipe:
            raise ValueError(f"Unexpected cask URL in {path}")
        archive = downloads / name
        fetch(url, archive)
        checksum = sha256(archive)
        if asset.get("digest") != f"sha256:{checksum}":
            raise ValueError(f"{name} does not match the GitHub release digest")
        fonts = re.findall(r'^  font "([^"]+)"$', recipe, re.MULTILINE)
        with ZipFile(archive) as bundle:
            missing = {font.replace("#{version}", version) for font in fonts} - set(bundle.namelist())
        if not fonts or missing:
            raise ValueError(f"Unexpected font layout in {name}: {sorted(missing)}")
        updates[path] = replace_field(replace_field(recipe, "version", version), "sha256", checksum)


def main():
    updates = {}
    with TemporaryDirectory(prefix="homebrew-package-update-") as directory:
        downloads = Path(directory)
        update_cli(downloads, updates)
        update_desktop(downloads, updates)
        update_freefall(downloads, updates)
        update_fonts(downloads, updates)

    for path, recipe in updates.items():
        path.write_text(recipe)
        print(f"Updated {path}")
    if not updates:
        print("All packages are up to date")


if __name__ == "__main__":
    main()
