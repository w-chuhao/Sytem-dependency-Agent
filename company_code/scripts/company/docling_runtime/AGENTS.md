# Host Docling helper map

`manager.py` dispatches start, status, smoke, stop, rebuild and model actions.
`install.py` and `requirements.txt` own the temporary Python installation;
`service.py`, `probe.py` and `smoke.py` check conversion readiness;
`deploy.py` and `setup.py` coordinate deployment/setup; `common.py` shares
paths and private-record helpers. `database_clear.py` is an explicit data
operation, not a routine converter repair.

Start at `../docling-runtime.sh` and the matching action in `manager.py`.
Read `../../../../handover/setup-instructions/04-temporary-docling.md` for
operator context. Preserve the private runtime-records directory generated at
runtime and all named volumes.

Saved-lock mismatch: compare Python, architecture, OS and exact requirements
bytes first. November 2 hashes proved CRLF-only drift; normalize to LF and keep
the lock. Do not regenerate records as a routine repair. See the handover's
Docling troubleshooting section; host launch and backend refresh are separate.
