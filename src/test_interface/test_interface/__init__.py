"""Test interface: the only path by which a statistic involving returns can be computed, so every
look at the outcome is counted (docs/test-interface-proposal.md)."""

# 0.2.0: the net_of field (a candidate net of other candidates)
# 0.2.1: net_of takes up to five names, is refused for too few distinct values or a flat control,
#        returns zero when the controls explain the variable completely, and reports its coverage
INTERFACE_VERSION = "0.2.1"
