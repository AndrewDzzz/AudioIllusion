"""Deterministic local exact-subset challenge construction and validation."""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .config import stable_seed

SCHEMA_VERSION = 1
OPTION_LABELS = ("A", "B", "C", "D")
SUPPORTED_OPTION_COUNTS = frozenset({3, 4})
SUPPORTED_ANSWER_CARDINALITIES = frozenset({1, 2})
SUPPORTED_CONFIGURATIONS = frozenset(
    {"3-choose-1", "3-choose-2", "4-choose-1", "4-choose-2"}
)
VALID_ROLES = frozenset({"positive", "decoy", "negative"})


def build_challenge(
    reference: str | Path,
    positives: Sequence[str | Path],
    negatives: Sequence[str | Path],
    seed: int,
    *,
    challenge_id: str | None = None,
    decoy: str | Path | None = None,
    base_dir: str | Path | None = None,
    check_files: bool = False,
) -> dict[str, Any]:
    """Construct one reproducible exact-subset IllusionAudio challenge manifest."""

    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    if challenge_id is not None and (not isinstance(challenge_id, str) or not challenge_id):
        raise ValueError("challenge_id must be a non-empty string when provided")

    reference_text = _normalize_path_text("reference", reference)
    positive_entries = [
        (_normalize_path_text("positive", item), "positive", True)
        for item in _require_path_sequence("positives", positives)
    ]
    negative_entries: list[tuple[str, str, bool]] = []
    if decoy is not None:
        negative_entries.append((_normalize_path_text("decoy", decoy), "decoy", False))
    negative_entries.extend(
        (_normalize_path_text("negative", item), "negative", False)
        for item in _require_path_sequence("negatives", negatives)
    )

    answer_cardinality = len(positive_entries)
    if answer_cardinality not in SUPPORTED_ANSWER_CARDINALITIES:
        raise ValueError(
            f"unsupported answer cardinality {answer_cardinality}: "
            "IllusionAudio supports 1 or 2 correct options (4-choose-3 is excluded)"
        )

    candidates = [*positive_entries, *negative_entries]
    option_count = len(candidates)
    if option_count not in SUPPORTED_OPTION_COUNTS:
        raise ValueError(
            f"unsupported option count {option_count}: "
            "IllusionAudio supports 3 or 4 candidate options"
        )

    configuration = f"{option_count}-choose-{answer_cardinality}"
    if configuration not in SUPPORTED_CONFIGURATIONS:
        raise ValueError(
            f"unsupported challenge configuration {configuration} "
            f"(answer cardinality {answer_cardinality} for {option_count} options)"
        )

    seen_keys: set[str] = {_canonical_path_key(reference_text, base_dir)}
    for audio_path, _role, _is_answer in candidates:
        key = _canonical_path_key(audio_path, base_dir)
        if key in seen_keys:
            raise ValueError(
                f"duplicate or reference-identical candidate audio path: {audio_path}"
            )
        seen_keys.add(key)

    if check_files:
        _require_existing_file("reference", reference_text, base_dir)
        for audio_path, role, _is_answer in candidates:
            _require_existing_file(role, audio_path, base_dir)

    resolved_id = challenge_id or f"challenge-{configuration}-{seed}"
    rng = random.Random(
        stable_seed(
            seed,
            "challenge-options",
            resolved_id,
            reference_text,
            [audio for audio, _role, _is_answer in candidates],
        )
    )
    shuffled = list(candidates)
    rng.shuffle(shuffled)

    options = [
        {
            "label": OPTION_LABELS[index],
            "audio": audio_path,
            "role": role,
            "is_answer": is_answer,
        }
        for index, (audio_path, role, is_answer) in enumerate(shuffled)
    ]
    answer_labels = [option["label"] for option in options if option["is_answer"]]

    manifest: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "challenge_id": resolved_id,
        "configuration": configuration,
        "seed": seed,
        "reference_audio": reference_text,
        "option_count": option_count,
        "answer_cardinality": answer_cardinality,
        "options": options,
        "answer_labels": answer_labels,
    }
    errors = validate_challenge(manifest, base_dir=base_dir, check_files=check_files)
    if errors:
        raise ValueError("; ".join(errors))
    return manifest


