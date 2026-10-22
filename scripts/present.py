#!/usr/bin/env python3
"""Start the presenting laptop's demo with its existing private configuration.

./Demo.command          start/check services, rehearse, and serve the demo links
./Demo.command check    repeat readiness checks without starting the links server
./Demo.command agent    launch a new real coding-agent run on the sample

No credentials are written, and no API key is required in the caller's shell.
"""
from __future__ import annotations

import argparse
import html
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.parse import unquote, urlsplit
from urllib.request import urlopen

import demo

ROOT = Path(__file__).resolve().parents[1]
API = 'http://127.0.0.1:18010'
TI = 'http://127.0.0.1:18011'
HUB = 'http://127.0.0.1:18767'
PROJECT = 'honest-alpha-friday-rehearsal'
MARKER = 'honest-alpha-presenter-v1'


def configuration(private):
    if not private.is_file():
        raise demo.DemoError('Private configuration missing. See docs/demo/ON_THIS_LAPTOP.md.')
    values = {}
    for line in private.read_text().splitlines():
        key, sep, value = line.partition('=')
        if sep and not key.lstrip().startswith('#'):
            values[key.strip()] = value.strip().strip('\"\'')
    if not all(values.get(k) for k in ('POSTGRES_PASSWORD', 'APP_DB_PASSWORD', 'LLM_API_KEY')):
        raise demo.DemoError('The private file needs the existing database passwords and LLM_API_KEY.')
    # Use the private file consistently, including in a fresh terminal without
    # Codex's environment. Do not let an unrelated exported key override it.
    setting_keys = {line.partition('=')[0].strip() for line in (ROOT / '.env').read_text().splitlines()
                    if '=' in line and not line.lstrip().startswith('#')}
    env = {k: v for k, v in os.environ.items()
           if k not in setting_keys | values.keys() | {'OPENAI_API_KEY'}}
    env.update(COMPOSE_PROJECT_NAME=PROJECT, API_PORT='18010', TI_PORT='18011',
               POSTGRES_PORT='15433', UID=str(os.getuid()), GID=str(os.getgid()),
               GIT_COMMIT=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip())
    return env, sorted({v for v in values.values() if len(v) >= 6}, key=len, reverse=True)


