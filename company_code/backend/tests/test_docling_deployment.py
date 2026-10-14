"""Image reclamation must preserve databases, reject other users and resume safely."""

import importlib
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/company/docling_runtime"))
deploy = importlib.import_module("deploy")
BACKEND = "a" * 64
FRONTEND = "b" * 64
POSTGRES = "c" * 64
NEO4J = "d" * 64


@pytest.fixture
def machine(tmp_path, monkeypatch):
    records = tmp_path / "records"
    records.mkdir()
    monkeypatch.setattr(deploy, "RECORDS", records)
    containers = {"backend": BACKEND, "memory-worker": BACKEND, "evidence-worker": BACKEND,
                  "frontend": FRONTEND, "postgres": POSTGRES, "neo4j": NEO4J}
    images = set(containers.values())
    events, external = [], set()
    monkeypatch.setattr(deploy, "image_id", lambda name: containers[name])
    monkeypatch.setattr(deploy, "exists", lambda kind, name: name in (containers if kind == "container" else images))
    monkeypatch.setattr(deploy, "inspect_mounts", lambda stores: events.append(("mounts", tuple(stores))))
    def output(command):
        image = next(item.split("=", 1)[1] for item in command if item.startswith("ancestor="))
        return "\n".join([name for name, actual in containers.items() if actual == image] + list(external))
    monkeypatch.setattr(deploy, "output", output)
    def run(command, **kwargs):
        events.append(command)
        if command[:2] == ["podman", "rm"]:
            containers.pop(command[2])
        if command[:2] == ["podman", "rmi"]:
            assert command[2] not in {POSTGRES, NEO4J}
            assert command[2] not in containers.values()
            images.remove(command[2])
        return SimpleNamespace(stdout="")
    monkeypatch.setattr(deploy, "run", run)
    return SimpleNamespace(records=records, containers=containers, images=images, events=events, external=external, run=run)


def test_cleanup_only_removes_recorded_app_images_and_retains_upload_volumes(machine):
    deploy.reclaim_app_images()
    assert machine.containers == {"postgres": POSTGRES, "neo4j": NEO4J}
    assert machine.images == {POSTGRES, NEO4J}
    removed = [event for event in machine.events if isinstance(event, list) and event[:2] == ["podman", "rm"]]
    assert {event[2] for event in removed} == set(deploy.APP_NAMES)
    assert all("--force" not in event and "-f" not in event and "-v" not in event for event in removed)
    assert json.loads((machine.records / "reclaim-state.json").read_text())["phase"] == "reclaimed"


def test_image_used_by_unrelated_container_fails_before_any_removal(machine):
    machine.external.add("unrelated-project")
    with pytest.raises(ValueError, match="another container"):
        deploy.reclaim_app_images()
    assert not any(isinstance(event, list) for event in machine.events)


def test_database_image_is_never_a_cleanup_candidate(machine):
    machine.containers["backend"] = POSTGRES
    with pytest.raises(ValueError, match="protected image"):
        deploy.reclaim_app_images()
    assert "backend" in machine.containers and POSTGRES in machine.images


def test_mount_mismatch_fails_before_cleanup(machine, monkeypatch):
    def mismatch(stores):
        raise ValueError("Unexpected persistent volume")
    monkeypatch.setattr(deploy, "inspect_mounts", mismatch)
    with pytest.raises(ValueError, match="persistent volume"):
        deploy.reclaim_app_images()
    assert not any(isinstance(event, list) for event in machine.events)


def test_interrupted_cleanup_resumes_after_some_containers_and_images_disappear(machine, monkeypatch):
    failed = False
    def fail_once(command, **kwargs):
        nonlocal failed
        if command[:3] == ["podman", "rmi", FRONTEND] and not failed:
            failed = True
            raise subprocess.CalledProcessError(2, command)
        return machine.run(command, **kwargs)
    monkeypatch.setattr(deploy, "run", fail_once)
    with pytest.raises(subprocess.CalledProcessError):
        deploy.reclaim_app_images()
    assert "backend" not in machine.containers and BACKEND not in machine.images
    deploy.reclaim_app_images()
    assert machine.images == {POSTGRES, NEO4J}
    previous = len(machine.events)
    deploy.reclaim_app_images()
    assert len(machine.events) == previous


def test_corrupted_image_record_cannot_remove_arbitrary_objects(machine):
    (machine.records / "reclaim-state.json").write_text(json.dumps({"phase": "captured", "containers": {"postgres": POSTGRES}, "images": [POSTGRES]}))
    with pytest.raises(ValueError, match="identities"):
        deploy.reclaim_app_images()
    assert POSTGRES in machine.images


@pytest.mark.parametrize("mode", ["success", "failure", "empty"])
def test_backup_is_only_finalized_on_success(tmp_path, monkeypatch, mode):
    def dump(command, stdout):
        if mode != "empty":
            stdout.write(b"backup")
        if mode == "failure":
            raise subprocess.CalledProcessError(1, command)
    monkeypatch.setattr(deploy, "run", dump)
    if mode == "success":
        backup = deploy.database_backup(tmp_path)
        assert (backup / "before-docling.dump").read_bytes() == b"backup"
    else:
        with pytest.raises((ValueError, subprocess.CalledProcessError)):
            deploy.database_backup(tmp_path)
        assert not list(tmp_path.rglob("before-docling.dump"))


def test_low_space_order_reclaims_then_backs_up_then_builds_before_migration(tmp_path, monkeypatch):
    repo = tmp_path / "repository"
    (repo / "backend/app").mkdir(parents=True)
    migration = repo / "backend/migrations/20261008_docling_preparation.sql"
    migration.parent.mkdir()
    migration.write_text("BEGIN; COMMIT;")
    monkeypatch.setattr(deploy, "REPO", repo)
    monkeypatch.setattr(deploy, "RECORDS", tmp_path / "records")
    monkeypatch.setattr(deploy.sys, "platform", "linux")
    monkeypatch.setattr(deploy.sys, "argv", ["deploy.py", "--reclaim-app-images", "--backup-dir", str(tmp_path / "backups")])
    monkeypatch.setattr(deploy, "inspect_mounts", lambda stores: None)
    monkeypatch.setattr(deploy, "output", lambda command: str(repo) if command[:2] == ["podman", "info"] else "0")
    monkeypatch.setattr(deploy, "image_id", lambda name: BACKEND)
    events = []
    monkeypatch.setattr(deploy, "reclaim_app_images", lambda: events.append("reclaim"))
    monkeypatch.setattr(deploy, "database_backup", lambda root: events.append("backup") or root)
    def run(command, **kwargs):
        if "build" in command:
            events.append("build")
        if command[:3] == ["podman", "exec", "-i"]:
            events.append("migration")
        if "up" in command:
            events.append("recreate")
    monkeypatch.setattr(deploy, "run", run)
    deploy.main()
    assert events == ["reclaim", "backup", "build", "migration", "recreate"]
