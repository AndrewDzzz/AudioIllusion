from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

REQUIRED_FILES = (
    "README.md",
    "LICENSE",
    "CITATION.cff",
    "RESPONSIBLE_USE.md",
    "SECURITY.md",
    "Makefile",
    "requirements-dev.txt",
    "pyproject.toml",
    "configs/default.json",
    "configs/randomized.json",
    "examples/challenge_spec.json",
    "docs/METHOD.md",
    "docs/PARAMETERS.md",
    "docs/ENVIRONMENT.md",
    "docs/EXAMPLE_AUDIO.md",
)

FORBIDDEN_NAMES = {
    "HANDOFF.md",
    "superpowers",
    "artifacts",
    "RQ1_off_the_shelf",
    "RQ2_human_study",
    "RQ3_challenge_and_ablation",
    "RQ4_adaptive_transcription",
    "checkpoints",
}

IGNORED_DIRS = {
    ".git",
    ".pytest_cache",
    ".ruff_cache",
    "__pycache__",
    "build",
    "dist",
    ".venv",
}

TEXT_SUFFIXES = {
    ".py",
    ".md",
    ".json",
    ".toml",
    ".cff",
    ".txt",
    ".html",
    ".yml",
    ".yaml",
}


def _iter_repo_files() -> list[Path]:
    files: list[Path] = []
    for path in REPO_ROOT.rglob("*"):
        if any(
            part in IGNORED_DIRS or part.endswith(".egg-info")
            for part in path.relative_to(REPO_ROOT).parts
        ):
            continue
        if path.is_file():
            files.append(path)
    return files


def test_required_public_release_documents_exist():
    missing = [rel for rel in REQUIRED_FILES if not (REPO_ROOT / rel).is_file()]
    assert missing == []


def test_repository_contains_no_forbidden_internal_or_experiment_paths():
    offending = [
        str(path.relative_to(REPO_ROOT))
        for path in REPO_ROOT.rglob("*")
        if not any(part in IGNORED_DIRS for part in path.relative_to(REPO_ROOT).parts)
        and FORBIDDEN_NAMES.intersection(path.relative_to(REPO_ROOT).parts)
    ]
    assert offending == []


def test_repository_text_files_contain_no_absolute_workspace_paths_or_tokens():
    forbidden_markers = (
        "/" + "Users/",
        "/" + "home/",
        "C:" + "\\Users\\",
        "gho" + "_",
        "BEGIN PRIVATE " + "KEY",
    )
    hits: list[str] = []
    for path in _iter_repo_files():
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name not in {
            "Makefile",
            "LICENSE",
        }:
            continue
        content = path.read_text(encoding="utf-8")
        for marker in forbidden_markers:
            if marker in content:
                hits.append(f"{path.relative_to(REPO_ROOT)} contains {marker!r}")
    assert hits == []


def test_bundled_audio_examples_remain_small():
    oversized = [
        f"{path.relative_to(REPO_ROOT)} ({path.stat().st_size} bytes)"
        for path in _iter_repo_files()
        if path.suffix.lower() == ".wav" and path.stat().st_size > 512 * 1024
    ]
    assert oversized == []