def run(command, env, redact, timeout=180, label=None):
    try:
        p = subprocess.run(command, cwd=ROOT, env=env, text=True, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise demo.DemoError('Startup timed out. Open Docker Desktop, then retry the launcher.') from None
    output = p.stdout + p.stderr
    for value in redact:
        output = output.replace(value, '[REDACTED]')
    log = ROOT / 'data/demo/startup.log'
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open('a') as f:
        f.write(output + '\n')
    if output.strip() and (p.returncode or label is None):
        print(output.strip(), flush=True)
    if p.returncode:
        raise demo.DemoError('A startup check failed; fix the issue above and retry. Existing data is preserved.')
    if label:
        print(label + ': passed.', flush=True)


def prepare(private, env, redact, action):
    if not shutil.which('docker'):
        raise demo.DemoError('Docker is not on PATH. Open Docker Desktop and retry in a new terminal.')
    try:
        subprocess.run(['docker', 'info', '--format', '{{.ServerVersion}}'], check=True,
                       capture_output=True, timeout=10)
    except (subprocess.SubprocessError, OSError):
        raise demo.DemoError('Open Docker Desktop and wait until it is running, then retry.') from None
    demo.check_bundle()
    demo.stage_recorded()
    print('Starting the dedicated demo stack; preserving its database and previous runs.', flush=True)
    run(['docker', 'compose', '--project-name', PROJECT, '--env-file', str(ROOT / '.env'),
         '--env-file', str(private), '-f', str(ROOT / 'compose.yaml'),
         'up', '-d', '--wait', '--wait-timeout', '90', 'postgres', 'test_interface', 'api'], env, redact,
        label='Services healthy')
    common = ['--api-url', API, '--ti-url', TI, '--secrets-file', str(private)]
    run([sys.executable, 'scripts/demo.py', 'doctor', *common], env, redact, label='Local app and recorded evidence')
    if action == 'agent':
        # Stream the existing helper's redacted model progress to this terminal.
        code = subprocess.run([sys.executable, 'scripts/demo.py', 'agent', '--retrieval', *common],
                              cwd=ROOT, env=env).returncode
        if code:
            raise demo.DemoError('The real agent run did not complete; inspect its redacted log in data/demo/.')
        return
    run([sys.executable, 'scripts/demo.py', 'rehearse', '--retrieval', *common], env, redact,
        timeout=240, label='Live upload, counting and source retrieval')
    page = demo.request(API, '/runs/r-627c724dc1')
    if page['run']['status'] != 'done':
        raise demo.DemoError('The prepared agent run is unavailable.')
    with urlopen(API + '/evaluation_run.html?id=e-05bdf230aea2', timeout=10) as response:
        if response.status != 200:
            raise demo.DemoError('The benchmark page is unavailable.')
    print('\nREADY: live upload, stored agent output, benchmark artifacts and live retrieval checked.\n'
          'The canonical benchmark is saved evidence. The UI Run analysis button remains disabled.\n'
          'Leave Docker Desktop running; live retrieval needs internet access.', flush=True)


class PresenterHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        path = unquote(urlsplit(self.path).path)
        if path == '/health':
            body, kind = json.dumps({'presenter': MARKER, 'checkout': str(ROOT)}).encode(), 'application/json'
        elif path == '/':
            body = (ROOT / 'docs/demo/presenter.html').read_text().replace('__SAMPLE_DIR__',
                    html.escape(str(ROOT / demo.SAMPLE))).encode()
            kind = 'text/html; charset=utf-8'
        elif path == '/code':
            code = (ROOT / 'docs/demo/recorded/rehearsal-2026-10-21/analyze.py').read_text()
            body = ('<!doctype html><html lang="en"><meta charset="utf-8"><title>Agent-written Python</title>'
                    '<style>body{max-width:1000px;margin:36px auto;padding:0 24px;font:20px/1.5 Georgia}'
                    'pre{font:17px/1.55 monospace;white-space:pre-wrap;overflow-wrap:anywhere}</style>'
                    '<h1>Python written and executed by the agent</h1><p>Saved real run r-627c724dc1 · '
                    '56.7 seconds · 4 executed commands. <a href="http://127.0.0.1:18010/run.html?id=r-627c724dc1">'
                    'Open its claim</a>.</p><pre>' + html.escape(code) + '</pre></html>').encode()
            kind = 'text/html; charset=utf-8'
        elif self.allowed_file(path) is not None:
            return super().do_GET()
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def allowed_file(self, path):
        if path in {'/RUNBOOK.md', '/TEAM_GUIDE.md'}:
            return ROOT / 'docs/demo' / path.lstrip('/')
        for prefix, folder in [('/slides/', ROOT / 'docs/slides'),
                               ('/recordings/', ROOT / 'docs/demo/recordings'),
                               ('/sample/', ROOT / demo.SAMPLE)]:
            if path.startswith(prefix):
                p = (folder / path[len(prefix):]).resolve()
                if p.is_relative_to(folder.resolve()) and p.is_file():
                    return p
        return None

    def translate_path(self, path):
        return str(self.allowed_file(unquote(urlsplit(path).path)))


def serve():
    try:
        server = ThreadingHTTPServer(('127.0.0.1', 18767), PresenterHandler)
    except OSError:
        try:
            with urlopen(HUB + '/health', timeout=3) as response:
                own = json.load(response) == {'presenter': MARKER, 'checkout': str(ROOT)}
        except Exception:
            own = False
        if not own:
            raise demo.DemoError('Port 18767 is occupied by another service; close that service and retry.') from None
        print('The demo links page is already running.\nOpen in Chrome Work: ' + HUB, flush=True)
        return
    print('Open in Chrome Work: ' + HUB + '\nKeep this window open during the demo. Ctrl-C stops this links server; '
          'the app and database stay running.\nFor a new real agent run in another terminal: ./Demo.command agent', flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('action', nargs='?', default='start', choices=['start', 'check', 'agent'])
    p.add_argument('--secrets-file', type=Path, default=ROOT.parent / 'secrets/honest-alpha.env')
    args = p.parse_args()
    try:
        env, redact = configuration(args.secrets_file.resolve())
        prepare(args.secrets_file.resolve(), env, redact, args.action)
        if args.action == 'start':
            serve()
        return 0
    except (demo.DemoError, OSError, ValueError, KeyError) as e:
        print('Demo not ready: ' + str(e), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('\nDemo links server stopped. App data is preserved.')
        return 0


if __name__ == '__main__':
    raise SystemExit(main())
