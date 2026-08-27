# Local Podman and Docling Test Fix

This is a reference bundle for the company Linux/Podman machine only. It
captures the exact files and commands used for the 2026-08-25 local test.

It is not a production deployment bundle. The Podman graph root below uses
`/tmp`, which is suitable only while the current workspace/pod remains alive.

## Included changes

- `backend/requirements.txt`: normal local Docling model dependencies plus the
  required SciPy runtime dependency.
- `backend/Dockerfile`: company Nexus/base-image Dockerfile; it does not use
  `download.pytorch.org` or a CPU-wheel requirements file.
- `podman/storage.conf`: rootless Podman graph-root override for the 500 GB
  filesystem.
- `COMMANDS.md`: preserve volumes, move storage, build, verify, and use the
  faster backend-only rebuild path.

Copy the files only into the matching paths of the company checkout. Keep its
existing `backend/config/pip.conf`, `backend/config/debian.sources`, `.env`,
and Compose/database configuration.
