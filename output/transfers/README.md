# Historical transfer archives

This folder retains dated ZIP archives for the separate company/Linux Coder machine. They are historical overlays and supporting artifacts, not the primary source of truth.

Before using an archive:

1. Read [the company context guide](../../docs/company-context/README.md).
2. Compare its dated files with [the current company code snapshot](../../company_code/README.md) and with the live company checkout.
3. Apply only the newer, missing changes that are compatible with the company provider-neutral setup.
4. Never replace `.env`, certificates, credentials, named volumes, or a complete company AI client/configuration directory from a transfer.

The extracted folders that exactly duplicate a ZIP can be removed after verification; the ZIP archive remains as the portable source record. Non-duplicate folders stay until they are independently reconciled.
