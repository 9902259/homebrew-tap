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
KIRO_CREW_REPO = "kirodotdev/KiroCrew"
KIRO_IDE = "https://prod.download.desktop.kiro.dev"
KIRO_CLI = "https://desktop-release.q.us-east-1.amazonaws.com"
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



def checked_asset(release, name):
    asset = next(asset for asset in release["assets"] if asset["name"] == name)
    digest = asset["digest"]
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
        raise ValueError(f"Missing SHA-256 for {name}")
    return digest.removeprefix("sha256:")


def replace_arch_sha(recipe, arch, checksum):
    pattern = rf'^(\s*{arch}:\s*|  sha256 {arch}:\s*)"[a-f0-9]{{64}}"(,?)$'
    recipe, count = re.subn(pattern, lambda m: f'{m[1]}"{checksum}"{m[2]}', recipe, flags=re.MULTILINE)
    if count != 1:
        raise ValueError(f"Expected one {arch} SHA-256 stanza")
    return recipe


def update_kiro_ide(downloads, updates):
    path = Path("Casks/kiro.rb")
    recipe = path.read_text()
    releases = {}
    for arch in ("arm64", "x64"):
        metadata = downloads / f"kiro-{arch}.json"
        fetch(f"{KIRO_IDE}/stable/metadata-dmg-darwin-{arch}-stable.json", metadata)
        data = json.loads(metadata.read_text())
        version = data["currentRelease"]
        version_parts(version, 3)
        releases[arch] = (version, data)
    version = releases["arm64"][0]
    if version != releases["x64"][0]:
        print("Kiro IDE architecture rollout not yet synchronized")
        return
    if not newer(version, cask_version(recipe), 3):
        return
    # The upstream feed gives the download URL but no SHA-256. Cross-check
    # against Homebrew's independently pinned per-architecture cask checksums.
    upstream = downloads / "kiro-upstream.rb"
    fetch("https://raw.githubusercontent.com/Homebrew/homebrew-cask/main/Casks/k/kiro.rb", upstream)
    upstream_recipe = upstream.read_text()
    if cask_version(upstream_recipe) != version:
        print("Waiting for Homebrew's Kiro IDE checksums")
        return
    for arch, label in (("arm64", "arm"), ("x64", "intel")):
        name = f"kiro-ide-{version}-stable-darwin-{arch}.dmg"
        url = f"{KIRO_IDE}/releases/stable/darwin-{arch}/signed/{version}/{name}"
        data = releases[arch][1]
        entry = next(x["updateTo"] for x in data["releases"] if x["updateTo"]["version"] == version)
        if entry["url"] != url:
            raise ValueError("Kiro IDE download URL changed")
        match = re.search(rf'\b{label}:\s*"([a-f0-9]{{64}})"', upstream_recipe)
        if not match:
            raise ValueError(f"Missing Homebrew checksum for Kiro {arch}")
        archive = downloads / name
        fetch(url, archive)
        if sha256(archive) != match[1]:
            raise ValueError(f"Kiro {arch} checksum mismatch")
        recipe = replace_arch_sha(recipe, label, match[1])
    updates[path] = replace_field(recipe, "version", version)


def update_kiro_cli(downloads, updates):
    path = Path("Casks/kiro-cli.rb")
    recipe = path.read_text()
    metadata = downloads / "kiro-cli.json"
    fetch(f"{KIRO_CLI}/latest/manifest.json", metadata)
    release = json.loads(metadata.read_text())
    version = release["version"]
    if not newer(version, cask_version(recipe), 3):
        return
    name = "kirocli-universal-darwin.zip"
    asset = next(x for x in release["packages"] if x["download"] == f"{version}/{name}")
    archive = downloads / name
    fetch(f"{KIRO_CLI}/{version}/{name}", archive)
    checksum = sha256(archive)
    if checksum != asset["sha256"]:
        raise ValueError("Kiro CLI checksum mismatch")
    with ZipFile(archive) as bundle:
        if not bundle.getinfo("kirocli/bin/kiro-cli").file_size:
            raise ValueError("Kiro CLI binary missing")
    updates[path] = replace_field(replace_field(recipe, "version", version), "sha256", checksum)


