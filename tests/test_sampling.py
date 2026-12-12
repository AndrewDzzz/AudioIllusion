from __future__ import annotations

import json
import subprocess
import sys
from importlib.resources import files
from pathlib import Path

import pytest

from illusionaudio import SinewaveConfig, load_config
from illusionaudio.sampling import sample_sinewave_config

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_randomized_renderer_stays_in_documented_ranges():
    config = sample_sinewave_config(20260725, "example", 1)

    assert 75.0 <= config.low_hz <= 125.0
    assert 2750.0 <= config.high_hz <= 3250.0
    assert config.component_order in {5, 6, 7}
    assert 40.0 <= config.bandwidth_scale <= 60.0
    assert config.decimation_factor in {5, 6, 7}
    assert 270 <= config.frame_length <= 330
    assert 0.25 <= config.frame_advance <= 0.35


def test_sampler_is_deterministic_and_variant_specific():
    first = sample_sinewave_config(20260725, "example", 1)
    repeated = sample_sinewave_config(20260725, "example", 1)
    next_variant = sample_sinewave_config(20260725, "example", 2)

    assert first == repeated
    assert first != next_variant


def test_json_configs_record_canonical_values_and_distributions():
    canonical = load_config(REPO_ROOT / "configs" / "default.json")
    distributions = json.loads(
        (REPO_ROOT / "configs" / "randomized.json").read_text(encoding="utf-8")
    )

    assert canonical == SinewaveConfig()
    assert distributions == {
        "sinewave": {
            "low_hz": {
                "distribution": "uniform",
                "minimum": 75.0,
                "maximum": 125.0,
            },
            "high_hz": {
                "distribution": "uniform",
                "minimum": 2750.0,
                "maximum": 3250.0,
            },
            "component_order": {
                "distribution": "choice",
                "values": [5, 6, 7],
            },
            "bandwidth_scale": {
                "distribution": "uniform",
                "minimum": 40.0,
                "maximum": 60.0,
            },
            "decimation_factor": {
                "distribution": "choice",
                "values": [5, 6, 7],
            },
            "frame_length": {
                "distribution": "integer_uniform",
                "minimum": 270,
                "maximum": 330,
            },
            "frame_advance": {
                "distribution": "uniform",
                "minimum": 0.25,
                "maximum": 0.35,
            },
        },
        "decoy": {
            "low_hz": {
                "distribution": "uniform",
                "minimum": 70.0,
                "maximum": 140.0,
            },
            "high_hz": {
                "distribution": "uniform",
                "minimum": 3200.0,
                "maximum": 4200.0,
            },
            "snr_db": {
                "distribution": "uniform",
                "minimum": 32.0,
                "maximum": 42.0,
            },
        },
    }


def test_packaged_configs_match_repository_configs():
    packaged = files("illusionaudio.configs")

    for name in ("default.json", "randomized.json"):
        assert packaged.joinpath(name).read_text(encoding="utf-8") == (
            REPO_ROOT / "configs" / name
        ).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("case", "message"),
    [
        ("reversed", "low_hz.*ordered"),
        ("nonfinite", "high_hz.*finite"),
        ("string", "bandwidth_scale.*real number"),
        ("bool", "frame_advance.*real number"),
        ("nonintegral", "component_order.*integers"),
        ("empty", "decimation_factor.*non-empty"),
        ("missing", "snr_db.*required keys"),
    ],
)
def test_sampler_rejects_malformed_distributions(tmp_path, case, message):
    config_path = _write_malformed_config(tmp_path, case)

    with pytest.raises((TypeError, ValueError), match=message):
        sample_sinewave_config(20260725, "example", 1, config_path)


@pytest.mark.parametrize(
    "case",
    ["reversed", "nonfinite", "string", "bool", "nonintegral", "empty", "missing"],
)
def test_local_illusion_cli_rejects_malformed_distributions(
    tmp_path,
    example_wav,
    case,
):
    config_path = _write_malformed_config(tmp_path, case)
    output_path = tmp_path / f"{case}.wav"

    completed = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "render_illusion.py"),
            str(example_wav),
            str(output_path),
            "--randomized",
            "--config",
            str(config_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 1
    assert "Error:" in completed.stderr
    assert "Traceback" not in completed.stderr
    assert not output_path.exists()


def test_local_illusion_cli_renders_randomized_wav(tmp_path, example_wav):
    output_path = tmp_path / "cli-illusion.wav"

    completed = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "render_illusion.py"),
            str(example_wav),
            str(output_path),
            "--randomized",
            "--seed",
            "20260725",
            "--item-id",
            "example",
            "--variant-index",
            "1",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    assert output_path.exists()


def _write_malformed_config(tmp_path: Path, case: str) -> Path:
    values = json.loads(
        (REPO_ROOT / "configs" / "randomized.json").read_text(encoding="utf-8")
    )
    if case == "reversed":
        values["sinewave"]["low_hz"].update(minimum=126.0, maximum=125.0)
    elif case == "nonfinite":
        values["sinewave"]["high_hz"]["maximum"] = float("inf")
    elif case == "string":
        values["sinewave"]["bandwidth_scale"]["minimum"] = "40.0"
    elif case == "bool":
        values["sinewave"]["frame_advance"]["minimum"] = True
    elif case == "nonintegral":
        values["sinewave"]["component_order"]["values"] = [5, 6.5, 7]
    elif case == "empty":
        values["sinewave"]["decimation_factor"]["values"] = []
    elif case == "missing":
        del values["decoy"]["snr_db"]["maximum"]
    else:
        raise AssertionError(f"unknown malformed config case: {case}")

    path = tmp_path / f"{case}.json"
    path.write_text(json.dumps(values), encoding="utf-8")
    return path
