"""Rebuild against retained volumes, with explicit database record clearing."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

from common import REPO, atomic_text, read_json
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
                'compose.yaml', 'infra/sql/postgres-entrypoint.sh', 'scripts/company/docling_runtime/database_clear.py', 'infra/neo4j/Dockerfile', 'infra/neo4j/bootstrap-fresh-volume.sh',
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


def wait_ready(command, description, seconds=180):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        result = subprocess.run(command, cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if result.returncode == 0:
            return
        time.sleep(2)
    raise ValueError(f'{description} did not become ready; inspect its logs, then rerun the same setup command.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check retained files/tools/volumes without changing them')
    parser.add_argument('--clear-databases', action='store_true', help='Clear app SQL records and the Neo4j graph; retain all volumes/uploads/schema')
    args = parser.parse_args()
    if args.check and args.clear_databases:
        raise ValueError('Use --check separately from --clear-databases.')
    preflight()
    missing = [volume for volume in VOLUMES if not exists('volume', volume)]
    if missing:
        raise ValueError('Retained volumes are missing; stopped instead of creating replacements: ' + ', '.join(missing))
    existing = {name: STORES[name] for name in ('postgres', 'neo4j') if exists('container', name)}
    inspect_mounts(existing)
    if args.check:
        print('PASS: retained company files/tools and all four existing volumes. No changes made; data compatibility is checked after building.')
        return
    records = REPO / 'scripts/company/docling_runtime/.runtime-records'
    progress = records / 'setup-progress.json'
    state = read_json(progress)
    if state is not None and (not isinstance(state, dict) or state.get('phase') not in {'prepared', 'clearing', 'cleared'}
                              or not isinstance(state.get('clear'), bool)):
        raise ValueError('Invalid setup progress; inspect private records before continuing.')
    if state is None and any(exists('container', name) for name in APP_NAMES):
        raise ValueError('Remove the old app containers first, keeping volumes; use normal Compose for routine updates.')
    if state is not None and args.clear_databases and not state['clear']:
        raise ValueError('An unfinished setup did not authorize clearing; finish it before starting a separate clear operation.')
    state = state or {'phase': 'prepared', 'clear': args.clear_databases}
    run(['bash', 'scripts/company/docling-runtime.sh', 'stop'])
    run(['bash', 'scripts/company/docling-runtime.sh', 'start'])
    run(COMPOSE + ['config'], stdout=subprocess.DEVNULL)
    atomic_text(progress, json.dumps(state))
    # Retries can encounter app containers created before a final health-check failure.
    for name in APP_NAMES:
        if exists('container', name):
            expected = STORES.get(name, STORES['backend'] if name == 'evidence-worker' else {})
            inspect_mounts({name: expected})
            run(['podman', 'stop', name])
    run(COMPOSE + ['build', 'postgres', 'neo4j', 'backend', 'frontend'])
    # Inspect retained data read-only before a database is started or records cleared.
    run(['podman', 'run', '--rm', '--volume', VOLUMES[0] + ':/company-postgres-store:ro',
         TAGS[2], '--check-existing'])
    run(['podman', 'run', '--rm', '--entrypoint', '/bin/sh', '--volume', VOLUMES[1] + ':/data:ro',
         TAGS[3], '-c', 'test -d /data/databases/system || test -f /data/dbms/auth.ini'])
    run(COMPOSE + ['up', '-d', '--no-deps', 'postgres', 'neo4j'])
    inspect_mounts({name: STORES[name] for name in ('postgres', 'neo4j')})
    inspect_mounts({'postgres': {'/company-postgres-store': VOLUMES[0]}})
    wait_ready(['podman', 'exec', 'postgres', 'pg_isready', '-p', '5434', '-U', 'postgres', '-d', 'postgres'], 'Postgres')
    wait_ready(['podman', 'exec', 'neo4j', 'bash', '-c', 'echo >/dev/tcp/127.0.0.1/7687'], 'Neo4j')
    if state['clear'] and state['phase'] != 'cleared':
        state['phase'] = 'clearing'
        atomic_text(progress, json.dumps(state))
        source = (REPO / 'scripts/company/docling_runtime/database_clear.py').read_text(encoding='utf-8')
        run(COMPOSE + ['run', '--rm', '--no-deps', 'backend', 'python', '-c', source])
        state['phase'] = 'cleared'
        atomic_text(progress, json.dumps(state))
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
    for old in ('setup-in-progress', 'reclaim-state.json'):
        (records / old).unlink(missing_ok=True)
    print('Setup complete: same database volumes and upload files retained. Reimport records if you chose --clear-databases.')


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
        print('No volume deletion is performed. Fix the failing step and rerun the same setup command; interrupted clearing resumes, completed clearing is skipped.', file=sys.stderr)
        sys.exit(1)
