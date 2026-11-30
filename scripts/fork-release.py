"""Publish the verified Windows and Apple Silicon Core archives."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tomllib


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True).strip()


def publish():
    repo = os.environ["GITHUB_REPOSITORY"]
    commit = os.environ["GITHUB_SHA"]
    branch = os.environ["GITHUB_REF_NAME"]
    with Path("crates/herdr-core/Cargo.toml").open("rb") as cargo:
        version = tomllib.load(cargo)["package"]["version"]
    tag = f"fork-v{version}"
    repo_url = f"{os.environ['GITHUB_SERVER_URL']}/{repo}"
    releases_url = f"{repo_url}/releases"
    api = f"repos/{repo}"

    def branch_head():
        return gh("api", f"{api}/git/ref/heads/{branch}", "--jq", ".object.sha")

    if branch_head() != commit:
        print(f"Skipping {tag}: {branch} has moved past {commit}.")
        return

    releases = gh(
        "api", "--paginate", f"{api}/releases?per_page=100",
        "--jq", f'.[] | select(.tag_name == {json.dumps(tag)}) | {{draft, target_commitish}}',
    )
    records = [json.loads(line) for line in releases.splitlines()]
    draft = next(iter(records), None)
    if draft and not draft["draft"]:
        print(f"Skipping {tag}: this version is already published.")
        return
    if draft and draft["target_commitish"] != commit:
        raise RuntimeError(f"Draft {tag} targets a different commit.")

    dist = Path("dist")
    archive_names = {
        "macos-aarch64": "herdr-core-macos-aarch64.tar.gz",
        "windows-x86_64": "herdr-core-windows-x86_64.zip",
    }
    result = subprocess.check_output(
        [sys.executable, "scripts/manifest", str(dist)],
        env={**os.environ, "RELEASE_ARCHIVES_URL": f"{releases_url}/download/{tag}"},
    )
    manifest = json.loads(result)
    if set(manifest["targets"]) != set(archive_names):
        raise RuntimeError("Expected exactly the Windows x64 and Apple Silicon Core packages.")
    files = {dist / name: manifest["targets"][target]["sha256"] for target, name in archive_names.items()}
    sums = dist / "SHA256SUMS"
    sums.write_text("".join(f"{digest}  {path.name}\n" for path, digest in files.items()), encoding="ascii")
    document = dist / "manifest.json"
    document.write_bytes(result)
    installers = {
        "install.sh": ("${HERDR_RELEASES_URL:-https://releases.herdr.dev}", f"${{HERDR_RELEASES_URL:-{releases_url}}}"),
        "install.ps1": ('else { "https://releases.herdr.dev" }', f'else {{ "{releases_url}" }}'),
    }
    for name, (upstream, fork) in installers.items():
        script = (Path("distribution") / name).read_text(encoding="utf-8")
        if upstream not in script:
            raise RuntimeError(f"Could not set the release URL in {name}.")
        (dist / name).write_text(script.replace(upstream, fork, 1), encoding="utf-8")
    for path in (sums, document, *(dist / name for name in installers)):
        files[path] = hashlib.sha256(path.read_bytes()).hexdigest()

    if draft is None:
        print(gh(
            "release", "create", tag, "--repo", repo, "--target", commit, "--draft",
            "--title", f"Herdr Core {version} (xuhuanhello fork)",
            "--notes", (
                "This is an unofficial build from the xuhuanhello fork of [Herdr Core](https://github.com/herdrdev/herdr-core).\n\n"
                f"Windows x64 and Apple Silicon Core from [`{commit[:7]}`]({repo_url}/commit/{commit}). "
                f"[Build run]({repo_url}/actions/runs/{os.environ['GITHUB_RUN_ID']}) · "
                f"[Installation and first signed upgrade]({repo_url}#updating-and-migrating)"
            ),
        ))
    gh("release", "upload", tag, *(str(path) for path in files), "--repo", repo, "--clobber")
    release = json.loads(gh(
        "release", "view", tag, "--repo", repo, "--json", "databaseId,isDraft,targetCommitish",
    ))
    if not release["isDraft"] or release["targetCommitish"] != commit:
        raise RuntimeError(f"Release {tag} is no longer the expected draft.")
    assets = json.loads(gh("api", f"{api}/releases/{release['databaseId']}/assets"))
    uploaded = {asset["name"]: asset["digest"] for asset in assets if asset["state"] == "uploaded"}
    if uploaded != {path.name: f"sha256:{digest}" for path, digest in files.items()}:
        raise RuntimeError(f"Release {tag} has missing, unexpected, or different assets.")
    if branch_head() != commit:
        print(f"Keeping {tag} as a draft: {branch} advanced during the upload.")
        return
    print(gh("release", "edit", tag, "--repo", repo, "--draft=false", "--latest"))


if __name__ == "__main__":
    publish()
