---
type: Playbook
title: gene_id backfill and schema upgrade
description: One-time upgrade of uta_20210129b to the gene_id-keyed schema, using Alembic migrations around a data backfill.
resource: https://github.com/invitae/uta/blob/main/misc/gene-update/upgrade-uta-schema.sh
tags: [one-time, migration, gene_id]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: script
    resource: https://github.com/invitae/uta/blob/main/misc/gene-update/upgrade-uta-schema.sh
    title: misc/gene-update/upgrade-uta-schema.sh
  - id: compose
    resource: https://github.com/invitae/uta/blob/main/misc/gene-update/docker-compose-gene-update.yml
    title: docker-compose-gene-update.yml
  - id: pr24
    resource: https://github.com/invitae/uta/pull/24
    title: IPVC-2264 add gene_id to UTA models
---

# Why

Older releases keyed `gene` by HGNC symbol. Since IPVC-2264, `gene.gene_id` (NCBI Gene ID) is the primary key and `transcript.gene_id` is a foreign key to it.[^pr24]

# Run

```bash
docker compose -f docker-compose.yml -f misc/gene-update/docker-compose-gene-update.yml run uta-gene-update
```

# Steps

The script hard-codes `source_uta_v=uta_20210129b`.[^script]

1. Clone `uta_20210129b` into a working schema `uta`. It also renames `uta_1_1`, which appears in the old dump.
2. `alembic stamp edadb97f6502` marks the initial state without running it.
3. `alembic upgrade 595a586e6de7` adds nullable `gene_id` columns.
4. `misc/gene-update/backfill_gene_id.py` fills them from `gene_update.tsv.gz` and `transcript_update.tsv.gz`, which are checked into the repo.
5. `alembic upgrade head` adds constraints and keys, then applies the later migrations.
6. Rename to the destination version and dump it to `/uta-gene-update/work/<dest>.pgd.gz`.

The result is the base that later regular [updates](/workflow/update-procedure.md) clone from. See [migrations](/schema/migrations.md).

[^script]: misc/gene-update/upgrade-uta-schema.sh
[^pr24]: IPVC-2264 add gene_id to UTA models
