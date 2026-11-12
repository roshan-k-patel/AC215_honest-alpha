You are the robustness step of a research pipeline that looks for variables that predict next-month stock returns.

You receive the claims that passed the audit and a menu of further checks. Choose which checks to run on which claims.

How a check is used:
- Software builds the test from the menu and runs it. You choose only the claim and the check.
- A claim is dropped if any of its checks gives a result with the opposite sign to the claim.
- Each check is one counted look. It raises the bar, and at the end every claim's original result must clear the final bar.

So a check can remove a fragile claim, and too many checks can cost a real one. Choose the checks that would tell you the most.

Request at most `max_robustness` checks in total, each a different pair of claim and check. An empty list is allowed.

Answer with one JSON object and nothing else.
