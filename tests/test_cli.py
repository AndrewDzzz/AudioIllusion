from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from illusionaudio.challenges import main as challenge_cli_main
from illusionaudio.decoy import main as decoy_cli_main

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_end_to_end_local_workflow_render_decoy_build_and_validate(tmp_path):
    illusion_path = tmp_path / "illusion_rand.wav"
    decoy_path = tmp_path / "decoy.wav"
    manifest_path = tmp_path / "challenge_4c2.json"

    render_run = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "render_illusion.py"),
            str(REPO_ROOT / "input_1.wav"),
            str(illusion_path),
            "--randomized",
            "--seed",
            "20260725",
            "--item-id",
            "input_1",
            "--variant-index",
            "1",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert render_run.returncode == 0, render_run.stderr
    assert illusion_path.exists()

    decoy_run = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "render_decoy.py"),
            str(REPO_ROOT / "input_1.wav"),
            str(decoy_path),
            "--seed",
            "20260725",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert decoy_run.returncode == 0, decoy_run.stderr
    assert decoy_path.exists()

    build_run = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "build_challenge.py"),
            "--reference",
            str(REPO_ROOT / "input_1.wav"),
            "--positive",
            str(REPO_ROOT / "input_1-safe-sws.wav"),
            "--positive",
            str(illusion_path),
            "--decoy",
            str(decoy_path),
            "--negative",
            str(REPO_ROOT / "example" / "input_3_sws.wav"),
            "--seed",
            "20260725",
            "--challenge-id",
            "smoke-4-choose-2",
            "--check-files",
            "--output",
            str(manifest_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert build_run.returncode == 0, build_run.stderr

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["configuration"] == "4-choose-2"
    assert len(manifest["answer_labels"]) == 2
    assert any(option["role"] == "decoy" for option in manifest["options"])

    validate_run = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "validate_challenge.py"),
            str(manifest_path),
            "--check-files",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert validate_run.returncode == 0, validate_run.stderr
    assert "Valid challenge: smoke-4-choose-2" in validate_run.stdout


def test_package_cli_entry_points_run_offline(tmp_path, example_wav):
    decoy_path = tmp_path / "entry-decoy.wav"
    manifest_path = tmp_path / "entry-challenge.json"

    assert decoy_cli_main([str(example_wav), str(decoy_path), "--seed", "7"]) == 0
    assert decoy_path.exists()

    assert (
        challenge_cli_main(
            [
                "build",
                "--spec",
                str(REPO_ROOT / "examples" / "challenge_spec.json"),
                "--base-dir",
                str(REPO_ROOT),
                "--check-files",
                "--output",
                str(manifest_path),
            ]
        )
        == 0
    )
    assert (
        challenge_cli_main(
            [
                "validate",
                str(manifest_path),
                "--base-dir",
                str(REPO_ROOT),
                "--check-files",
            ]
        )
        == 0
    )
