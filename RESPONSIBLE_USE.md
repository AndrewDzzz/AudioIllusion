# Responsible Use

## Purpose

This repository releases the reference method code for **IllusionAudio** to support reproducible defensive authentication research, accessibility evaluation, and inspection of the sine-wave speech rendering, same-source decoy, and exact-subset challenge construction mechanisms described in the paper.

## Boundaries and Limitations

- **Method-code release only:** This repository intentionally omits commercial CAPTCHA automation, solver pipelines, model checkpoints, fine-tuning code, evaluation datasets, and human-study participant records.
- **No universal accessibility claim:** Audio CAPTCHAs provide an important fallback for many people with visual impairments, but they are not universally accessible. Consistent with W3C guidance, any real-world deployment must offer equivalent alternatives for users with hearing, cognitive, language-related, or mixed sensory barriers.
- **Scoped security claims:** Resistance observed against off-the-shelf solvers, fixed acoustic rules, and tested adaptive baselines does not guarantee security against future models, stronger end-to-end learned rankers, or operational abuse without rate limiting, rotation, and monitoring.

## Acceptable Use

Users of this code are expected to:

- Restrict evaluation to local audio samples or systems they own or have explicit authorization to test.
- Never use components of this repository to conduct unauthorized scraping, probing, or automated bypass against third-party services.
- Re-evaluate both accessibility and security whenever modifying rendering parameters, challenge structure, or user-interface flows prior to deployment.

A documentation statement cannot technically prevent misuse; these guidelines clarify the intended defensive scope and ethical expectations of the release.
