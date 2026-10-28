"""Retained-volume rebuild and clearing contracts; no live databases."""
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import pytest

RUNTIME = Path(__file__).resolve().parents[2] / 'scripts/company/docling_runtime'
sys.path.insert(0, str(RUNTIME))
def module(name, file):
    spec = importlib.util.spec_from_file_location(name, RUNTIME / file)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result
setup = module('company_setup', 'setup.py')
clear = module('company_clear', 'database_clear.py')
sys.path.remove(str(RUNTIME))


def test_schema_groups_keep_setup_order_and_frontend_out_of_sql():
    from company_setup_migrations import SCHEMA_GROUPS
    assert tuple(SCHEMA_GROUPS) == ('backend', 'evidence', 'docling')
    assert setup.SCHEMAS == tuple(name for group in SCHEMA_GROUPS.values() for name in group)

@pytest.fixture
def machine(tmp_path, monkeypatch):
    records = tmp_path / 'scripts/company/docling_runtime/.runtime-records'
    records.mkdir(parents=True)
    (records.parent / 'database_clear.py').write_text('print("clear")')
    migrations = tmp_path / 'backend/migrations'
    migrations.mkdir(parents=True)
    for name in setup.SCHEMAS: (migrations / name).write_text(name)
    events = []
    monkeypatch.setattr(setup, 'REPO', tmp_path)
    monkeypatch.setattr(setup, 'preflight', lambda: None)
    monkeypatch.setattr(setup, 'exists', lambda kind, name: kind == 'volume')
    monkeypatch.setattr(setup, 'wait_ready', lambda *args: None)
    monkeypatch.setattr(setup, 'inspect_mounts', lambda *args: None)
    monkeypatch.setattr(setup, 'output', lambda command: 'a' * 64)
    def run(command, **kwargs):
        events.append(command)
        if 'stdin' in kwargs: events.append(kwargs['stdin'].read().decode())
    monkeypatch.setattr(setup, 'run', run)
    return records, events

@pytest.mark.parametrize('phase,flag,count', [(None, False, 0), (None, True, 1), ('prepared', True, 1), ('clearing', True, 1), ('cleared', True, 0)])
def test_no_volume_mutation_explicit_clear_and_retry(machine, monkeypatch, phase, flag, count):
    records, events = machine
    if phase: (records / 'setup-progress.json').write_text(json.dumps({'phase': phase, 'clear': True}))
    monkeypatch.setattr(setup.sys, 'argv', ['setup.py'] + (['--clear-databases'] if flag else []))
    setup.main()
    assert not any(isinstance(e, list) and e[:2] in (['podman', 'volume'], ['podman', 'rm'], ['podman', 'rmi']) for e in events)
    clears = [e for e in events if isinstance(e, list) and 'print("clear")' in e]
    assert len(clears) == count
    assert [e for e in events if isinstance(e, str)] == list(setup.SCHEMAS)
    if count: assert events.index(clears[0]) < events.index(setup.SCHEMAS[0])
    assert not (records / 'setup-progress.json').exists()

def test_missing_volume_refuses_replacement(machine, monkeypatch):
    _, events = machine
    monkeypatch.setattr(setup.sys, 'argv', ['setup.py', '--clear-databases'])
    monkeypatch.setattr(setup, 'exists', lambda *args: False)
    with pytest.raises(ValueError, match='Retained volumes are missing'): setup.main()
    assert not events

def test_old_volume_reset_option_rejected(machine, monkeypatch):
    _, events = machine
    monkeypatch.setattr(setup.sys, 'argv', ['setup.py', '--reset-project'])
    with pytest.raises(SystemExit): setup.main()
    assert not events

@pytest.mark.parametrize('failure,phase', [('--check-existing', 'prepared'), ('print("clear")', 'clearing')])
def test_failure_stops_before_consumers_and_retains_retry_phase(machine, monkeypatch, failure, phase):
    records, events = machine
    original = setup.run
    def run(command, **kwargs):
        if failure in command: raise ValueError('expected failure')
        original(command, **kwargs)
    monkeypatch.setattr(setup, 'run', run)
    monkeypatch.setattr(setup.sys, 'argv', ['setup.py', '--clear-databases'])
    with pytest.raises(ValueError): setup.main()
    assert json.loads((records / 'setup-progress.json').read_text())['phase'] == phase
    assert not any(isinstance(e, list) and e[-3:] == ['memory-worker', 'evidence-worker', 'frontend'] for e in events)

class SQL(str):
    def format(self, *args): return SQL(str(self).format(*args))
    def join(self, items): return SQL(str(self).join(items))

@pytest.mark.parametrize('auth_fails', [False, True])
def test_auth_first_sql_restrict_and_graph_batches(monkeypatch, auth_fails):
    events = []
    monkeypatch.setitem(sys.modules, 'psycopg', SimpleNamespace(sql=SimpleNamespace(SQL=SQL, Identifier=lambda *p: SQL('.'.join('"'+v+'"' for v in p)))))
    class Cursor:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def execute(self, query, params=None): events.append((str(query), params))
        def fetchall(self): return [('agent_sessions',), ('evidence_sources',)]
    connection = SimpleNamespace(cursor=Cursor, commit=lambda: events.append('commit'))
    batches = iter([5000, 3, 0])
    class Graph:
        def run(self, query):
            events.append(query)
            if query.startswith('RETURN') and auth_fails: raise ValueError('invalid credentials')
            return SimpleNamespace(consume=lambda: None, single=lambda: {'deleted': next(batches)})
    if auth_fails:
        with pytest.raises(ValueError): clear.clear_records(connection, Graph())
        assert len(events) == 1
    else:
        clear.clear_records(connection, Graph())
        truncate = next(e[0] for e in events if isinstance(e, tuple) and e[0].startswith('TRUNCATE'))
        assert truncate.endswith('RESTART IDENTITY RESTRICT') and 'CASCADE' not in truncate
        assert 'evidence_categories' not in clear.TABLES
        deletes = [e for e in events if isinstance(e, str) and e.startswith('MATCH')]
        assert len(deletes) == 3 and all('LIMIT 5000' in e for e in deletes)
        assert events.index('commit') < events.index(deletes[0])
