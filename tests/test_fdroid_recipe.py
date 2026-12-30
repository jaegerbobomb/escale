"""S101 — the F-Droid recipe (packaging/fdroid) kept in step with the repository."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
FDROID = ROOT / "packaging" / "fdroid"
RECIPE = FDROID / "metadata" / "io.github.jaegerbobomb.Escale.yml"


def version_code(version: str) -> int:
    """F-Droid's version code of a version: ``0.119.1`` is ``119001``."""
    major, minor, patch = (int(n) for n in version.split("."))
    assert minor < 1000 and patch < 1000, version
    return major * 1_000_000 + minor * 1_000 + patch


def _srclibs() -> list[tuple[str, str, str]]:
    lines = (FDROID / "srclibs.txt").read_text().splitlines()
    return [tuple(line.split()) for line in lines if line and not line.startswith("#")]  # type: ignore[misc]


def test_the_version_code_follows_version() -> None:
    """F-Droid reads each tag's version code from build_number (UpdateCheckData): it
    must be VERSION's, so that every release has a higher one."""
    android = tomllib.loads((ROOT / "packaging" / "android" / "pyproject.toml").read_text())
    version = (ROOT / "VERSION").read_text().strip()
    assert android["tool"]["flet"]["build_number"] == version_code(version)


def test_the_recipe_lists_the_srclibs_the_trial_clones() -> None:
    recipe = yaml.safe_load(RECIPE.read_text())
    [build] = recipe["Builds"]
    assert build["srclibs"] == [f"{name}@{revision}" for name, _, revision in _srclibs()]
    for name, repository, _ in _srclibs():
        if name == "flutter":  # fdroiddata has its own
            continue
        declared = yaml.safe_load((FDROID / "srclibs" / f"{name}.yml").read_text())
        assert declared == {"RepoType": "git", "Repo": repository}, name


def test_the_recipe_s_versions_agree() -> None:
    recipe = yaml.safe_load(RECIPE.read_text())
    [build] = recipe["Builds"]
    assert build["versionCode"] == version_code(build["versionName"])
    assert build["commit"] == f"v{build['versionName']}"
    assert recipe["CurrentVersionCode"] == version_code(recipe["CurrentVersion"])
    pattern = recipe["UpdateCheckData"].split("|")[1]
    pyproject = (ROOT / "packaging" / "android" / "pyproject.toml").read_text()
    assert re.search(pattern, pyproject) is not None


def test_the_build_runs_the_trial_s_script() -> None:
    """The recipe and the CI's trial run the same build, packaging/fdroid/build.sh."""
    recipe = yaml.safe_load(RECIPE.read_text())
    [build] = recipe["Builds"]
    assert "packaging/fdroid/build.sh" in build["build"]
    trial = (ROOT / ".github" / "workflows" / "fdroid-trial.yml").read_text()
    assert "packaging/fdroid/build.sh" in trial
