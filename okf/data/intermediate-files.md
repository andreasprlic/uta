---
type: File Format
title: UTA intermediate files
description: Gzipped tab-separated files with headers that sit between NCBI parsing and loading into UTA.
resource: https://github.com/invitae/uta/blob/main/src/uta/formats
tags: [data, formats, tsv]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: formats
    resource: https://github.com/invitae/uta/blob/main/src/uta/formats
    title: src/uta/formats
  - id: txinfo
    resource: https://github.com/invitae/uta/blob/main/src/uta/formats/txinfo.py
    title: src/uta/formats/txinfo.py
---

All are gzipped TSV with a header row. Readers reject a file whose header doesn't match the expected field set.[^formats] Interval columns use 0-based, half-open `start,end` pairs joined by `;`.

# geneinfo

`geneinfo.gz` → `gene`. Written by `ncbi-parse-geneinfo`.

| Column | Notes |
|--------|-------|
| `gene_id` | NCBI Gene ID; primary key of `gene` |
| `gene_symbol` | |
| `tax_id` | |
| `hgnc` | HGNC symbol |
| `maploc`, `aliases`, `type`, `summary`, `descr`, `xrefs` | list fields separated by `,` |

# assocacs

`assocacs.gz` (from `ncbi-parse-gene2refseq`) is reduced to `assoc-ac.gz` by `assoc-acs-merge`, then loaded into `associated_accessions`.

| File | Columns |
|------|---------|
| `assocacs.gz` | `gene_symbol`, `tx_ac`, `gene_id`, `pro_ac`, `origin` |
| `assoc-ac.gz` | `tx_ac`, `pro_ac`, `origin` (deduplicated) |

# txinfo

`txinfo.gz` → `transcript`, `exon_set` (transcript-coordinate exons), `translation_exception`. Written by `ncbi-parse-gbff` as `txinfo.gbff.gz`, then completed by `ncbi_fill_txinfo_exons.py`, which fills empty `exons_se_i` from the GRCh38 GFF (see [uta-extract](/workflow/uta-extract.md)).

| Column | Notes |
|--------|-------|
| `origin` | e.g. `NCBI` |
| `ac` | transcript accession with version |
| `gene_id`, `gene_symbol` | |
| `cds_se_i` | `start,end` of the CDS, empty for non-coding |
| `exons_se_i` | exons in transcript coordinates |
| `codon_table` | `1` standard, `2` vertebrate mitochondrial |
| `transl_except` | `;`-joined GenBank qualifiers, e.g. `(pos:333..335,aa:Sec);(pos:1017,aa:TERM)` |

The `codon_table` and `transl_except` columns were added in IPVC-2390 and IPVC-2471.[^txinfo]

# exonset

`exonsets.gz` → `exon_set`, `exon`.

| Column | Notes |
|--------|-------|
| `tx_ac` | transcript |
| `alt_ac` | reference sequence, e.g. `NC_000001.11` |
| `method` | alignment method, e.g. `splign` |
| `strand` | `1` or `-1` |
| `exons_se_i` | exons in `alt_ac` coordinates, in transcript order |

# seqinfo

`seqinfo.gz` → `seq`, `seq_anno`. Generated in [uta-load](/workflow/uta-load.md) from exonsets and SeqRepo.

| Column | Notes |
|--------|-------|
| `md5` | sequence digest; `seq.seq_id` |
| `origin`, `ac`, `descr`, `len`, `seq` | `seq` is usually empty, because sequences live in SeqRepo |

# Other work-dir files

* `cdna_match.exonsets.gz`, `exon_block.exonsets.gz`, `unfiltered_exonsets.gz`: exonset stages before coalescing and filtering. See [uta-extract](/workflow/uta-extract.md).
* `filtered_tx_acs.txt`: accessions dropped by the filter.
* `check-transcripts.txt`: output of [uta-check-transcripts](/workflow/uta-check-transcripts.md).

[^formats]: src/uta/formats
[^txinfo]: src/uta/formats/txinfo.py
