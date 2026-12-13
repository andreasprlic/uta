---
type: Project
title: UTA update project
description: Building new UTA database releases from current NCBI RefSeq data, and loading the matching sequences into SeqRepo.
resource: https://github.com/invitae/uta
tags: [uta, overview, etl, refseq]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: readme
    resource: https://github.com/invitae/uta/blob/main/README.md
    title: UTA README
  - id: git-history
    resource: https://github.com/invitae/uta/commits/main
    title: Git history (IPVC-2228 through IPVC-3107)
---

# What UTA is

The Universal Transcript Archive stores transcripts aligned to reference sequences (usually genome assemblies). It can hold the same transcript aligned to several references with several alignment methods. The [hgvs](https://github.com/biocommons/hgvs) package uses it to map variants between genomic, transcript and protein coordinates.[^readme]

Each release is a PostgreSQL schema named after its data date, for example `uta_20210129b` or `uta_20240512`. The same dump backs the public instance (`uta.biocommons.org`), the `biocommons/uta` Docker images, and the downloadable `.pgd.gz` files.[^readme]

# What the update project does

This fork (`invitae/uta`) rebuilt the loading pipeline so a new release can be produced from current NCBI data in Docker. Work was tracked as IPVC Jira tickets.[^git-history] The main pieces:

* A Docker-based ETL: [the update procedure](/workflow/update-procedure.md).
* New data in the schema: `gene_id` as the gene key, `codon_table`, [translation exceptions](/concepts/translation-exceptions.md), and [associated accessions](/schema/tables.md).
* [Mitochondrial transcripts](/concepts/mitochondrial-transcripts.md), which NCBI does not ship in the normal RefSeq files.
* [cDNA_match alignments](/concepts/cdna-match-alignments.md) preferred over exon features, to handle NCBI's micro-introns.
* Alembic [migrations](/schema/migrations.md) so older schemas can be upgraded.
* QA checks: [transcripts dropped since the last release](/workflow/uta-check-transcripts.md) and [missing transl_except](/one-time/check-transl-except.md).

# Inputs and outputs

| | |
|---|---|
| Inputs | Previous UTA release (Docker image), latest SeqRepo snapshot, [NCBI files](/data/ncbi-sources.md) |
| Intermediate | [TSV files](/data/intermediate-files.md) in `$UTA_ETL_WORK_DIR` |
| Outputs | `<new_version>.pgd.gz` dump in `$UTA_ETL_WORK_DIR`; SeqRepo `master` instance updated in place |
