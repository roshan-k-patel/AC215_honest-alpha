"""Operator-tool regressions: no overwrite, no symlink escape, current HTTP contract.

Run: python -m unittest discover -s scripts -p 'test_demo.py' -v
No Docker, network, or model calls.
"""
import argparse
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import demo


class StagingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        src = self.root / 'recorded'
        src.mkdir()
        (src / 'run.json').write_text('original evidence')
        self.manifest = {'recorded_runs': [{'source_dir': 'recorded', 'run_id': 'r-abc', 'files': ['run.json']}]}
        self.check = patch.object(demo, 'check_bundle', return_value={})
        self.read = patch.object(demo, 'read_json', return_value=self.manifest)
        self.check.start(); self.read.start()
        self.addCleanup(self.check.stop); self.addCleanup(self.read.stop)

    def test_idempotent_and_preserves_different_existing_run(self):
        self.assertEqual(demo.stage_recorded(self.root)['copied_files'], 1)
        self.assertEqual(demo.stage_recorded(self.root)['copied_files'], 0)
        dst = self.root / 'data/runs/r-abc/run.json'
        dst.write_text('a teammate changed this')
        with self.assertRaises(demo.DemoError):
            demo.stage_recorded(self.root)
        self.assertEqual(dst.read_text(), 'a teammate changed this')

    def test_preflight_does_not_partially_stage(self):
        self.manifest['recorded_runs'].append({'source_dir': 'recorded', 'run_id': 'r-def', 'files': ['run.json']})
        dst = self.root / 'data/runs/r-def/run.json'
        dst.parent.mkdir(parents=True)
        dst.write_text('different')
        with self.assertRaises(demo.DemoError):
            demo.stage_recorded(self.root)
        self.assertFalse((self.root / 'data/runs/r-abc/run.json').exists())

    def test_refuses_symlinked_runs_directory(self):
        outside = self.root / 'outside'
        outside.mkdir()
        (self.root / 'data').mkdir()
        (self.root / 'data/runs').symlink_to(outside, target_is_directory=True)
        with self.assertRaises(demo.DemoError):
            demo.stage_recorded(self.root)
        self.assertEqual(list(outside.iterdir()), [])


class ContractTests(unittest.TestCase):
    def test_refuses_external_or_credential_bearing_origins(self):
        for url in ['https://example.com', 'http://user:pass@localhost', 'http://localhost/path',
                    'http://localhost/?token=secret', 'http://127.0.0.1:99999']:
            with self.subTest(url=url), self.assertRaises(demo.DemoError):
                demo.local_url(url)
        self.assertEqual(demo.local_url('http://127.0.0.1:18010/'), 'http://127.0.0.1:18010')

    def test_checksum_detects_changed_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'docs/demo').mkdir(parents=True)
            (root / 'input.csv').write_text('original')
            m = {'files': {'input.csv': demo.sha(root / 'input.csv')}}
            (root / demo.MANIFEST).write_text(json.dumps(m))
            (root / 'input.csv').write_text('altered')
            with self.assertRaisesRegex(demo.DemoError, 'checksum changed'):
                demo.check_bundle(root)

    def test_request_ids_match_public_schema_and_count_existing_history(self):
        schema = json.loads((demo.ROOT / 'schemas/spec.schema.json').read_text())
        requests, family_counts = [], iter([7, 10])
        def http(base, path, body=None, *args, **kw):
            if path == '/health':
                return {'registry': 'PostgresRegistry', 'db': True, 'log': 'PostgresLog'}
            if path == '/datasets':
                return {'case_id': 'u-abc', 'family_id': 'family', 'existing': True}
            if path.startswith('/families/'):
                return {'looks_so_far': next(family_counts)}
            if path == '/tests':
                self.assertRegex(body['run_id'], schema['properties']['run_id']['pattern'])
                if body['variables'] == ['V999']:
                    return {'status': 'rejected', 'counted': False}
                requests.append(body)
                repeat = len(requests) == 3
                return {'family_id': 'family', 'looks_this_call': 0 if repeat else len(body['variables']),
                        'repeat_of': 1 if repeat else None, 'hurdle': 2.8}
            if path == '/log':
                return {'groups': [{'family_id': 'family', 'count_now': 10, 'n_repeats': 1, 'n_rejected': 1}]}
            self.fail('Unexpected request: ' + path)
        with tempfile.TemporaryDirectory() as tmp, patch.object(demo, 'check_bundle'), \
             patch.object(demo, 'multipart', return_value=(b'sample', 'multipart/form-data')), \
             patch.object(demo, 'read_json', return_value={'recorded_runs': []}), \
             patch.object(demo, 'request', side_effect=http), patch('builtins.print'):
            args = argparse.Namespace(api_url='http://localhost:8000', ti_url='http://localhost:8001', retrieval=False)
            demo.rehearse(args, Path(tmp))
            report = json.loads((Path(tmp) / 'data/demo/rehearsal.json').read_text())
        self.assertEqual(report['counted_tests']['initial_count'], 7)
        self.assertEqual(report['counted_tests']['new_looks'], 3)
        self.assertEqual(report['counted_tests']['repeat_added'], 0)
        self.assertNotEqual(requests[0]['run_id'], requests[1]['run_id'])
        self.assertEqual(requests[2]['variables'], list(reversed(requests[0]['variables'])))


if __name__ == '__main__':
    unittest.main()
