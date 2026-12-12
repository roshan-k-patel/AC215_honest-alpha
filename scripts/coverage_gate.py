#!/usr/bin/env python3
"""Require reports for every backend and enforce aggregate line coverage.

The five deployed Python packages also have independent 70% floors in the test
runner. Reference-agent adapters count toward overall coverage; their external
vendor/model integrations must be identified separately in the testing guide.
"""
import json
import ast
from pathlib import Path
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1] / 'test-results'
rows = []
for service in ('api', 'test_interface', 'harness', 'scorer', 'generator', 'baseline', 'vendor_baseline'):
    tree = ET.parse(root / f'{service}-coverage.xml').getroot()
    covered, total = int(tree.attrib['lines-covered']), int(tree.attrib['lines-valid'])
    if not total:
        raise SystemExit(f'{service}: empty coverage report')
    gaps = []
    for item in tree.findall('.//class'):
        missing = [int(line.attrib['number']) for line in item.findall('./lines/line') if int(line.attrib['hits']) == 0]
        if missing:
            source_root = root.parent / 'src' / service
            if service != 'vendor_baseline':
                source_root /= service
            source = source_root / item.attrib['filename']
            functions = []
            if source.exists():
                for node in ast.walk(ast.parse(source.read_text())):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(node.lineno <= line <= node.end_lineno for line in missing):
                        functions.append(node.name)
            gaps.append({'file': item.attrib['filename'], 'functions_with_uncovered_lines': sorted(set(functions)),
                         'uncovered_lines': missing})
    rows.append({'service': service, 'covered': covered, 'total': total,
                 'percent': round(100 * covered / total, 2), 'gaps': gaps})
coverage = sum(r['covered'] for r in rows) / sum(r['total'] for r in rows)
(root / 'coverage-summary.json').write_text(json.dumps({'overall_percent': round(100 * coverage, 2), 'services': rows}, indent=2) + '\n')
print('Backend line coverage: ' + ', '.join(f"{r['service']} {r['percent']}%" for r in rows))
print(f'Overall: {coverage:.2%}. Uncovered lines: test-results/coverage-summary.json')
if coverage < .70:
    raise SystemExit('Backend coverage must be at least 70%')