def validate_challenge(
    challenge: object,
    *,
    base_dir: str | Path | None = None,
    check_files: bool = False,
) -> list[str]:
    """Validate one challenge manifest and return a list of violation messages."""

    if not isinstance(challenge, dict):
        return ["challenge manifest must be a JSON object"]

    errors: list[str] = []
    required_keys = (
        "schema_version",
        "challenge_id",
        "configuration",
        "seed",
        "reference_audio",
        "option_count",
        "answer_cardinality",
        "options",
        "answer_labels",
    )
    missing = [key for key in required_keys if key not in challenge]
    if missing:
        errors.append(f"challenge manifest is missing required keys: {', '.join(missing)}")
        return errors

    if challenge["schema_version"] != SCHEMA_VERSION:
        errors.append(f"unsupported schema_version: {challenge['schema_version']!r}")
    if not isinstance(challenge["challenge_id"], str) or not challenge["challenge_id"]:
        errors.append("challenge_id must be a non-empty string")
    if isinstance(challenge["seed"], bool) or not isinstance(challenge["seed"], int):
        errors.append("seed must be an integer")

    reference_audio = challenge["reference_audio"]
    if not isinstance(reference_audio, str) or not reference_audio.strip():
        errors.append("reference_audio must be a non-empty string")
        reference_key: str | None = None
    else:
        reference_key = _canonical_path_key(reference_audio, base_dir)
        if check_files and not _resolve_path(reference_audio, base_dir).is_file():
            errors.append(f"reference audio file does not exist: {reference_audio}")

    options = challenge["options"]
    if not isinstance(options, list):
        errors.append("options must be a list")
        return errors

    option_count = len(options)
    if option_count not in SUPPORTED_OPTION_COUNTS:
        errors.append(
            f"option count must be 3 or 4, got {option_count}"
        )
    if challenge["option_count"] != option_count:
        errors.append(
            f"option_count ({challenge['option_count']!r}) does not match "
            f"len(options) ({option_count})"
        )

    expected_labels = list(OPTION_LABELS[:option_count])
    seen_paths: set[str] = set()
    if reference_key is not None:
        seen_paths.add(reference_key)
    observed_labels: list[str] = []
    derived_answers: list[str] = []

    for index, option in enumerate(options):
        if not isinstance(option, dict):
            errors.append(f"option {index} must be a JSON object")
            continue
        option_missing = [
            key for key in ("label", "audio", "role", "is_answer") if key not in option
        ]
        if option_missing:
            errors.append(
                f"option {index} is missing required keys: {', '.join(option_missing)}"
            )
            continue

        label = option["label"]
        audio = option["audio"]
        role = option["role"]
        is_answer = option["is_answer"]

        if not isinstance(label, str) or not label:
            errors.append(f"option {index} label must be a non-empty string")
        else:
            observed_labels.append(label)

        if not isinstance(audio, str) or not audio.strip():
            errors.append(f"option {index} audio must be a non-empty string")
        else:
            key = _canonical_path_key(audio, base_dir)
            if key in seen_paths:
                errors.append(f"option {index} audio path is not unique: {audio}")
            else:
                seen_paths.add(key)
            if check_files and not _resolve_path(audio, base_dir).is_file():
                errors.append(f"option {index} audio file does not exist: {audio}")

        if role not in VALID_ROLES:
            errors.append(f"option {index} role must be one of {sorted(VALID_ROLES)}")
        if not isinstance(is_answer, bool):
            errors.append(f"option {index} is_answer must be a boolean")
        elif role in VALID_ROLES and is_answer != (role == "positive"):
            errors.append(
                f"option {index} is_answer ({is_answer}) does not match role ({role!r})"
            )

        if is_answer is True and isinstance(label, str):
            derived_answers.append(label)

    if len(observed_labels) == option_count and observed_labels != expected_labels:
        errors.append(
            f"option labels must be {expected_labels}, got {observed_labels}"
        )

    answer_labels = challenge["answer_labels"]
    if not isinstance(answer_labels, list) or not all(
        isinstance(item, str) for item in answer_labels
    ):
        errors.append("answer_labels must be a list of option label strings")
    else:
        if len(answer_labels) not in SUPPORTED_ANSWER_CARDINALITIES:
            errors.append(
                f"unsupported answer cardinality {len(answer_labels)}: "
                "must be 1 or 2"
            )
        if challenge["answer_cardinality"] != len(answer_labels):
            errors.append(
                f"answer_cardinality ({challenge['answer_cardinality']!r}) does not match "
                f"len(answer_labels) ({len(answer_labels)})"
            )
        if answer_labels != sorted(derived_answers):
            errors.append(
                f"answer_labels ({answer_labels}) does not match positive options "
                f"({sorted(derived_answers)})"
            )

    expected_configuration = (
        f"{option_count}-choose-{len(derived_answers)}"
        if option_count in SUPPORTED_OPTION_COUNTS
        and len(derived_answers) in SUPPORTED_ANSWER_CARDINALITIES
        else None
    )
    if challenge["configuration"] not in SUPPORTED_CONFIGURATIONS:
        errors.append(f"unsupported configuration: {challenge['configuration']!r}")
    elif (
        expected_configuration is not None
        and challenge["configuration"] != expected_configuration
    ):
        errors.append(
            f"configuration ({challenge['configuration']!r}) does not match "
            f"derived configuration ({expected_configuration!r})"
        )

    return errors


