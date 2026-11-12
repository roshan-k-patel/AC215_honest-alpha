# Prompt variants

Each folder holds a full set of role prompts (`hypothesis.md`, `design.md`, `audit.md`, `robustness.md`) that differs from the baseline in `../prompts/` in one way. A run with `--prompts-dir` pointing at a folder gets its own `prompt_version`, so it is a separate comparability key.

| Folder | What changes | Why it is worth running |
|---|---|---|
| `selective/` | The hypothesis prompt asks only for ideas the role would defend, and says fewer is fine. | It tests whether ranking ideas before the data helps. Fewer looks keep the bar lower, and a planted variable that is left out is never tested. |
