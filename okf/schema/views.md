---
type: PostgreSQL Schema
title: UTA views and materialized views
description: Views the loader and consumers such as hgvs use, and the materialized views that need an explicit refresh.
tags: [schema, postgres, views]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T02:00:00Z }
sources:
  - id: initial
    resource: https://github.com/invitae/uta/blob/main/src/alembic/versions/edadb97f6502_initial_state.py
    title: Alembic initial state
  - id: mv
    resource: https://github.com/invitae/uta/blob/main/src/alembic/versions/19561fe444c8_create_materialized_view_for_tx_exon_.py
    title: Migration 19561fe444c8
  - id: loading
    resource: https://github.com/invitae/uta/blob/main/src/uta/loading.py
    title: uta.loading.refresh_matviews
---

# Key views

| View | Purpose |
|------|---------|
| `tx_alt_exon_pairs_v` | Pairs each transcript exon with the matching exon of each genome exon set, with `exon_aln_id` if already aligned. `align-exons` works through rows where it is null. Fixed in migration `f885cb84efce`. |
| `tx_exon_aln_v` | Exon-level transcript to genome alignment with CIGAR and aligned sequences. This is what hgvs uses for exon-level mapping. Like the pairs view, it includes every non-`transcript` method, archived `method/<hash>` sets too. |
| `tx_def_summary_v` / `_mv` | One row per exon set: `cds_md5`, exon fingerprint, `starts_i`, `ends_i`, `lengths`. |
| `tx_exon_set_summary_mv`, `exon_set_exons_fp_mv` | Supporting materialized views. |

The definitions are in the initial-state migration.[^initial]

# tx_exon_aln_mv

Migration `19561fe444c8` creates `tx_exon_aln_mv AS SELECT * FROM tx_exon_aln_v WITH NO DATA`, adds an index on `(tx_ac, alt_ac, alt_aln_method)`, then refreshes it straight away, so it is populated.[^mv] It was added in IPVC-2422. hgvs (checked 2026-12) queries the plain views `tx_exon_aln_v` and `tx_def_summary_v`, not this one.

**Size.** It has about one row per `exon_aln` row, aligned sequences included. In `uta_20240915` that was about 6.9 million rows and about 435 MB of `exon_aln` text, so the view is under about 1 GB on disk with its index.

**In dumps.** `pg_dump` writes no rows for a materialized view, only its definition and a `REFRESH MATERIALIZED VIEW` at the end, for views that were populated when dumped. So the view doesn't make the dump bigger; the cost moves to restore time, a large join over the exon tables. A view that was unpopulated at dump time gets no `REFRESH`, and querying it after restore fails with "has not been populated".

`uta refresh-matviews` refreshes, in this order: `exon_set_exons_fp_mv`, `tx_exon_set_summary_mv`, `tx_def_summary_mv`, `tx_exon_aln_mv`.[^loading] [uta-load](/workflow/uta-load.md) doesn't run it, so the build database's views lag until restore. See [known issues](/operations/known-issues.md#matviews-and-grants).

[^initial]: Alembic initial state
[^mv]: Migration 19561fe444c8
[^loading]: uta.loading.refresh_matviews
