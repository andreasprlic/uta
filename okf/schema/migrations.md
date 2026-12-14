---
type: Reference
title: Alembic migrations
description: The linear Alembic revision chain for the UTA schema and how migrations run during an update.
resource: https://github.com/invitae/uta/blob/main/src/alembic/versions
tags: [schema, alembic, migrations]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: versions
    resource: https://github.com/invitae/uta/blob/main/src/alembic/versions
    title: src/alembic/versions
  - id: readme
    resource: https://github.com/invitae/uta/blob/main/README.md#migrations
    title: README, Migrations
  - id: pr19
    resource: https://github.com/invitae/uta/pull/19
    title: IPVC-2323 add Alembic schema migrations
---

# Chain

Oldest first. `head` is `3b7d2c9e1f40`.[^versions]

| Revision | Change | Ticket |
|----------|--------|--------|
| `edadb97f6502` | Initial state: schema as of uta_20210129b | IPVC-2323 |
| `cc51f50ae896` | `associated_accessions` model | IPVC-2265 |
| `a697b584f699` | `transcript.codon_table` | IPVC-2280 |
| `595a586e6de7` | Add `gene_id` to gene and transcript (nullable) | IPVC-2264 |
| `f85dd97bd9f5` | Set `gene_id` NOT NULL, primary and foreign keys | IPVC-2264 |
| `14eed54ff90d` | `translation_exception` table | IPVC-2390 |
| `f885cb84efce` | Fix `tx_alt_exon_pairs_v` | IPVC-2425 |
| `19561fe444c8` | `tx_exon_aln_mv` materialized view | IPVC-2422 |
| `77076df4224c` | Index on `transcript.hgnc` | IPVC-2695 |
| `3b7d2c9e1f40` | `gene.hgnc_id` (indexed), filled from `gene.xrefs`; schema 1.3 | uta_20261214 |

# During an update

[uta-load](/workflow/uta-load.md) runs `alembic -c etc/alembic.ini upgrade head` on the working `uta` schema after cloning the previous release, then `uta update-meta-data`. A source schema that predates Alembic must first be stamped and backfilled, as in the [gene_id backfill](/one-time/gene-id-backfill.md).

# Adding a migration

```bash
alembic -c etc/alembic.ini revision --autogenerate -m "description"
# edit upgrade()/downgrade() in src/alembic/versions/
alembic -c etc/alembic.ini upgrade head
alembic -c etc/alembic.ini downgrade -1     # undo the last one
```

When the change alters the schema contract, bump `schema_version` in `src/uta/models.py` too. See [schema versioning](/concepts/schema-versioning.md).[^readme]

[^versions]: src/alembic/versions
[^readme]: README, Migrations
