---
type: PostgreSQL Schema
title: UTA tables
description: Tables of a UTA release schema (schema_version 1.3), with keys and the loader that fills each one.
resource: https://github.com/invitae/uta/blob/main/src/uta/models.py
tags: [schema, postgres, tables]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: models
    resource: https://github.com/invitae/uta/blob/main/src/uta/models.py
    title: src/uta/models.py
---

Each release is its own PostgreSQL schema (for example `uta_20240915`) inside database `uta`. Loading happens in a working schema named `uta`.[^models]

# Schema

| Table | Key | Main columns | Filled by |
|-------|-----|--------------|-----------|
| `meta` | `key` | `value`. Keys include `schema_version`, `created on`, `updated on`, `license` | `create-schema`, `update-meta-data` |
| `origin` | `origin_id` | `name` (unique, e.g. `NCBI`), `descr`, `url`, `url_ac_fmt` | loaders, via get-or-insert |
| `gene` | `gene_id` (NCBI Gene ID) | `hgnc_id` (for example `HGNC:1100`, indexed, since 1.3), `hgnc`, `symbol`, `maploc`, `descr`, `summary`, `aliases`, `type`, `xrefs` | `load-geneinfo` |
| `transcript` | `ac` | `origin_id`, `gene_id` → gene, `hgnc` (indexed, kept since IPVC-2695), `cds_start_i`, `cds_end_i`, `cds_md5`, `codon_table` (default `1`) | `load-txinfo` |
| `translation_exception` | `translation_exception_id` | `tx_ac` → transcript, `start_position`, `end_position`, `amino_acid` | `load-txinfo` |
| `exon_set` | `exon_set_id` | `tx_ac` → transcript, `alt_ac`, `alt_strand`, `alt_aln_method` | `load-txinfo` (method `transcript`), `load-exonset` |
| `exon` | `exon_id` | `exon_set_id`, `start_i`, `end_i`, `ord`, `name` | same as exon_set |
| `exon_aln` | `exon_aln_id` | `tx_exon_id`, `alt_exon_id` → exon, `cigar`, `tx_aseq`, `alt_aseq` | `align-exons` |
| `seq` | `seq_id` (md5) | `len`, `seq` (usually null) | `load-seqinfo` |
| `seq_anno` | `seq_anno_id` | `seq_id` → seq, `origin_id`, `ac`, `descr` | `load-seqinfo` |
| `associated_accessions` | `associated_accession_id` | `tx_ac`, `pro_ac`, `origin` (not a foreign key) | `load-assoc-ac` |

# Conventions

* Coordinates are 0-based, half-open (`_i` suffix = interbase).
* Every transcript has one `exon_set` with `alt_aln_method='transcript'` and `alt_ac = tx_ac`. It holds the exons in the transcript's own coordinates. Genome alignments are additional exon sets (method `splign`, etc.) on `NC_`/`NT_`/`NW_` accessions.
* `exon_aln` pairs a transcript-coordinate exon with a genome exon. See [views](/schema/views.md).
* When a re-load brings different exons for an existing `(tx_ac, alt_ac, method)`, the old set is kept and renamed. See [exon set versioning](/concepts/exon-set-versioning.md).
* `codon_table`: `1` standard, `2` vertebrate mitochondrial. See [mitochondrial transcripts](/concepts/mitochondrial-transcripts.md).

[^models]: src/uta/models.py
