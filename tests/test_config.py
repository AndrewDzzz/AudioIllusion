from __future__ import annotations

import json

import pytest

from illusionaudio import SinewaveConfig, load_config, stable_seed


def test_default_config_matches_paper_renderer():
    config = SinewaveConfig()
    assert config.low_hz == 100.0
    assert config.high_hz == 3000.0
    assert config.component_order == 6
    assert config.lpc_order == 14
    assert config.frame_advance == 0.30


def test_stable_seed_is_reproducible():
    assert stable_seed(7, "clip", 1) == stable_seed(7, "clip", 1)
    assert stable_seed(7, "clip", 1) != stable_seed(7, "clip", 2)


def test_load_config_reads_validated_json(tmp_path):
    path = tmp_path / "renderer.json"
    path.write_text(
        json.dumps(
            {
                "low_hz": 125.0,
                "high_hz": 2800.0,
                "component_order": 5,
                "bandwidth_scale": 45.0,
                "decimation_factor": 4,
                "frame_length": 240,
                "frame_advance": 0.25,
            }
        ),
        encoding="utf-8",
    )

    config = load_config(path)

    assert config == SinewaveConfig(
        low_hz=125.0,
        high_hz=2800.0,
        component_order=5,
        bandwidth_scale=45.0,
        decimation_factor=4,
        frame_length=240,
        frame_advance=0.25,
    )
    assert config.lpc_order == 12


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"low_hz": 0.0}, "low_hz"),
        ({"low_hz": 3000.0, "high_hz": 3000.0}, "high_hz"),
        ({"component_order": 0}, "component_order"),
        ({"frame_advance": 1.0}, "frame_advance"),
    ],
)
def test_config_rejects_invalid_values(overrides, message):
    with pytest.raises(ValueError, match=message):
        SinewaveConfig(**overrides)
