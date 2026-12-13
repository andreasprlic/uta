---
type: Workflow Step
title: splign-manual
description: Loads hand-curated splign alignments described by a txdata.yaml into the working UTA schema.
resource: https://github.com/invitae/uta/blob/main/misc/splign-manual/uta-splign-manual
tags: [workflow, splign, manual]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T00:30:00Z }
sources:
  - id: script
    resource: https://github.com/invitae/uta/blob/main/misc/splign-manual/uta-splign-manual
    title: misc/splign-manual/uta-splign-manual
  - id: readme
    resource: https://github.com/invitae/uta/blob/main/README.md#2c-manual-splign-transcripts
    title: README 2C
---

# Inputs

`$UTA_SPLIGN_MANUAL_DIR` must contain `splign-manual/txdata.yaml` (transcript metadata) and `splign-manual/alignments/*.splign`. The repo ships a set in `loading/data/splign-manual/`.[^readme]

# Steps

1. `sbin/generate-loading-data` turns the alignments and txdata into `txinfo.gz` and `exonset.gz`.
2. `seqrepo export` writes the transcript sequences to `seqs.fa.gz`. The transcripts must already be in SeqRepo.
3. `sbin/fasta-to-seqinfo` → `seqinfo.gz`.
4. `load-seqinfo` → `load-txinfo` → `load-exonset` → `align-exons`.[^script]

Outputs and logs go to `splign-manual/` subdirectories of the work and log dirs.

# Running it as a pass

The script loads into the schema `uta`, which is hard-coded as `schema_name` in `src/uta/models.py`. It doesn't clone, rename or dump anything, and its `source_uta_v` argument is parsed but never used.[^script] Since [uta-load](/workflow/uta-load.md) renames `uta` at the end of every pass, wrap it like this. It is chained like any other [pass](/workflow/update-procedure.md#passes-must-be-chained):

```bash
export UTA_SPLIGN_MANUAL_DIR=$(pwd)/loading/data/splign-manual/
export UTA_ETL_OLD_UTA_VERSION=$UTA_ETL_NEW_UTA_VERSION   # previous pass's output
export UTA_ETL_NEW_UTA_VERSION=uta_20240512c

docker compose run --rm uta-load bash -c \
  "etc/scripts/delete-schema.sh uta && etc/scripts/create-new-schema.sh $UTA_ETL_OLD_UTA_VERSION uta"

docker compose -f docker-compose.yml -f misc/splign-manual/docker-compose-splign-manual.yml run splign-manual

docker compose run --rm uta-load bash -c \
  "psql -h localhost -U uta_admin -d uta -c 'DROP SCHEMA IF EXISTS $UTA_ETL_NEW_UTA_VERSION CASCADE' && \
   psql -h localhost -U uta_admin -d uta -c 'ALTER SCHEMA uta RENAME TO $UTA_ETL_NEW_UTA_VERSION' && \
   pg_dump -h localhost -U uta_admin -d uta -n $UTA_ETL_NEW_UTA_VERSION | gzip -c > /uta-load/work/$UTA_ETL_NEW_UTA_VERSION.pgd.gz"
```

The `splign-manual` service isn't in the root `docker-compose.yml`, so it needs the `-f` overlay. These wrapper steps were written from the code and haven't been run yet. The service mounts `seqrepo-volume` (added 2026-12-14), which steps 2 to 4 need for SeqRepo. The real fix would be for `uta-splign-manual` to clone and dump the way `uta-load` does. See [known issues](/operations/known-issues.md#pass-chaining).

[^script]: misc/splign-manual/uta-splign-manual
[^readme]: README 2C
