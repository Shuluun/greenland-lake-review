# Extend the study without losing the baseline

[Start a run](docs/reproduce.md) · [Current question](experiments/README.md) · [中文操作说明](docs/zh.md)

Use a branch for a new comparison. Keep the [original snapshot](https://github.com/Shuluun/greenland-lake-review/tree/b54b27ff6efbc9ec6667c70b0ed19c2254ca06a0) available so observations made before a design change stay distinguishable from later ones.

1. Run `python check.py` on the unchanged checkout. Copy [the plan template](experiments/plan-template.md) into a new study directory. Name the retained inputs, review budget, outcome and stopping rule. Commit the plan before inspecting new labels.
2. Keep new code in that directory and write local outputs under `build/`. For reproducibility, record the exact command, Python version, package versions, random seeds and input digests. Include a small synthetic test in `tests/test_*.py` using only the standard library.
3. Keep existing reference data and results intact. If a baseline error is discovered, show the original value, corrected value and how to reproduce both. Explain why it matters. For viewer changes, regenerate the HTML with `python tools/explorer.py`.
4. Run `python check.py` again and re-run the study you changed. Report coverage losses and null results alongside any gains. Check `git diff --cached` for unrelated files and confirm data redistribution rights before sharing.

Use a pull request to record the question, plan commit, new evidence, failures and remaining uncertainty. Keep large scene downloads, credentials, unpublished manuscripts and correspondence outside the tracked tree.

[Source terms](data/README.md) apply to their respective data. Check permissions separately before redistributing other material.
