"""Fresh company installation with an explicit, project-scoped reset option."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

from common import REPO
from deploy import APP_NAMES, STORES, exists, inspect_mounts, output, run

COMPOSE = ['docker', 'compose', '-f', 'compose.yaml']
NAMES = (*APP_NAMES, 'postgres', 'neo4j')
VOLUMES = ('cs-innovation_htx-postgres-data', 'cs-innovation_htx-neo4j-data',
           'cs-innovation_htx-neo4j-logs', 'cs-innovation_evidence_uploads')
TAGS = ('localhost/system-dependency-backend:local', 'localhost/system-dependency-frontend:local',
        'localhost/system-dependency-postgres:local', 'localhost/system-dependency-neo4j-direct:5.26.12')
SCHEMAS = ('company_backend_memory_schema_2560.sql', 'company_frontend_evidence_schema_2560.sql',
           '20261008_docling_preparation.sql')


def preflight():
    if sys.platform != 'linux':
        raise ValueError('Run this script on the company Linux Coder host.')
    for tool in ('podman', 'docker', 'bash'):
        if not shutil.which(tool):
            raise ValueError(f'Missing required command: {tool}')
    required = ['.env', 'backend/.env', 'infra/sql/postgres.env', 'infra/sql/Dockerfile',
                'backend/Dockerfile', 'frontend/Dockerfile', 'frontend/package.json',
                'compose.yaml', 'infra/neo4j/Dockerfile', 'infra/neo4j/bootstrap-fresh-volume.sh',
                'backend/app/evaluation_test/evidence_rag/evaluation_cases.json']
    required += ['backend/migrations/' + name for name in SCHEMAS]
    missing = [name for name in required if not (REPO / name).is_file()]
    if missing:
        raise ValueError('Keep/restore these existing company files before setup: ' + ', '.join(missing))
    forbidden = re.compile(r'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai')
    sources = list((REPO / 'backend/app').rglob('*.py')) + list((REPO / 'backend').glob('requirements*.txt'))
    if any(forbidden.search(path.read_text(encoding='utf-8')) for path in sources):
        raise ValueError('Active provider-specific source remains; reconcile the company source first.')
    store = Path(output(['podman', 'info', '--format', '{{.Store.GraphRoot}}'])).resolve()
    if store.is_relative_to(Path('/tmp')):
        raise ValueError('Podman storage must be persistent, outside /tmp.')


def reset_project():
    """Validate every target before deleting exact project containers, images and volumes."""
    containers = {}
    images = set()
    for name in output(['podman', 'ps', '-a', '--format', '{{.Names}}']).splitlines():
        item = json.loads(output(['podman', 'inspect', name]))[0]
        mounts = {mount.get('Name') for mount in item.get('Mounts', [])}
        if name not in NAMES and mounts.intersection(VOLUMES):
            raise ValueError(f'Another container uses a project volume: {name}. Nothing removed.')
        if name in NAMES:
            expected = STORES.get(name, STORES['backend'] if name == 'evidence-worker' else {})
            actual = {mount['Destination']: mount.get('Name') for mount in item.get('Mounts', [])}
            if any(actual.get(destination) != volume for destination, volume in expected.items()):
                raise ValueError(f'Unexpected volume on {name}; nothing removed.')
            containers[name] = item['Image']
            images.add(item['Image'])
    for tag in TAGS:
        if exists('image', tag):
            images.add(output(['podman', 'image', 'inspect', tag, '--format', '{{.Id}}']))
    for image in images:
        if not re.fullmatch(r'(?:sha256:)?[0-9a-f]{64}', image):
            raise ValueError('Unexpected image ID; nothing removed.')
        users = set(output(['podman', 'ps', '-a', '--filter', 'ancestor=' + image, '--format', '{{.Names}}']).splitlines())
        if users.difference(containers):
            raise ValueError('A project image is used by another container; nothing removed.')
    print('RESET: deleting this project database contents, uploads and application images.', flush=True)
    for name in containers:
        run(['podman', 'stop', name])
        run(['podman', 'rm', name])
    for image in sorted(images):
        if exists('image', image):
            run(['podman', 'rmi', image])
    for volume in VOLUMES:
        if exists('volume', volume):
            run(['podman', 'volume', 'rm', volume])
    # Records refer to old app identities, never to database contents.
    (REPO / 'scripts/company/docling_runtime/.runtime-records/reclaim-state.json').unlink(missing_ok=True)


def wait_ready(command, description, seconds=180):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        result = subprocess.run(command, cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if result.returncode == 0:
            return
        time.sleep(2)
    raise ValueError(f'{description} did not become ready; inspect its logs, then retry without --reset-project.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check retained files/tools only; change nothing')
    parser.add_argument('--reset-project', action='store_true', help='PERMANENTLY delete this project databases/uploads and images before installation')
    args = parser.parse_args()
    if args.check and args.reset_project:
        raise ValueError('Use --check separately from --reset-project.')
    preflight()
    if args.check:
        print('PASS: retained company files/tools and persistent Podman storage. No changes made.')
        return
    progress = REPO / 'scripts/company/docling_runtime/.runtime-records/setup-in-progress'
    if not args.reset_project and not progress.exists() and any(exists('container', name) for name in APP_NAMES):
        raise ValueError('App containers already exist. Use normal Compose for updates; --reset-project is only for an intentional data reset.')
    if not args.reset_project:
        existing = {name: STORES[name] for name in ('postgres', 'neo4j') if exists('container', name)}
        inspect_mounts(existing)
    # Confirm converter installation and Compose config before any destructive reset.
    run(['bash', 'scripts/company/docling-runtime.sh', 'stop'])
    run(['bash', 'scripts/company/docling-runtime.sh', 'start'])
    run(COMPOSE + ['config'], stdout=subprocess.DEVNULL)
    if args.reset_project:
        reset_project()
        print('RESET COMPLETE: installation starts now; retries must omit --reset-project.', flush=True)
    elif progress.exists():
        for name in APP_NAMES:
            if exists('container', name):
                run(['podman', 'stop', name])
    progress.write_text('Setup interrupted: resume without --reset-project.\n', encoding='utf-8')
    for volume in VOLUMES:
        if not exists('volume', volume):
            run(['podman', 'volume', 'create', volume])
    run(COMPOSE + ['build', 'postgres', 'neo4j', 'backend', 'frontend'])
    # Company Neo4j's direct Java entrypoint needs fresh-volume initialization.
    neo4j_running = exists('container', 'neo4j') and output(['podman', 'inspect', 'neo4j', '--format', '{{.State.Status}}']) == 'running'
    if not neo4j_running:
        run(['bash', 'infra/neo4j/bootstrap-fresh-volume.sh'])
    run(COMPOSE + ['up', '-d', '--no-deps', 'postgres', 'neo4j'])
    wait_ready(['podman', 'exec', 'postgres', 'pg_isready', '-p', '5434', '-U', 'postgres', '-d', 'postgres'], 'Postgres')
    wait_ready(['podman', 'exec', 'neo4j', 'bash', '-c', 'echo >/dev/tcp/127.0.0.1/7687'], 'Neo4j')
    for name in SCHEMAS:
        with (REPO / 'backend/migrations' / name).open('rb') as stream:
            run(['podman', 'exec', '-i', 'postgres', 'psql', '-p', '5434', '-U', 'postgres', '-d', 'postgres',
                 '-v', 'ON_ERROR_STOP=1'], stdin=stream)
    run(COMPOSE + ['up', '-d', '--no-deps', 'backend'])
    wait_ready(['podman', 'exec', 'backend', 'python', '-c',
                "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"], 'Backend')
    run(COMPOSE + ['up', '-d', '--no-deps', 'memory-worker', 'evidence-worker', 'frontend'])
    inspect_mounts({**STORES, 'evidence-worker': STORES['backend']})
    ids = [output(['podman', 'inspect', name, '--format', '{{.Image}}']) for name in ('backend', 'memory-worker', 'evidence-worker')]
    if len(set(ids)) != 1:
        raise ValueError('Backend and both workers must share one application image.')
    run(['podman', 'exec', 'evidence-worker', 'python', '-c',
         "from app.core.config import get_settings; import httpx; s=get_settings(); "
         "r=httpx.get(s.docling_url+'/health',headers={'X-Api-Key':s.docling_api_key},trust_env=False,timeout=10); "
         "r.raise_for_status(); assert r.json()['basicReady']; print('PASS: worker reaches Docling')"])
    progress.unlink(missing_ok=True)
    print('Setup complete. Reimport systems/dependencies and documents if you reset their volumes.')


if __name__ == '__main__':
    os.umask(0o077)
    try:
        if '--check' in sys.argv:
            main()
            sys.exit(0)
        import fcntl
        records = REPO / 'scripts/company/docling_runtime/.runtime-records'
        if records.is_symlink():
            raise ValueError('Private runtime records must not be a symlink.')
        records.mkdir(parents=True, mode=0o700, exist_ok=True)
        if records.stat().st_uid != os.getuid() or records.stat().st_mode & 0o077:
            raise ValueError('Private runtime records must be owned by this user with mode 0700.')
        with (records / 'deployment.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            main()
    except Exception as error:
        print('STOP:', str(error) if isinstance(error, ValueError) else type(error).__name__, file=sys.stderr)
        print('Inspect the failing step. After RESET COMPLETE, retry WITHOUT --reset-project. If reset itself stopped, inspect and finish that initial cleanup first.', file=sys.stderr)
        sys.exit(1)
