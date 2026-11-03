"""Process one evidence job at a time without delaying memory ingestion."""

import argparse
import time
from threading import Event, Thread

from .services.evidence import EvidenceService


def process_once(service: EvidenceService) -> list[dict]:
    service.repository.recover_stalled_jobs()
    jobs = service.repository.claim_jobs(1)
    results = []
    for job in jobs:
        stopped = Event()

        def heartbeat():
            while not stopped.wait(30):
                try:
                    service.repository.touch_job(job["id"])
                except Exception:
                    # The operation reports its own DB failure; avoid logging source data.
                    print("[EvidenceWorker] Job heartbeat unavailable.")

        thread = Thread(target=heartbeat, daemon=True)
        thread.start()
        try:
            results.append(service._process_job(job))
        finally:
            stopped.set()
            thread.join(timeout=5)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--loop", action="store_true")
    args = parser.parse_args()
    service = EvidenceService()
    while True:
        results = process_once(service)
        if results:
            print("[EvidenceWorker]", results)
        if not args.loop:
            return
        time.sleep(5)


if __name__ == "__main__":
    main()
