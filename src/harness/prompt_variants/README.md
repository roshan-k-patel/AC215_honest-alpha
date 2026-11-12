# Prompt variants

Each folder holds a full set of role prompts (`hypothesis.md`, `design.md`, `audit.md`, `robustness.md`, and `hypothesis_no_reason.md`, which the hypothesis role is sent when the parameter `hypothesis_reason` is off) that differs from the baseline in `../prompts/` in one way. A run with `--prompts-dir` pointing at a folder gets its own `prompt_version`, so it is a separate comparability key.

| Folder | What changes | Why it is worth running |
|---|---|---|
| `doubt_on_sign/` | The audit prompt calls a result with the opposite sign to the hypothesis a reason for doubt. This was the baseline until 12 November. | With it the audit rejected four opposite-sign results in one arm, two of them real signals. The neutral wording that replaced it found 37 of 40 planted signals against 34, with no false claim added (experiment log). |
| `selective/` | The hypothesis prompt asks only for ideas the role would defend, and says fewer is fine. | It tests whether ranking ideas before the data helps. Fewer looks keep the bar lower, and a planted variable that is left out is never tested. |
