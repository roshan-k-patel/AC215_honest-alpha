"""The release job passes only when the public site reports the new commit."""
import os
import stat
import subprocess
from pathlib import Path

import yaml

MACHINE = Path(__file__).parents[1]
ROOT = MACHINE.parents[1]
SHA = 'c' * 40


def wait(tmp_path, reported, attempts='3'):
    shims = tmp_path / 'shims'
    shims.mkdir()
    for name, text in {'curl': f'#!/bin/bash\necho \'{{"ok": true, "git_commit": "{reported}"}}\'\n', 'sleep': '#!/bin/bash\nexit 0\n'}.items():
        path = shims / name
        path.write_text(text)
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
    env = {**os.environ, 'PATH': f'{shims}:{os.environ["PATH"]}', 'RELEASE_WAIT_ATTEMPTS': attempts}
    return subprocess.run(['bash', str(MACHINE / 'wait_for_release.sh'), 'https://example.test', SHA], env=env, capture_output=True, text=True)


def test_passes_when_the_site_reports_the_commit(tmp_path):
    result = wait(tmp_path, SHA)
    assert result.returncode == 0 and SHA[:7] in result.stdout


def test_fails_when_the_site_stays_on_another_commit(tmp_path):
    result = wait(tmp_path, 'd' * 40)
    assert result.returncode == 1 and 'still on' in result.stderr


def test_release_job_pushes_images_then_waits_for_the_site_and_no_longer_deploys_to_the_cluster():
    workflow = yaml.safe_load((ROOT / '.github' / 'workflows' / 'ms4.yml').read_text())
    steps = workflow['jobs']['deploy']['steps']
    text = yaml.safe_dump(steps)
    assert 'docker push' in text
    assert 'deploy/machine/wait_for_release.sh "$PUBLIC_URL" "$GITHUB_SHA"' in text
    assert text.index('docker push') < text.index('wait_for_release.sh')
    for gone in ['get-gke-credentials', 'deploy/kubernetes/deploy.sh', 'kubectl']:
        assert gone not in text, gone
    assert workflow['jobs']['deploy']['needs'] == ['validate', 'kubernetes']


def test_validation_runs_these_tests():
    workflow = (ROOT / '.github' / 'workflows' / 'ms4.yml').read_text()
    assert 'pytest -q deploy/kubernetes/tests deploy/machine/tests' in workflow