def load_challenge_spec(path: str | Path) -> dict[str, Any]:
    """Load a local JSON specification for building one challenge."""

    with Path(path).open(encoding="utf-8") as spec_file:
        values = json.load(spec_file)
    if not isinstance(values, dict):
        raise TypeError("challenge specification must be a JSON object")
    required = ("reference", "positives", "negatives", "seed")
    missing = [key for key in required if key not in values]
    if missing:
        raise ValueError(
            f"challenge specification is missing required keys: {', '.join(missing)}"
        )
    return values


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for constructing or validating a local challenge manifest."""

    parser = argparse.ArgumentParser(
        description="Build or validate a local IllusionAudio exact-subset challenge"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    build_parser = subparsers.add_parser("build", help="build a challenge manifest")
    _add_build_arguments(build_parser)

    validate_parser = subparsers.add_parser("validate", help="validate a challenge manifest")
    _add_validate_arguments(validate_parser)

    arguments = parser.parse_args(argv)
    if arguments.command == "build":
        return _run_build(arguments)
    return _run_validate(arguments)


def _add_build_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--spec", type=Path, help="JSON challenge specification file")
    parser.add_argument("--reference", help="clean reference WAV path")
    parser.add_argument(
        "--positive",
        action="append",
        dest="positives",
        help="matching sine-wave variant WAV path (repeatable)",
    )
    parser.add_argument("--decoy", help="same-source non-illusion decoy WAV path")
    parser.add_argument(
        "--negative",
        action="append",
        dest="negatives",
        help="non-matching candidate WAV path (repeatable)",
    )
    parser.add_argument("--seed", type=int, help="deterministic integer shuffle seed")
    parser.add_argument("--challenge-id", help="stable challenge identifier")
    parser.add_argument("--output", type=Path, help="output manifest JSON path")
    parser.add_argument(
        "--base-dir",
        type=Path,
        help="base directory for resolving relative audio paths",
    )
    parser.add_argument(
        "--check-files",
        action="store_true",
        help="verify that reference and candidate audio files exist on disk",
    )


def _add_validate_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("manifest", type=Path, help="challenge manifest JSON file")
    parser.add_argument(
        "--base-dir",
        type=Path,
        help="base directory for resolving relative audio paths",
    )
    parser.add_argument(
        "--check-files",
        action="store_true",
        help="verify that referenced audio files exist on disk",
    )


def _run_build(arguments: argparse.Namespace) -> int:
    try:
        if arguments.spec is not None:
            spec = load_challenge_spec(arguments.spec)
            reference = arguments.reference or spec["reference"]
            positives = arguments.positives if arguments.positives is not None else spec["positives"]
            negatives = arguments.negatives if arguments.negatives is not None else spec["negatives"]
            decoy = arguments.decoy if arguments.decoy is not None else spec.get("decoy")
            seed = arguments.seed if arguments.seed is not None else spec["seed"]
            challenge_id = (
                arguments.challenge_id
                if arguments.challenge_id is not None
                else spec.get("challenge_id")
            )
        else:
            if arguments.reference is None:
                raise ValueError("either --spec or --reference is required")
            reference = arguments.reference
            positives = arguments.positives or []
            negatives = arguments.negatives or []
            decoy = arguments.decoy
            seed = arguments.seed if arguments.seed is not None else 20260725
            challenge_id = arguments.challenge_id

        manifest = build_challenge(
            reference,
            positives,
            negatives,
            seed,
            challenge_id=challenge_id,
            decoy=decoy,
            base_dir=arguments.base_dir,
            check_files=arguments.check_files,
        )
        rendered = json.dumps(manifest, indent=2) + "\n"
        if arguments.output is not None:
            arguments.output.parent.mkdir(parents=True, exist_ok=True)
            arguments.output.write_text(rendered, encoding="utf-8")
        else:
            print(rendered, end="")
    except (OSError, TypeError, ValueError, KeyError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


def _run_validate(arguments: argparse.Namespace) -> int:
    try:
        with Path(arguments.manifest).open(encoding="utf-8") as manifest_file:
            manifest = json.load(manifest_file)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    errors = validate_challenge(
        manifest,
        base_dir=arguments.base_dir,
        check_files=arguments.check_files,
    )
    if errors:
        for message in errors:
            print(f"Error: {message}", file=sys.stderr)
        return 1

    print(
        f"Valid challenge: {manifest['challenge_id']} "
        f"({manifest['configuration']}, answers={manifest['answer_labels']})"
    )
    return 0


def _require_path_sequence(
    name: str,
    values: object,
) -> list[str | Path]:
    if isinstance(values, (str, bytes, Path)) or not isinstance(values, Sequence):
        raise TypeError(f"{name} must be a sequence of audio paths")
    return list(values)


def _normalize_path_text(name: str, value: object) -> str:
    if not isinstance(value, (str, Path)):
        raise TypeError(f"{name} path must be a string or Path")
    text = value.as_posix() if isinstance(value, Path) else value.strip()
    if not text:
        raise ValueError(f"{name} path must be non-empty")
    return Path(text).as_posix()


def _resolve_path(path_text: str, base_dir: str | Path | None) -> Path:
    path = Path(path_text)
    if not path.is_absolute() and base_dir is not None:
        return Path(base_dir) / path
    return path


def _canonical_path_key(path_text: str, base_dir: str | Path | None) -> str:
    resolved = _resolve_path(path_text, base_dir)
    return os.path.normpath(str(resolved))


def _require_existing_file(
    label: str,
    path_text: str,
    base_dir: str | Path | None,
) -> None:
    resolved = _resolve_path(path_text, base_dir)
    if not resolved.is_file():
        raise FileNotFoundError(f"{label} audio file does not exist: {path_text}")
