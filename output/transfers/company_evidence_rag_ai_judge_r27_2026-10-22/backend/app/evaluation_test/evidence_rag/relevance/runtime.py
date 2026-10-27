"""Lazily bind evaluation to the configured verifier and existing provider client."""

from pathlib import Path

from .cache import JudgmentCache, fingerprint, write_private_json
from .service import EvidenceRelevanceJudge


def create_relevance_judge(report_path: Path | None, model_override: str | None = None) -> EvidenceRelevanceJudge:
    from ....core.config import BACKEND_DIR, get_settings
    from ....services.ai_model import AITextClient

    settings = get_settings()
    model = str(model_override or settings.ai_verifier_model or "").strip()
    directory = report_path.parent if report_path is not None else BACKEND_DIR / "evaluation_reports"
    return EvidenceRelevanceJudge(
        model=model,
        client_factory=lambda: AITextClient(model=model, max_retries=1, log_requests=False),
        cache=JudgmentCache(directory / ".relevance-judge-cache.json"),
        route_fingerprint=fingerprint(getattr(settings, "ai_model_base_url", "") or "configured-sdk"),
    )


def save_judge_details(judge: EvidenceRelevanceJudge, report_path: Path | None) -> Path:
    if report_path is None:
        from ....core.config import BACKEND_DIR
        report_path = BACKEND_DIR / "evaluation_reports" / "evaluation.json"
    path = report_path.with_suffix(".judge-details.json")
    write_private_json(path, judge.details())
    return path
