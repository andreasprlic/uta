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
| 3 | `sbin/ncbi-parse-gbff` | `human.*.rna.gbff.gz` | `txinfo.gbff.gz` |
| 3b | `sbin/ncbi_fill_txinfo_exons.py` | 3 + GRCh38 GFF + `human.*.rna.fna.gz` | `txinfo.gz` |
| 4 | `sbin/ncbi-parse-gff` | `GCF_*_genomic.gff.gz` (cDNA_match) | `cdna_match.exonsets.gz` |
| 5 | `sbin/ncbi_parse_genomic_gff.py` | `GCF_*_genomic.gff.gz` (exon) | `exon_block.exonsets.gz` |
| 6 | `sbin/coalesce_exonsets.py` | 4 + 5 | `unfiltered_exonsets.gz` |
| 7 | `sbin/filter_exonset_transcripts.py` | 6 + `txinfo.gz` | `exonsets.gz`, `filtered_tx_acs.txt` |
| 8 | `find ... -name '*.f[an]a.gz' \| cp` | all FASTA under the NCBI dir | copies into work dir |

File formats are described in [intermediate files](/data/intermediate-files.md).

# ncbi-parse-gbff

It writes only `NM_` and `NR_` records to `txinfo.gz`. Predicted `XM_` and `XR_` models are counted in the log (`Counter({...})`) but skipped, after being fully parsed by Biopython. A file holding only XM/XR records therefore logs "0 genes" (for example `human.10`, 8 minutes in 2026-12). In the 2026-12 run this step took about 4–8 minutes per file, about 1 hour for 15 files. The script also contains a fast line-level pre-filter, `gbff_filter`, that is never called; see [known issues](/operations/known-issues.md#ncbi-parse-gbff-speed-and-gene-total).

# ncbi_fill_txinfo_exons (added 2026-12-14)

Some GenBank records have no `exon` features (849 NM/NR in RefSeq 238). `ncbi-parse-gbff` writes them with an empty `exons_se_i`, and `load-txinfo` used to skip them. Step 3b derives their transcript exons from the GRCh38 GFF:

* If the transcript has `cDNA_match` lines (NCBI writes them only for alignments with indels), the `Target` transcript coordinates are used.
* Otherwise the alignment has no indels, so the genome lengths of the `exon` features are summed in exon order.

A structure is used only if it comes from an `NC_` sequence, the alignment has full coverage (`cDNA_match`), all placements agree (PAR copies), and the exons tile the transcript exactly to its length from the RNA FASTA. Otherwise the row is left empty, as before. In `--compare` mode on the 94,777 records that have exons, the derived structure matched GenBank for 89,725 and differed for 8 (genome annotation and GenBank disagree, for example TMEM247, where the genome merges two exons). For the 849 records without exon features: 789 filled, 60 left empty (56 with no GRCh38 `NC_` placement). Log: `ncbi-fill-txinfo-exons.log`.

# GFFs that share a sequence

GRCh37 patch scaffolds (for example `NW_003871093.1`) are annotated in both the GRCh37 and the GRCh38 GFF. `ncbi_parse_genomic_gff.py` used to merge exons per transcript and sequence across files, so 647 pairs had every exon twice and failed the exon count check in `load-exonset`; 3 caused unique-key errors. Since 2026-12-14 each transcript/sequence pair is taken from the first GFF that has it; the parser logs how many it ignored (648 in RefSeq 238) and warns if a later file's exons differ (1 case, `NR_027386.2` on `NW_003315917.2`).

# Why steps 4 to 6 exist

Exons in the genomic GFF can contain micro-introns where NCBI models frameshifting indels. cDNA_match records carry the indels without micro-introns. `coalesce_exonsets.py` keeps the first exon set seen for each `(tx_ac, alt_ac)` pair, and cDNA_match is listed first, so it wins.[^ipvc-2438] See [cDNA_match alignments](/concepts/cdna-match-alignments.md).

# Why step 7 exists

GFF files align transcripts that are not in the RefSeq GBFF (for example model XM/XR records, or transcripts outside the release). Exon sets for accessions missing from `txinfo.gz` are dropped, and their accessions are written to `filtered_tx_acs.txt`.[^ipvc-2276]

[^script]: sbin/uta-extract
[^ipvc-2438]: IPVC-2438 coalesce cDNA match alignments
[^ipvc-2276]: IPVC-2276 skip GFF accessions not in txinfo
