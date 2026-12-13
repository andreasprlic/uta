---
type: Reference
title: Environment variables
description: Variables read by docker-compose.yml and the misc/ compose files during a UTA update.
tags: [config, docker, environment]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T00:30:00Z }
sources:
  - id: compose
    resource: https://github.com/invitae/uta/blob/main/docker-compose.yml
    title: docker-compose.yml
  - id: models
    resource: https://github.com/invitae/uta/blob/main/src/uta/models.py
    title: src/uta/models.py
---

| Variable | Used by | Meaning |
|----------|---------|---------|
| `UTA_ETL_OLD_UTA_IMAGE_TAG` | `uta` service | `biocommons/uta` image tag holding the source release, e.g. `uta_20210129b` |
| `UTA_ETL_OLD_UTA_VERSION` | `uta-load`, `uta-check-transcripts`, `splign-manual` | Source schema for this pass. The image tag for the first pass, then the previous pass's `NEW_UTA_VERSION` ([chaining](/workflow/update-procedure.md#passes-must-be-chained)). |
| `UTA_ETL_NEW_UTA_VERSION` | `uta-load`, `uta-gene-update` | Destination schema and dump name, e.g. `uta_20240915` |
| `UTA_ETL_NCBI_DIR` | `ncbi-download`, `uta-extract` | Local NCBI mirror (`./ncbi-data`) |
| `UTA_ETL_WORK_DIR` | most services | Intermediate files and final dump (`./output/artifacts`) |
| `UTA_ETL_LOG_DIR` | most services | Per-step logs (`./output/logs`) |
| `UTA_SPLIGN_MANUAL_DIR` | `splign-manual` | Directory containing `splign-manual/txdata.yaml` and `alignments/` |
| `UTA_USE_SCHEMA` | `uta` CLI | `false` makes SQLAlchemy models schema-less, so `search_path` picks the schema. Used by the check commands.[^models] |
| `UTA_VERSION`, `SEQREPO_DIR`, `WORK_DIR` | `misc/check-transl-except` | Schema to check, SeqRepo `master` path, input/output dir |

The services connect to PostgreSQL on `localhost` as `uta_admin` (trust auth) through `etc/global.conf` and `etc/uta_dev@localhost.conf`. SeqRepo is read from `/biocommons/dl.biocommons.org/seqrepo/master`.[^compose]

[^compose]: docker-compose.yml
[^models]: src/uta/models.py
