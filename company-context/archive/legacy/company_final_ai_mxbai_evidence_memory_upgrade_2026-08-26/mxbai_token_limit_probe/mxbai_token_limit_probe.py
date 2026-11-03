"""Black-box MXBAI input-cap and silent-truncation probe for the company smoke-test host."""

import argparse
import math
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv(Path(__file__).with_name(".env"))


def required(*names: str) -> str:
    """Read the first non-empty compatible environment variable without printing it."""
    for name in names:
        value = os.getenv(name, "").strip()
        if value:
            return value
    raise ValueError(f"Set one of: {', '.join(names)}")


def cosine_distance(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        raise ValueError("Received a zero-norm embedding.")
    return 1.0 - dot / (left_norm * right_norm)


def concise_error(error: Exception) -> str:
    """Keep provider diagnostics readable without echoing configuration values."""
    message = " ".join(str(error).split())
    return f"{type(error).__name__}: {message[:240]}"


def embed(client: OpenAI, model: str, text: str, expected_dimensions: int) -> list[float]:
    # Do not send dimensions=. The endpoint owns its native 1024-vector shape.
    response = client.embeddings.create(model=model, input=text)
    vector = [float(value) for value in response.data[0].embedding]
    if len(vector) != expected_dimensions:
        raise ValueError(f"Expected {expected_dimensions} dimensions; received {len(vector)}.")
    return vector


def make_input(prefix_units: int, tail_word: str, tail_repetitions: int) -> str:
    # Units are repeated synthetic words, not tokenizer tokens.
    return ("filler " * prefix_units) + ((tail_word + " ") * tail_repetitions)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Probe an OpenAI-compatible MXBAI endpoint for input caps and likely silent truncation."
    )
    parser.add_argument(
        "--units",
        type=int,
        nargs="+",
        default=[0, 100, 250, 500, 750, 1000, 1500, 2000, 4000],
        help="Synthetic repeated-word prefix sizes. These are not MXBAI token counts.",
    )
    parser.add_argument("--tail-repetitions", type=int, default=8)
    args = parser.parse_args()

    certificate = os.getenv("SSL_CERT_FILE", "").strip()
    if certificate and not Path(certificate).is_file():
        raise ValueError(f"SSL_CERT_FILE does not exist: {certificate}")

    expected_dimensions = int(os.getenv("EMBEDDING_DIMENSIONS", "1024"))
    client = OpenAI(
        api_key=required("LITELLM_API_KEY", "AI_MODEL_API_KEY"),
        base_url=required("LITELLM_BASE_URL", "AI_MODEL_BASE_URL"),
        # A slow upstream retry is not evidence of a token limit.  Keep the
        # experiment responsive; the LiteLLM proxy can otherwise retry 500s
        # for several minutes per row.
        timeout=float(os.getenv("AI_REQUEST_TIMEOUT_SECONDS", "25")),
        max_retries=0,
    )
    model = required("EMBEDDING_MODEL", "AI_EMBEDDING_MODEL")

    # Do this first. A provider failure here is unrelated to maximum input size.
    try:
        health_vector = embed(
            client,
            model,
            "Payment API depends on the authentication service.",
            expected_dimensions,
        )
    except Exception as error:
        print("Health check failed before truncation testing:")
        print(concise_error(error))
        print("Fix this normal embedding request first; do not interpret it as an input-limit result.")
        return 2

    print(f"Health check passed: {len(health_vector)} dimensions")
    print("Units are repeated synthetic words, not exact MXBAI tokens.")
    print()
    print("units | repeat distance | tail distance | result")
    print("-" * 64)

    baseline_tail_distance: float | None = None
    for units in args.units:
        text_a = make_input(units, "aardvark", args.tail_repetitions)
        text_b = make_input(units, "xylophone", args.tail_repetitions)
        try:
            vector_a1 = embed(client, model, text_a, expected_dimensions)
            vector_a2 = embed(client, model, text_a, expected_dimensions)
            vector_b = embed(client, model, text_b, expected_dimensions)
        except Exception as error:
            print(f"{units:5d} | request failed: {concise_error(error)}")
            continue

        repeat_distance = cosine_distance(vector_a1, vector_a2)
        tail_distance = cosine_distance(vector_a1, vector_b)
        if baseline_tail_distance is None:
            baseline_tail_distance = tail_distance

        # A truncation experiment only works when repeat calls are stable.
        # If embeddings for exactly the same input differ appreciably, a
        # difference between the two tail variants cannot be attributed to
        # either the tail or truncation.
        if repeat_distance > 0.01:
            result = "UNSTABLE OUTPUT — cannot assess"
        else:
            likely_truncated = (
                baseline_tail_distance > 1e-4
                and tail_distance <= max(repeat_distance * 5, 1e-6)
            )
            result = "LIKELY TAIL TRUNCATED" if likely_truncated else "tail still affects embedding"
        print(f"{units:5d} | {repeat_distance:15.8g} | {tail_distance:13.8g} | {result}")

    print()
    print("A request failure suggests an endpoint cap. A tail-distance collapse suggests silent truncation.")
    print("UNSTABLE OUTPUT means the endpoint/proxy must be fixed before this test is meaningful.")
    print("If a transition appears, retest nearby values with: --units 400 450 500 550 600")
    return 0


if __name__ == "__main__":
    sys.exit(main())
