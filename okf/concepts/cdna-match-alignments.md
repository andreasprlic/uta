---
type: Concept
title: cDNA_match alignments over exon features
description: NCBI genomic GFF exons can contain micro-introns for frameshifting indels; cDNA_match records model them as gaps instead and are preferred.
tags: [alignment, gff, ncbi]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: extract
    resource: https://github.com/invitae/uta/blob/main/sbin/uta-extract
    title: sbin/uta-extract
  - id: pr37
    resource: https://github.com/invitae/uta/pull/37
    title: IPVC-2438 coalesce cdna match alignments
  - id: pr36
    resource: https://github.com/invitae/uta/pull/36
    title: IPVC-2435 add chromosome reference accession to unique alignment
---

# The problem

When a RefSeq transcript differs from the genome by a frameshifting insertion or deletion, NCBI's genomic GFF represents it with tiny "micro-introns" in the exon features. Taken at face value, these create exons that don't exist biologically and shift exon numbering.[^extract]

# The fix

The same GFF has `cDNA_match` records with a `Gap` attribute that encodes the indels directly, with no micro-introns. `uta-extract` builds both:

* `sbin/ncbi-parse-gff` → `cdna_match.exonsets.gz`
* `sbin/ncbi_parse_genomic_gff.py` → `exon_block.exonsets.gz`

`sbin/coalesce_exonsets.py` keeps the first exon set for each `(tx_ac, alt_ac)` pair, so cDNA_match wins wherever it exists. The exon blocks cover transcripts that have no cDNA_match.[^pr37] Alignment keys include the chromosome accession, so a transcript aligned to several references keeps each alignment.[^pr36]

Downstream, `load-exonset` checks that the alignment's exon count equals the transcript's exon count, which catches any micro-intron artifacts that slip through. See [uta-load](/workflow/uta-load.md).

[^extract]: sbin/uta-extract
[^pr37]: IPVC-2438 coalesce cdna match alignments
[^pr36]: IPVC-2435 add chromosome reference accession to unique alignment
