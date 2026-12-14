---
type: Workflow Step
title: uta-extract
description: Parses NCBI gene, GBFF and GFF files into the geneinfo, assocacs, txinfo and exonsets intermediate files.
resource: https://github.com/invitae/uta/blob/main/sbin/uta-extract
tags: [workflow, extract, gff, gbff]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: script
    resource: https://github.com/invitae/uta/blob/main/sbin/uta-extract
    title: sbin/uta-extract
  - id: ipvc-2438
    resource: https://github.com/invitae/uta/pull/37
    title: IPVC-2438 coalesce cDNA match alignments
  - id: ipvc-2276
    resource: https://github.com/invitae/uta/pull/18
    title: IPVC-2276 skip GFF accessions not in txinfo
---

# Steps

All output goes to `$UTA_ETL_WORK_DIR` (mounted as `/uta-extract/work`).[^script]

| # | Script | Input | Output |
|---|--------|-------|--------|
| 1 | `sbin/ncbi-parse-geneinfo` | `Homo_sapiens.gene_info.gz` | `geneinfo.gz` |
| 2 | `sbin/ncbi-parse-gene2refseq` | `gene2refseq.gz` | `assocacs.gz` |
| 3 | `sbin/ncbi-parse-gbff` | `human.*.rna.gbff.gz` | `txinfo.gz` |
| 4 | `sbin/ncbi-parse-gff` | `GCF_*_genomic.gff.gz` (cDNA_match) | `cdna_match.exonsets.gz` |
| 5 | `sbin/ncbi_parse_genomic_gff.py` | `GCF_*_genomic.gff.gz` (exon) | `exon_block.exonsets.gz` |
| 6 | `sbin/coalesce_exonsets.py` | 4 + 5 | `unfiltered_exonsets.gz` |
| 7 | `sbin/filter_exonset_transcripts.py` | 6 + `txinfo.gz` | `exonsets.gz`, `filtered_tx_acs.txt` |
| 8 | `find ... -name '*.f[an]a.gz' \| cp` | all FASTA under the NCBI dir | copies into work dir |

File formats are described in [intermediate files](/data/intermediate-files.md).

# ncbi-parse-gbff

It writes only `NM_` and `NR_` records to `txinfo.gz`. Predicted `XM_` and `XR_` models are counted in the log (`Counter({...})`) but skipped, after being fully parsed by Biopython. A file holding only XM/XR records therefore logs "0 genes" (for example `human.10`, 8 minutes in 2026-12). In the 2026-12 run this step took about 4–8 minutes per file, about 1 hour for 15 files. The script also contains a fast line-level pre-filter, `gbff_filter`, that is never called; see [known issues](/operations/known-issues.md#ncbi-parse-gbff-speed-and-gene-total).

# Why steps 4 to 6 exist

Exons in the genomic GFF can contain micro-introns where NCBI models frameshifting indels. cDNA_match records carry the indels without micro-introns. `coalesce_exonsets.py` keeps the first exon set seen for each `(tx_ac, alt_ac)` pair, and cDNA_match is listed first, so it wins.[^ipvc-2438] See [cDNA_match alignments](/concepts/cdna-match-alignments.md).

# Why step 7 exists

GFF files align transcripts that are not in the RefSeq GBFF (for example model XM/XR records, or transcripts outside the release). Exon sets for accessions missing from `txinfo.gz` are dropped, and their accessions are written to `filtered_tx_acs.txt`.[^ipvc-2276]

[^script]: sbin/uta-extract
[^ipvc-2438]: IPVC-2438 coalesce cDNA match alignments
[^ipvc-2276]: IPVC-2276 skip GFF accessions not in txinfo
