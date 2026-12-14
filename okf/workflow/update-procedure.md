---
type: Playbook
title: UTA update procedure
description: End-to-end steps to build a new UTA release and update SeqRepo with docker compose.
tags: [workflow, playbook, docker]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T00:30:00Z }
sources:
  - id: readme
    resource: https://github.com/invitae/uta/blob/main/README.md#uta-update-procedure
    title: README, UTA update procedure
  - id: compose
    resource: https://github.com/invitae/uta/blob/main/docker-compose.yml
    title: docker-compose.yml
---

For a regular update from the latest release, follow the [run checklist](/workflow/run-checklist.md).

# Prerequisites

Docker, about 13 GB free for SeqRepo plus room for NCBI downloads, and network access to `dl.biocommons.org` and `ftp.ncbi.nlm.nih.gov` (rsync). All services use `network_mode: host`.[^compose]

# 0. Setup

```bash
mkdir -p $(pwd)/ncbi-data $(pwd)/output/artifacts $(pwd)/output/logs

export UTA_ETL_OLD_UTA_IMAGE_TAG=uta_20210129b
export UTA_ETL_OLD_UTA_VERSION=$UTA_ETL_OLD_UTA_IMAGE_TAG
export UTA_ETL_NEW_UTA_VERSION=uta_20240512a
export UTA_ETL_NCBI_DIR=./ncbi-data
export UTA_ETL_WORK_DIR=./output/artifacts
export UTA_ETL_LOG_DIR=./output/logs

docker build --target uta -t uta-update .
```

See [environment variables](/operations/environment-variables.md).

# Passes must be chained

2A, 2B and 2C are separate passes, and each one builds on the schema the previous pass produced:[^readme]

* The extract steps all write the same intermediate file names into `$UTA_ETL_WORK_DIR`, so the nuclear and mito data can't share one load.
* [uta-load](/workflow/uta-load.md) always re-clones the working schema from `$UTA_ETL_OLD_UTA_VERSION`.

Before each pass after the first, set `UTA_ETL_OLD_UTA_VERSION` to the previous pass's `UTA_ETL_NEW_UTA_VERSION` and pick a new name for `UTA_ETL_NEW_UTA_VERSION`. Leave `UTA_ETL_OLD_UTA_IMAGE_TAG` alone, because the `uta` service and its healthcheck use it. Keep the `uta` container running between passes, because the intermediate schemas exist only there. If you skip the chaining, the later pass rebuilds from the original release and silently drops the earlier pass's data. Background: [known issues](/operations/known-issues.md#pass-chaining).

| Pass | `OLD_UTA_VERSION` | `NEW_UTA_VERSION` (example) |
|------|-------------------|-----------------------------|
| 2A nuclear | `uta_20210129b` | `uta_20240512a` |
| 2B mito | `uta_20240512a` | `uta_20240512b` |
| 2C splign-manual | `uta_20240512b` | `uta_20240512c` |

# 1. SeqRepo

```bash
docker compose run seqrepo-pull
```

About 30 minutes. See [seqrepo-pull](/workflow/seqrepo-pull.md).

# 2A. Nuclear transcripts

```bash
docker compose run ncbi-download
docker compose run uta-extract
docker compose run uta-check-transcripts   # optional
docker compose run seqrepo-load
docker compose run uta-load
```

[ncbi-download](/workflow/ncbi-download.md) → [uta-extract](/workflow/uta-extract.md) → [uta-check-transcripts](/workflow/uta-check-transcripts.md) → [seqrepo-load](/workflow/seqrepo-load.md) → [uta-load](/workflow/uta-load.md).

# 2B. Mitochondrial transcripts

Only after the 2A `uta-load` has finished:

```bash
export UTA_ETL_OLD_UTA_VERSION=$UTA_ETL_NEW_UTA_VERSION   # 2A output
export UTA_ETL_NEW_UTA_VERSION=uta_20240512b
docker compose -f docker-compose.yml -f misc/mito-transcripts/docker-compose-mito-extract.yml run mito-extract
docker compose run seqrepo-load
docker compose run uta-load
```

See [mito-extract](/workflow/mito-extract.md).

# 2C. Manual splign transcripts

The `splign-manual` service lives in `misc/splign-manual/docker-compose-splign-manual.yml`, not the root compose file. It loads into a `uta` working schema that it doesn't create, and it doesn't dump, so wrap it as described in [splign-manual](/workflow/splign-manual.md#running-it-as-a-pass).

# Result

The last pass's `$UTA_ETL_WORK_DIR/$UTA_ETL_NEW_UTA_VERSION.pgd.gz` is the release; earlier passes leave their own dumps alongside it, and SeqRepo's `master` instance in `seqrepo-volume` has been updated in place.[^readme] Review the [uta-diff](/workflow/uta-load.md#diff) output before publishing.

[^readme]: README, UTA update procedure
[^compose]: docker-compose.yml
