"""Optional bounded HTTP reranking of already authorized evidence passages."""

import json
import math
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


class EvidenceReranker:
    """Endpoint contract: query/documents/top_n -> results[index, relevance_score]."""

    def __init__(self, settings):
        self.settings = settings

    def score(self, query: str, passages: list[dict]) -> list[float]:
        settings = self.settings
        url = settings.evidence_reranker_url
        parsed = urlsplit(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username or parsed.password:
            raise ValueError("Evidence reranker requires an HTTP(S) endpoint without embedded credentials.")
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if settings.evidence_reranker_api_key:
            if parsed.scheme != "https":
                raise ValueError("Evidence reranker credentials require HTTPS.")
            headers["Authorization"] = "Bearer " + settings.evidence_reranker_api_key
        body = {"query": query[:2000], "documents": [item["text"][:settings.evidence_reranker_max_chars] for item in passages],
                "top_n": len(passages)}
        if settings.evidence_reranker_model:
            body["model"] = settings.evidence_reranker_model
        request = Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
        with urlopen(request, timeout=settings.evidence_reranker_timeout_seconds) as response:
            payload = response.read(1_000_001)
        if len(payload) > 1_000_000:
            raise ValueError("Evidence reranker response is too large.")
        results = json.loads(payload)["results"]
        scores = {}
        for result in results:
            index, score = result["index"], result["relevance_score"]
            if type(index) is not int or index in scores or not 0 <= index < len(passages):
                raise ValueError("Evidence reranker returned invalid passage indices.")
            score = float(score)
            if not math.isfinite(score):
                raise ValueError("Evidence reranker returned a non-finite score.")
            scores[index] = score
        if len(scores) != len(passages):
            raise ValueError("Evidence reranker must score every supplied passage.")
        return [scores[index] for index in range(len(passages))]
