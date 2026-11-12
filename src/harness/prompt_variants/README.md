# Prompt variants

Each folder holds a full set of role prompts (`hypothesis.md`, `design.md`, `audit.md`, `robustness.md`) that differs from the baseline in `../prompts/` in one way. A run with `--prompts-dir` pointing at a folder gets its own `prompt_version`, so it is a separate comparability key.

| Folder | What changes | Why it is worth running |
|---|---|---|
| `neutral_audit/` | The audit prompt no longer calls a result with the opposite sign to the hypothesis a reason for doubt. It says the bar is two-sided and asks for the same judgement as any other result. | In the two-sided arm the audit rejected four opposite-sign results, two of them real signals. This separates the effect of the two-sided rule from the audit's reaction to it. |
| `selective/` | The hypothesis prompt asks only for ideas the role would defend, and says fewer is fine. | It tests whether ranking ideas before the data helps. Fewer looks keep the bar lower, and a planted variable that is left out is never tested. |
