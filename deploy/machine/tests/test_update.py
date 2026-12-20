"""The updater moves the machine to a tested release and goes back when the release is unhealthy."""
import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

MACHINE = Path(__file__).parents[1]
OLD, NEW = 'a' * 40, 'b' * 40

SHIMS = {
    'git': '#!/bin/bash\n[ "$1" = ls-remote ] && printf \'%s\\trefs/heads/main\\n\' "$(cat "$HA_TEST/main")"\nexit 0\n',
    'docker': '''#!/bin/bash
echo "$*" >> "$HA_TEST/docker.log"
if [ "$1" = manifest ]; then grep -q -x -- "${3##*:}" "$HA_TEST/pushed"; exit $?; fi
if [ "$1" = compose ] && [[ " $* " == *" up "* ]]; then . "$HA_ROOT/.env"; echo "$IMAGE_TAG" > "$HA_TEST/running"; fi
if [ "$1" = compose ] && [[ " $* " == *" psql "* ]]; then cat > "$HA_TEST/migration.sql"; fi
exit 0
''',
    'curl': '#!/bin/bash\nif grep -q -x -- "$(cat "$HA_TEST/running")" "$HA_TEST/unhealthy" 2>/dev/null; then exit 22; fi\necho \'{"ready":true}\'\n',
    'sleep': '#!/bin/bash\nexit 0\n',
}
STUBS = {
    'ar-login': '#!/bin/bash\nexit 0\n',
    'fetch-release': '''#!/bin/bash
[ -e "$HA_TEST/fetch-fails" ] && exit 1
mkdir -p "$HA_ROOT/release/db"; echo "$1" > "$HA_ROOT/release/commit"; echo "-- migration $1" > "$HA_ROOT/release/db/04-holdout-results.sql"
cp "$HA_TEST/compose.yaml" "$HA_ROOT/release/compose.yaml"
''',
    'verify': '#!/bin/bash\n! grep -q -x -- "$(cat "$HA_TEST/running")" "$HA_TEST/unverified" 2>/dev/null\n',
}


def write(path, text):
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR)


@pytest.fixture
def machine(tmp_path):
    root, test, shims = tmp_path / 'root', tmp_path / 'test', tmp_path / 'shims'
    for d in (root / 'bin', root / 'release' / 'db', test, shims):
        d.mkdir(parents=True)
    for name, text in SHIMS.items():
        write(shims / name, text)
    if not shutil.which('flock'):
        write(shims / 'flock', '#!/bin/bash\nexit 0\n')
    for name, text in STUBS.items():
        write(root / 'bin' / name, text)
    shutil.copy(MACHINE / 'bin' / 'compose', root / 'bin' / 'compose')
    (root / '.env').write_text(f'IMAGE_PREFIX=example/honest-alpha\nIMAGE_TAG={OLD}\nBIND_IP=10.0.0.5\n')
    (root / 'release' / 'commit').write_text(OLD + '\n')
    (root / 'release' / 'compose.yaml').write_text('name: honest-alpha\n')
    (test / 'compose.yaml').write_text('name: honest-alpha\n')
    (test / 'main').write_text(NEW)
    (test / 'pushed').write_text(NEW + '\n')
    (test / 'running').write_text(OLD + '\n')

    def run(*args):
        env = {**os.environ, 'PATH': f'{shims}:{os.environ["PATH"]}', 'HA_ROOT': str(root), 'HA_TEST': str(test),
               'HA_LOCK': str(tmp_path / 'lock')}
        return subprocess.run(['bash', str(MACHINE / 'bin' / 'update'), *args], env=env, capture_output=True, text=True)

    def tag():
        return dict(line.split('=', 1) for line in (root / '.env').read_text().split())['IMAGE_TAG']

    def log():
        path = test / 'docker.log'
        return path.read_text() if path.exists() else ''

    return type('Machine', (), {'root': root, 'test': test, 'run': staticmethod(run), 'tag': staticmethod(tag), 'log': staticmethod(log)})


def test_nothing_happens_when_the_machine_is_already_on_the_newest_commit(machine):
    (machine.test / 'main').write_text(OLD)
    result = machine.run()
    assert result.returncode == 0 and machine.tag() == OLD and machine.log() == ''


def test_it_waits_while_the_images_of_the_new_commit_are_not_all_pushed(machine):
    (machine.test / 'pushed').write_text('')
    result = machine.run()
    assert result.returncode == 0 and machine.tag() == OLD
    assert ' up ' not in machine.log() and 'not pushed yet' in result.stdout


def test_an_unreadable_branch_head_changes_nothing(machine):
    (machine.test / 'main').write_text('not-a-commit')
    result = machine.run()
    assert result.returncode == 0 and machine.tag() == OLD and machine.log() == ''


def test_a_healthy_release_is_adopted_with_its_migration_and_files(machine):
    result = machine.run()
    assert result.returncode == 0, result.stderr
    assert machine.tag() == NEW and (machine.root / 'release' / 'commit').read_text().strip() == NEW
    assert (machine.test / 'migration.sql').read_text().strip() == f'-- migration {NEW}'
    assert not (machine.root / 'release.prev').exists()
    env = (machine.root / '.env').read_text()
    assert 'IMAGE_PREFIX=example/honest-alpha' in env and 'BIND_IP=10.0.0.5' in env and env.count('IMAGE_TAG=') == 1
    for component in ['api', 'test-interface', 'harness']:
        assert f'pull -q example/honest-alpha/{component}:{NEW}' in machine.log()


@pytest.mark.parametrize('failure', ['unhealthy', 'unverified'])
def test_a_release_that_fails_its_checks_is_rolled_back(machine, failure):
    (machine.test / failure).write_text(NEW + '\n')
    result = machine.run()
    assert result.returncode == 1
    assert machine.tag() == OLD and (machine.test / 'running').read_text().strip() == OLD
    assert (machine.root / 'release' / 'commit').read_text().strip() == OLD
    assert not (machine.root / 'release.prev').exists()
    assert 'going back' in result.stderr and 'back on' in result.stdout


def test_a_release_whose_files_cannot_be_fetched_is_never_started(machine):
    (machine.test / 'fetch-fails').write_text('')
    result = machine.run()
    assert result.returncode == 1 and machine.tag() == OLD
    assert (machine.root / 'release' / 'commit').read_text().strip() == OLD


def test_a_named_commit_can_be_deployed_by_hand(machine):
    (machine.test / 'main').write_text(OLD)
    result = machine.run(NEW)
    assert result.returncode == 0 and machine.tag() == NEW


def test_nothing_is_deleted_outside_the_release_folders():
    script = (MACHINE / 'bin' / 'update').read_text()
    removals = [line.strip() for line in script.splitlines() if 'rm -rf' in line]
    assert removals and all(set(line.replace('&&', ' ').split()) <= {'rm', '-rf', 'release', 'release.prev', 'mv', 'cp', '-a'} for line in removals)
