---
type: Workflow Step
title: uta-load
description: Clones the previous release into a working schema, migrates it, loads the intermediate files, aligns exons, diffs and dumps the new release.
resource: https://github.com/invitae/uta/blob/main/sbin/uta-load
tags: [workflow, load, postgres]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T02:00:00Z }
sources:
  - id: script
    resource: https://github.com/invitae/uta/blob/main/sbin/uta-load
    title: sbin/uta-load
  - id: diff
    resource: https://github.com/invitae/uta/blob/main/sbin/uta-diff
    title: sbin/uta-diff
  - id: loading
    resource: https://github.com/invitae/uta/blob/main/src/uta/loading.py
    title: src/uta/loading.py
---

# Arguments

`uta-load <source_uta_v> <dest_uta_v> <ncbi_dir> <working_dir> <log_dir>`. Compose passes `$UTA_ETL_OLD_UTA_VERSION` and `$UTA_ETL_NEW_UTA_VERSION`.[^script]

# Steps

1. **Working schema.** Drop schema `uta`, then `pg_dump` the source schema, rename it with `sbin/pg-dump-schema-rename`, and restore it as `uta` (`etc/scripts/create-new-schema.sh`). The new release starts as a copy of the old one, so loading is incremental.
2. **Migrate.** `alembic -c etc/alembic.ini upgrade head`, then `uta update-meta-data` sets `meta.schema_version` to the code's `schema_version` (`1.2`) and writes `updated on`. See [schema versioning](/concepts/schema-versioning.md).
3. **seqinfo.** `sbin/exonset-to-seqinfo -o NCBI exonsets.gz` → `seqinfo.gz` (reads SeqRepo).
4. **assoc-ac.** `sbin/assoc-acs-merge assocacs.gz` → `assoc-ac.gz`.
5. **Load**, in order: `load-geneinfo` → `load-assoc-ac` → `load-txinfo` → `load-exonset` → `load-seqinfo`.
6. **Align.** `uta align-exons` selects rows of `tx_alt_exon_pairs_v` with no `exon_aln_id`, aligns each transcript and genome exon pair with Needleman-Wunsch-Gotoh, and inserts the CIGAR into `exon_aln`.[^loading]
7. **Refresh matviews.** `uta refresh-matviews` rebuilds the four materialized views from the new data (added 2026-12-14).
8. **Grant.** `uta grant-permissions` gives `PUBLIC` SELECT on every table, view and materialized view (added 2026-12-14; see [known issues](/operations/known-issues.md#matviews-and-grants)).
9. **Diff.** `sbin/uta-diff <source> uta` (see below).
10. **Publish.** Drop `dest_uta_v` if present, `ALTER SCHEMA uta RENAME TO dest_uta_v`, and `pg_dump` it to `$UTA_ETL_WORK_DIR/<dest_uta_v>.pgd.gz`.[^script]

# Loader behaviour worth knowing

* `load-txinfo` reports `new / unchanged / cds changed / exons changed` per transcript. It also creates [translation exception](/concepts/translation-exceptions.md) rows from the `transl_except` column.
* `load-exonset` raises `ExonStructureMismatchError` if an alignment's exon count differs from the transcript's exon count. It skips exon sets whose transcript is not in the DB.[^loading]
* `align-exons` logs and skips any `alt_ac` that SeqRepo doesn't have (for example `NW_001839676.1` in a past run).

# Diff

`uta-diff s1 s2` prints, for `associated_accessions, exon, exon_aln, exon_set, gene, meta, origin, seq, seq_anno, transcript`: row counts n1 and n2, rows unique to each schema, and rows in common. Comparisons use key columns where they're defined (for example `transcript.ac`, `gene.gene_id`) and all columns otherwise.[^diff] Check that gains and losses are plausible before publishing.

[^script]: sbin/uta-load
[^diff]: sbin/uta-diff
[^loading]: src/uta/loading.py