def update_kiro_crew(downloads, updates):
    release = latest_release(KIRO_CREW_REPO)
    version = release["tag_name"].removeprefix("v")
    paths = [Path("Casks/kirocrew.rb"), Path("Formula/kirocrew-gateway.rb")]
    recipes = [path.read_text() for path in paths]
    if not any(newer(version, cask_version(recipe), 3) for recipe in recipes):
        return
    if any(newer(cask_version(recipe), version, 3) for recipe in recipes):
        raise ValueError("Refusing to downgrade a Kiro Crew package")
    for index, recipe in enumerate(recipes):
        if not newer(version, cask_version(recipe), 3):
            continue
        if index == 0:
            name = f"KiroCrew-{version}-universal.dmg"
            digest = checked_asset(release, name)
            archive = downloads / name
            fetch(f"https://github.com/{KIRO_CREW_REPO}/releases/download/v{version}/{name}", archive)
            if sha256(archive) != digest:
                raise ValueError("Kiro Crew DMG checksum mismatch")
            recipe = replace_field(recipe, "sha256", digest)
        else:
            digests = []
            for arch in ("arm64", "x86_64"):
                name = f"kirocrew-{version}-py3-none-macosx_11_0_{arch}.whl"
                digest = checked_asset(release, name)
                archive = downloads / name
                fetch(f"https://github.com/{KIRO_CREW_REPO}/releases/download/v{version}/{name}", archive)
                if sha256(archive) != digest:
                    raise ValueError(f"Kiro Crew wheel checksum mismatch: {arch}")
                with ZipFile(archive) as wheel:
                    if f"kirocrew-{version}.dist-info/METADATA" not in wheel.namelist():
                        raise ValueError("Unexpected Kiro Crew wheel contents")
                digests.append(digest)
            iterator = iter(digests)
            recipe, count = re.subn(r'^    sha256 "[a-f0-9]{64}"$', lambda _: f'    sha256 "{next(iterator)}"', recipe, flags=re.MULTILINE)
            if count != 2:
                raise ValueError("Expected two architecture wheel checksums")
        updates[paths[index]] = replace_field(recipe, "version", version)


def audeze_release_url(version):
    version_parts(version, 3)
    return f"https://d33uvmgxncb29w.cloudfront.net/Audeze_App/Mac/Audeze_{version}.pkg"


def audeze_latest_version():
    # Follow the official download redirect, not the bundle version
    # (the 1.5.79 installer still labels its bundle as 1.0).
    url = subprocess.check_output(
        ["curl", "--fail", "--silent", "--show-error", "--head", "--location",
         "--proto", "=https", "--proto-redir", "=https", "--retry", "3",
         "--max-time", "60", "--output", "/dev/null", "--write-out", "%{url_effective}",
         "https://www.audeze.com/audeze-app-mac"],
        text=True,
    ).strip()
    match = re.fullmatch(r"https://d33uvmgxncb29w\.cloudfront\.net/Audeze_App/Mac/Audeze_(\d+\.\d+\.\d+)\.pkg", url)
    if not match:
        raise ValueError("Unexpected Audeze macOS installer URL")
    return match[1]


def verify_audeze_installer(archive):
    # Audeze does not publish an independent digest on its release page.
    # Require macOS to validate the package's signature and expected signer
    # before recording the digest of a new download.
    result = subprocess.check_output(
        ["pkgutil", "--check-signature", str(archive)], text=True
    )
    if not re.search(r"(?mi)^\s*Status: signed by (?:a developer certificate issued by Apple for distribution|a certificate trusted by macOS)\s*$", result):
        raise ValueError("Audeze installer signature is not trusted")
    if not re.search(r"(?m)^\s*1\.\s+Developer ID Installer: Audeze LLC \(M24FNXYA3D\)\s*$", result):
        raise ValueError("Unexpected Audeze package signer")


def update_audeze(downloads, updates):
    path = Path("Casks/audeze.rb")
    recipe = path.read_text()
    version = audeze_latest_version()
    if not newer(version, cask_version(recipe), 3):
        return
    url = audeze_release_url(version)
    expected = '  url "https://d33uvmgxncb29w.cloudfront.net/Audeze_App/Mac/Audeze_#{version}.pkg",'
    if expected not in recipe:
        raise ValueError("Audeze cask URL changed")
    archive = downloads / f"Audeze_{version}.pkg"
    fetch(url, archive)
    verify_audeze_installer(archive)
    updates[path] = replace_field(replace_field(recipe, "version", version), "sha256", sha256(archive))


def update_rabbit_os3(downloads, updates):
    path = Path("Casks/rabbit-os3.rb")
    recipe = path.read_text()
    page = downloads / "rabbit-os3.html"
    fetch("https://www.rabbit.tech/os3", page)
    match = re.search(
        r'https://os3-app\.rabbit\.tech/mac/rabbit-OS3-(\d+\.\d+\.\d+)-mac-universal\.dmg"',
        page.read_text(),
    )
    if not match:
        raise ValueError("Missing rabbit OS3 universal macOS download")
    version = match[1]
    if not newer(version, cask_version(recipe), 3):
        return
    url = match[0].rstrip('"')
    template = url.replace(version, "#{version}")
    if f'  url "{template}"' not in recipe:
        raise ValueError("rabbit OS3 cask URL changed")
    archive = downloads / "rabbit-os3.dmg"
    fetch(url, archive)
    subprocess.run(["hdiutil", "verify", archive], check=True)
    updates[path] = replace_field(replace_field(recipe, "version", version), "sha256", sha256(archive))


def main():
    updates = {}
    with TemporaryDirectory(prefix="homebrew-package-update-") as directory:
        downloads = Path(directory)
        update_cli(downloads, updates)
        update_desktop(downloads, updates)
        update_freefall(downloads, updates)
        update_fonts(downloads, updates)
        update_kiro_ide(downloads, updates)
        update_kiro_cli(downloads, updates)
        update_kiro_crew(downloads, updates)
        update_audeze(downloads, updates)
        update_rabbit_os3(downloads, updates)

    for path, recipe in updates.items():
        path.write_text(recipe)
        print(f"Updated {path}")
    if not updates:
        print("All packages are up to date")


if __name__ == "__main__":
    main()
