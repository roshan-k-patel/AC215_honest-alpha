"""Experimental ambiguity-aware reporting; never changes the original claim.

Only direct one-control conditional tests establish an overlap edge. Multiple-R²
cannot be interpreted as pairwise correlation. A connected component is a set of
alternatives linked by overlap, not a claim that all members have equal effects.
"""


def group_report(claim, conditional, threshold=.9):
    claimed = {c['variable']: c for c in claim.get('claims', [])}
    graph, evidence = {}, []
    for item in conditional.get('results', []):
        if item.get('status') != 'ok':
            continue
        body = item.get('result') or {}
        controls = body.get('net_of', [])
        if len(controls) != 1:
            continue
        for row in body.get('results', []):
            v, other, r2 = row['variable'], controls[0], row.get('net_of_r2')
            if r2 is None or r2 < threshold or v == other:
                continue
            graph.setdefault(v, set()).add(other)
            graph.setdefault(other, set()).add(v)
            evidence.append({'variable': v, 'net_of': other, 'r_squared': r2, 'spec_hash': body.get('spec_hash')})
    groups, visited, withheld = [], set(), set()
    for v in sorted(graph):
        if v in visited:
            continue
        pending, component = [v], set()
        while pending:
            member = pending.pop()
            if member in component:
                continue
            component.add(member)
            pending.extend(graph[member] - component)
        visited |= component
        support = sorted(component & claimed.keys())
        if not support:
            continue  # grouping cannot resurrect a completely rejected finding
        withheld.update(support)
        groups.append({'members': sorted(component), 'supported_representatives': support,
            'claim': 'At least one recorded representative has a retained marginal association; individual contributions remain unresolved.',
            'individual_effects_identified': False,
            'overlap_evidence': [e for e in evidence if e['variable'] in component]})
    return {'experimental': True, 'policy': 'direct-conditional-r2-components-v1', 'threshold': threshold,
        'groups': groups, 'standalone_associations': [c for v, c in claimed.items() if v not in withheld],
        'deferred_individual_attributions': sorted(withheld),
        'interpretation': 'Group membership is not evidence that every member is genuine. No missed signal is counted as recovered. This is an alternative reporting policy, not a new statistical test.'}
