"""Existing text-client contracts for quiet structured evaluator calls."""

import importlib.util
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

import pytest


def load_client(monkeypatch):
    """Load the environment's actual client using isolated config/SDK stubs."""
    prefix = "isolated_evaluation_client"
    settings = SimpleNamespace(
        ai_model_name="main", ai_verifier_model="existing-verifier", ai_model_api_key="test-only",
        ai_model_base_url="https://example.invalid", ai_model_max_output_tokens=4096,
        ai_verifier_max_output_tokens=16384, ai_request_timeout_seconds=10,
    )
    config = ModuleType(prefix + ".core.config")
    config.get_settings = lambda: settings
    constants = ModuleType(prefix + ".services.shared.constants")
    for name in ("GRAPH_CONTEXT_FIELDS", "GRAPH_EXPLANATION_INSTRUCTIONS",
                 "GRAPH_EXPLANATION_TASK_INSTRUCTIONS", "TOOL_RESULT_EXPLANATION_INSTRUCTIONS"):
        setattr(constants, name, "")
    from backend.app.services import ai_context
    monkeypatch.setitem(sys.modules, prefix + ".services.ai_context", ai_context)
    monkeypatch.setitem(sys.modules, config.__name__, config)
    monkeypatch.setitem(sys.modules, constants.__name__, constants)
    sdk = ModuleType("openai")
    sdk.OpenAI = lambda **kwargs: None
    monkeypatch.setitem(sys.modules, "openai", sdk)
    path = Path(__file__).resolve().parents[1] / "app/services/ai_model/ai_clients.py"
    name = prefix + ".services.ai_model.ai_clients"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("quiet", [False, True])
@pytest.mark.parametrize("purpose", ["generation", "evidence retrieval relevance evaluation"])
def test_structured_judge_requests_and_quiet_option_preserve_default_calls(monkeypatch, capsys, quiet, purpose):
    module = load_client(monkeypatch)
    client = module.AITextClient(model="existing-verifier", log_requests=not quiet)
    requests = []
    def generate(**kwargs):
        requests.append(kwargs)
        return SimpleNamespace(text='{"judgments": []}', choices=[SimpleNamespace(
            message=SimpleNamespace(content='{"judgments": []}'), finish_reason="stop")])
    sdk = SimpleNamespace(models=SimpleNamespace(generate_content=generate),
                          chat=SimpleNamespace(completions=SimpleNamespace(create=generate)))
    client._get_client = lambda: sdk
    if hasattr(client, "_text_generation_config"):
        client._text_generation_config = lambda tokens, structured: SimpleNamespace(structured=structured)
    assert client.generate_text("test", purpose, max_output_tokens=100) == '{"judgments": []}'
    assert bool(capsys.readouterr().out) is (not quiet)
    request = requests[0]
    assert request["model"] == "existing-verifier"
    structured = purpose == "evidence retrieval relevance evaluation"
    if "config" in request:
        assert request["config"].structured is structured
        if structured:
            assert request["config"].temperature == 0
    else:
        assert ("response_format" in request) is structured
        assert request["temperature"] == 0


def test_evaluator_has_at_most_one_transient_retry_and_no_stdout(monkeypatch, capsys):
    module = load_client(monkeypatch)
    client = module.AITextClient(model="existing-verifier", max_retries=1, retry_delay_seconds=0, log_requests=False)
    attempts = []
    def unavailable(**kwargs):
        attempts.append(kwargs)
        error = RuntimeError("provider unavailable")
        error.status_code = 503
        raise error
    client._get_client = lambda: SimpleNamespace(
        models=SimpleNamespace(generate_content=unavailable),
        chat=SimpleNamespace(completions=SimpleNamespace(create=unavailable)),
    )
    if hasattr(client, "_text_generation_config"):
        client._text_generation_config = lambda *args: SimpleNamespace()
    with pytest.raises(RuntimeError):
        client.generate_text("test", "evidence retrieval relevance evaluation", max_output_tokens=100)
    assert len(attempts) == 2
    assert capsys.readouterr().out == ""


def test_judge_without_output_override_inherits_environment_client_defaults(monkeypatch):
    module = load_client(monkeypatch)
    client = module.AITextClient(model="existing-verifier", log_requests=False)
    requests = []
    def generate(**kwargs):
        requests.append(kwargs)
        return SimpleNamespace(text='{"judgments": []}', choices=[SimpleNamespace(
            message=SimpleNamespace(content='{"judgments": []}'), finish_reason="stop")])
    client._get_client = lambda: SimpleNamespace(
        models=SimpleNamespace(generate_content=generate),
        chat=SimpleNamespace(completions=SimpleNamespace(create=generate)),
    )
    if hasattr(client, "_text_generation_config"):
        client._text_generation_config = lambda tokens, structured: SimpleNamespace(max_output_tokens=tokens)
    client.generate_text("test", "evidence retrieval relevance evaluation")
    request = requests[0]
    if "max_tokens" in request:
        assert request["max_tokens"] == 16384
    else:
        assert request["config"].max_output_tokens is None
