---
type: Workflow Step
title: mito-extract
description: Downloads the mitochondrial GenBank record NC_012920.1 and writes geneinfo, assocacs, txinfo, exonsets, seqinfo and FASTA files for its genes.
resource: https://github.com/invitae/uta/blob/main/sbin/ncbi_process_mito.py
tags: [workflow, mitochondria]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T00:30:00Z }
sources:
  - id: script
    resource: https://github.com/invitae/uta/blob/main/sbin/ncbi_process_mito.py
    title: sbin/ncbi_process_mito.py
  - id: compose
    resource: https://github.com/invitae/uta/blob/main/misc/mito-transcripts/docker-compose-mito-extract.yml
    title: docker-compose-mito-extract.yml
---

# What it does

`sbin/ncbi_process_mito.py NC_012920.1 --output-dir /mito-extract/work` downloads `NC_012920.1.gbff` and `NC_012920.1.fna` with NCBI E-utilities. It then walks the record's `CDS`, `rRNA` and `tRNA` features.[^script]

For each feature it creates a transcript with a synthetic accession `NC_012920.1_<start:05>_<end:05>` (0-based start). The alignment is a single exon against `NC_012920.1` with method `splign` and origin `NCBI`. For CDS features, `codon_table` comes from the record's `transl_table` qualifier (2, vertebrate mitochondrial), and `transl_except` and `protein_id` are kept. rRNA and tRNA features have no codon table.[^script]

# Output files

Written to `$UTA_ETL_WORK_DIR`: `geneinfo.gz`, `assocacs.gz`, `txinfo.gz`, `exonsets.gz`, `seqinfo.gz`, `NC_012920.1.rna.fna.gz`, `NC_012920.1.protein.faa.gz`.

**These are the same file names that [uta-extract](/workflow/uta-extract.md) writes.** Running mito-extract overwrites the nuclear intermediate files.

# Running it as a pass

Run it as its own pass, after the nuclear [uta-load](/workflow/uta-load.md) has finished, chained onto that pass's output:

```bash
export UTA_ETL_OLD_UTA_VERSION=$UTA_ETL_NEW_UTA_VERSION   # schema produced by 2A
export UTA_ETL_NEW_UTA_VERSION=uta_20240512b
docker compose -f docker-compose.yml -f misc/mito-transcripts/docker-compose-mito-extract.yml run mito-extract
docker compose run seqrepo-load
docker compose run uta-load
```

If you leave `UTA_ETL_OLD_UTA_VERSION` pointing at the original release, the mito pass clones that release again, and the result has mito transcripts but no new nuclear data. See [pass chaining](/workflow/update-procedure.md#passes-must-be-chained). The second `seqrepo-load` also reloads the nuclear FASTA files still in the work dir. That's harmless, because SeqRepo deduplicates, but it's slow. See [mitochondrial transcripts](/concepts/mitochondrial-transcripts.md) for the background.

[^script]: sbin/ncbi_process_mito.py
