"""The controlled pipeline, harness level "d": hypothesis -> design -> execution -> audit ->
robustness -> claim. The roles are model calls; the order, the counting and the bar are code.
The harness never opens the data: every statistic is a response from the test interface."""

HARNESS_VERSION = "0.1.0"
