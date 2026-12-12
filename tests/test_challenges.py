from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from illusionaudio import build_challenge, validate_challenge

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("positives", "negatives", "expected_config"),
    [
        (["pos1.wav"], ["neg1.wav", "neg2.wav"], "3-choose-1"),
        (["pos1.wav", "pos2.wav"], ["neg1.wav"], "3-choose-2"),
        (["pos1.wav"], ["neg1.wav", "neg2.wav", "neg3.wav"], "4-choose-1"),
        (["pos1.wav", "pos2.wav"], ["neg1.wav", "neg2.wav"], "4-choose-2"),
    ],
)
def test_supported_challenge_configurations_have_valid_exact_subsets(
    positives,
    negatives,
    expected_config,
):
    challenge = build_challenge("ref.wav", positives, negatives, seed=23)

    assert challenge["configuration"] == expected_config
    assert len(challenge["options"]) == len(positives) + len(negatives)
    assert len(challenge["answer_labels"]) == len(positives)
    assert validate_challenge(challenge) == []


def test_four_choose_two_challenge_supports_explicit_decoy_role():
    challenge = build_challenge(
        "ref.wav",
        ["pos1.wav", "pos2.wav"],
        ["hard_neg.wav"],
        seed=23,
        decoy="decoy.wav",
    )

    assert challenge["configuration"] == "4-choose-2"
    assert len(challenge["options"]) == 4
    assert len(challenge["answer_labels"]) == 2
    roles = [option["role"] for option in challenge["options"]]
    assert roles.count("positive") == 2
    assert roles.count("decoy") == 1
    assert roles.count("negative") == 1
    assert validate_challenge(challenge) == []


def test_challenge_rejects_three_of_four_answers():
    with pytest.raises(ValueError, match="cardinality"):
        build_challenge(
            "ref.wav",
            ["pos1.wav", "pos2.wav", "pos3.wav"],
            ["neg1.wav"],
            seed=23,
        )


@pytest.mark.parametrize(
    ("positives", "negatives", "message"),
    [
        ([], ["neg1.wav", "neg2.wav", "neg3.wav"], "cardinality"),
        (["pos1.wav"], ["neg1.wav"], "option count"),
        (["pos1.wav", "pos2.wav"], ["neg1.wav", "neg2.wav", "neg3.wav"], "option count"),
    ],
)
def test_challenge_rejects_unsupported_shapes(positives, negatives, message):
    with pytest.raises(ValueError, match=message):
        build_challenge("ref.wav", positives, negatives, seed=23)


def test_challenge_rejects_duplicate_and_reference_paths():
    with pytest.raises(ValueError, match="duplicate"):
        build_challenge(
            "ref.wav",
            ["pos1.wav"],
            ["./pos1.wav", "neg2.wav"],
            seed=23,
        )

    with pytest.raises(ValueError, match="reference-identical"):
        build_challenge(
            "ref.wav",
            ["pos1.wav"],
            ["ref.wav", "neg2.wav"],
            seed=23,
        )


def test_challenge_shuffle_is_deterministic_per_seed():
    first = build_challenge(
        "ref.wav",
        ["pos1.wav", "pos2.wav"],
        ["neg1.wav", "neg2.wav"],
        seed=23,
    )
    repeated = build_challenge(
        "ref.wav",
        ["pos1.wav", "pos2.wav"],
        ["neg1.wav", "neg2.wav"],
        seed=23,
    )

    assert first == repeated
    orders = {
        tuple(option["audio"] for option in build_challenge(
            "ref.wav",
            ["pos1.wav", "pos2.wav"],
            ["neg1.wav", "neg2.wav"],
            seed=seed,
        )["options"])
        for seed in range(1, 20)
    }
    assert len(orders) > 1


def test_validate_challenge_reports_manifest_violations():
    base = build_challenge(
        "ref.wav",
        ["pos1.wav", "pos2.wav"],
        ["neg1.wav", "neg2.wav"],
        seed=23,
    )

    corrupted_answers = copy.deepcopy(base)
    corrupted_answers["answer_labels"] = ["A"]
    assert validate_challenge(corrupted_answers)

    three_of_four = copy.deepcopy(base)
    for option in three_of_four["options"][:3]:
        option["role"] = "positive"
        option["is_answer"] = True
    three_of_four["options"][3]["role"] = "negative"
    three_of_four["options"][3]["is_answer"] = False
    three_of_four["answer_labels"] = ["A", "B", "C"]
    three_of_four["answer_cardinality"] = 3
    three_of_four["configuration"] = "4-choose-3"
    errors = validate_challenge(three_of_four)
    assert any("cardinality" in error for error in errors)


def test_build_and_validate_challenge_cli_with_bundled_spec(tmp_path):
    manifest_path = tmp_path / "challenge.json"

    built = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "build_challenge.py"),
            "--spec",
            str(REPO_ROOT / "examples" / "challenge_spec.json"),
            "--base-dir",
            str(REPO_ROOT),
            "--check-files",
            "--output",
            str(manifest_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert built.returncode == 0, built.stderr
    assert manifest_path.exists()

    validated = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "validate_challenge.py"),
            str(manifest_path),
            "--base-dir",
            str(REPO_ROOT),
            "--check-files",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert validated.returncode == 0, validated.stderr
    assert "Valid challenge:" in validated.stdout

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["answer_labels"] = []
    broken_path = tmp_path / "broken.json"
    broken_path.write_text(json.dumps(manifest), encoding="utf-8")
    rejected = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "validate_challenge.py"),
            str(broken_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert rejected.returncode == 1
    assert "Error:" in rejected.stderr
    assert "Traceback" not in rejected.stderr
