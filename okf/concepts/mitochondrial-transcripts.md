---
type: Concept
title: Mitochondrial transcripts
description: Mito genes are taken from the NC_012920.1 GenBank record as single-exon transcripts with synthetic accessions and codon table 2.
tags: [mitochondria, codon_table]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: pr20
    resource: https://github.com/invitae/uta/pull/20
    title: IPVC-2283 mitochondrial transcript workflow
  - id: pr14
    resource: https://github.com/invitae/uta/pull/14
    title: IPVC-2228 extract mito gene data from genbank file
  - id: script
    resource: https://github.com/invitae/uta/blob/main/sbin/ncbi_process_mito.py
    title: sbin/ncbi_process_mito.py
---

# Why a separate path

RefSeq has no NM_ or NR_ records for mitochondrial genes. The genes are annotated only as features on the mitochondrial genome record `NC_012920.1`, so they never show up in the `human.*.rna.gbff` files.[^pr14]

# How they are modelled

* One transcript per CDS, rRNA or tRNA feature, with accession `NC_012920.1_<start:05>_<end:05>`.
* A single exon aligned to `NC_012920.1`, method `splign`.
* `codon_table = 2` (vertebrate mitochondrial) for coding genes, from the record's `transl_table`. This is why `transcript.codon_table` exists (IPVC-2280).
* `transl_except` is kept for incomplete stop codons (`aa:TERM`).[^script]

See [mito-extract](/workflow/mito-extract.md) for how to run it.

[^pr14]: IPVC-2228 extract mito gene data from genbank file
[^script]: sbin/ncbi_process_mito.py
