"""Direct-conversion boundary, offline execution and retained ingestion contracts."""

from pathlib import Path
from types import SimpleNamespace
import json
import os
import subprocess
import sys

import pytest

from backend.app.core.config import Settings
from backend.app.services.evidence.conversion import local, local_runner
from backend.app.services.evidence.conversion.local import PythonDoclingConverter
from backend.app.services.evidence.conversion.preparation import DocumentPreparationService
from backend.tests.test_docling_conversion import build_service, document


def config(tmp_path):
    return SimpleNamespace(docling_python_executable=sys.executable, docling_python_version="2.92.0",
        docling_artifacts_path=str(tmp_path / "models"), docling_ocr_languages=["en"],
        docling_num_threads=2, docling_max_pages=200, evidence_max_upload_bytes=100000,
        docling_timeout_seconds=20)


def fake_runner(tmp_path, monkeypatch, script):
    runner = tmp_path / "local_runner.py"
    runner.write_text(script, encoding="utf-8")
    monkeypatch.setattr(local, "__file__", str(tmp_path / "local.py"))
    source = tmp_path / "source.md"
    source.write_text("Private document", encoding="utf-8")
    return source


def test_actual_child_process_preserves_json_without_credentials(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_MODEL_API_KEY", "must-not-inherit")
    monkeypatch.setenv("POSTGRES_DSN", "must-not-inherit")
    monkeypatch.setenv("HTTP_PROXY", "must-not-inherit")
    source = fake_runner(tmp_path, monkeypatch, '''import sys, json, os
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_text())
assert not any(k in os.environ for k in ['AI_MODEL_API_KEY', 'POSTGRES_DSN', 'HTTP_PROXY'])
assert os.environ['HF_HUB_OFFLINE']=='1'
assert r['format']=='md' and r['maxPages']==200
assert Path(r['source']).read_text()=='Private document'
Path(r['output']).write_text(json.dumps({'status':'success','document':{'body':{'children':[]},'texts':[]},'warningCount':0}))
''')
    converted = PythonDoclingConverter(config(tmp_path)).convert(source, "runbook.md")
    assert converted["body"] == {"children": []}


def test_hard_timeout_stops_the_conversion_process(tmp_path, monkeypatch):
    source = fake_runner(tmp_path, monkeypatch, "import time; time.sleep(30)")
    settings = config(tmp_path)
    settings.docling_timeout_seconds = 0.2
    with pytest.raises(ValueError, match="timed out"):
        PythonDoclingConverter(settings).convert(source, "scan.pdf")


@pytest.mark.parametrize("result,exit_code,message", [
    ({"status": "failure", "error": "missing_models"}, 1, "model files are missing"),
    ({"status": "failure", "error": "dependencies"}, 1, "dependencies are incomplete"),
    ({"status": "failure", "error": "version"}, 1, "version does not match"),
    ({"status": "partial_success", "document": {}}, 0, "failed or was incomplete"),
    ({"status": "success", "document": None}, 0, "no structured document"),
])
def test_failure_results_do_not_become_evidence(tmp_path, monkeypatch, result, exit_code, message):
    source = fake_runner(tmp_path, monkeypatch,
        "import sys,json\nfrom pathlib import Path\nr=json.loads(Path(sys.argv[1]).read_text())\n"
        + f"Path(r['output']).write_text({json.dumps(json.dumps(result))})\nsys.exit({exit_code})\n")
    with pytest.raises(ValueError, match=message):
        PythonDoclingConverter(config(tmp_path)).convert(source, "file.md")


def test_missing_interpreter_is_actionable(tmp_path):
    source = tmp_path / "source.md"
    source.write_text("content")
    settings = config(tmp_path)
    settings.docling_python_executable = str(tmp_path / "missing-python")
    with pytest.raises(ValueError, match="runtime is unavailable"):
        PythonDoclingConverter(settings).convert(source, "file.md")


def test_network_attempt_is_blocked_before_connecting():
    script = f'''import runpy,socket
r=runpy.run_path({str(Path(local_runner.__file__).resolve())!r})
r['disable_network']()
try:
    socket.create_connection(('127.0.0.1',9),timeout=1)
except PermissionError:
    print('blocked')
else:
    raise RuntimeError('Network was allowed')
'''
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
    assert "blocked" in result.stdout


def test_python_backend_reuses_artifact_and_never_calls_http(tmp_path, monkeypatch):
    service = build_service(tmp_path)
    service.settings.__dict__.update(config(tmp_path).__dict__)
    service.settings.docling_backend = "python"
    calls = []
    monkeypatch.setattr(PythonDoclingConverter, "convert", lambda *args: calls.append("python") or document())
    monkeypatch.setattr("backend.app.services.evidence.conversion.preparation.DoclingClient.convert", lambda *args: pytest.fail("Unexpected HTTP conversion"))
    queued = service.preview_upload(user_id="u", scope_id="team", category_slug="general_document", filename="runbook.md", content_type="", content=b"body")
    job = next(iter(service.repository.jobs.values()))
    source = service.repository.sources[job["source_id"]]
    for _ in range(2):
        DocumentPreparationService(service).process(job, source)
    assert calls == ["python"]
    assert source["metadata"]["conversion"]["backend"] == "python"
    confirmed = service.confirm(queued["sourceId"], scope_id="team", system_ids=[])
    indexing = next(j for j in service.repository.jobs.values() if str(j["id"]) == confirmed["jobId"])
    assert service._process_job(indexing)["status"] == "completed"
    assert calls == ["python"]


def test_company_settings_default_to_python_without_changing_embedding_dimension():
    settings = Settings(_env_file=None, AI_EMBEDDING_DIMENSIONS=2560)
    assert settings.docling_backend == "python"
    assert settings.docling_python_version == "2.92.0"
    assert settings.ai_embedding_dimensions == 2560


@pytest.mark.skipif(not os.environ.get("DOCLING_TEST_PYTHON"), reason="Optional real pinned Docling environment")
@pytest.mark.parametrize("suffix", [".md", ".markdown", ".html", ".htm", ".docx", ".pptx"])
def test_real_offline_document_conversion(tmp_path, suffix):
    source = tmp_path / ("smoke" + suffix)
    expected = "Payment gateway recovery procedure"
    if suffix == ".docx":
        from docx import Document
        doc = Document()
        doc.add_heading("Runbook", level=1)
        doc.add_paragraph(expected)
        doc.save(source)
    elif suffix == ".pptx":
        from pptx import Presentation
        presentation = Presentation()
        slide = presentation.slides.add_slide(presentation.slide_layouts[1])
        slide.shapes.title.text = "Runbook"
        slide.placeholders[1].text = expected
        presentation.save(source)
    else:
        source.write_text(f"<!DOCTYPE html><html><body><h1>Runbook</h1><p>{expected}</p></body></html>" if suffix in {".html", ".htm"} else f"# Runbook\n\n{expected}\n", encoding="utf-8")
    settings = config(tmp_path)
    settings.docling_python_executable = os.environ["DOCLING_TEST_PYTHON"]
    settings.docling_timeout_seconds = 120
    result = PythonDoclingConverter(settings).convert(source, source.name)
    assert expected in json.dumps(result)


def test_company_build_rejects_public_index_without_installing(monkeypatch):
    from backend import docling_install
    monkeypatch.setenv("PIP_INDEX_URL", "https://pypi.org/simple")
    monkeypatch.setattr(docling_install, "pip_setting", lambda key: "")
    monkeypatch.setattr(docling_install.subprocess, "call", lambda *args, **kwargs: pytest.fail("Must not install"))
    assert docling_install.main() == 1


def test_company_build_preserves_nexus_and_ca(monkeypatch):
    from backend import docling_install
    monkeypatch.setenv("PIP_INDEX_URL", "https://nexus.ngine.htd.gov.sg/repository/approved/simple")
    monkeypatch.delenv("PIP_TRUSTED_HOST", raising=False)
    monkeypatch.delenv("PIP_EXTRA_INDEX_URL", raising=False)
    monkeypatch.delenv("PIP_CERT", raising=False)
    monkeypatch.setenv("SSL_CERT_FILE", "/company/ca.crt")
    monkeypatch.setattr(docling_install, "pip_setting", lambda key: "")
    captured = {}
    def install(command, *, env):
        captured.update(command=command, env=env)
        return 0
    monkeypatch.setattr(docling_install.subprocess, "call", install)
    assert docling_install.main() == 0
    assert captured["env"]["PIP_CERT"] == "/company/ca.crt"
    assert captured["command"][captured["command"].index("--index-url") + 1].startswith("https://nexus.ngine.htd.gov.sg/")
