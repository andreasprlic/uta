---
type: Plan
title: Follow-ups after the uta_20261214 update
description: Problems seen during the uta_20261214 build that are deliberately left for after the release, with evidence and a first idea for each fix.
tags: [follow-up, exonset, parser, qa]
status: draft
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T05:30:00Z }
sources:
  - id: load-exonsets-log
    resource: output/2026-12/logs/load-exonsets.log
    title: uta_20261214 load-exonset log
  - id: load-txinfo-log
    resource: output/2026-12/logs/load-txinfo.log
    title: uta_20261214 load-txinfo log
  - id: genomic-gff
    resource: sbin/ncbi_parse_genomic_gff.py
    title: sbin/ncbi_parse_genomic_gff.py
  - id: seqrecord
    resource: src/uta/parsers/seqrecord.py
    title: src/uta/parsers/seqrecord.py (exons_se_i)
---

# How to use this page

The user decided on 2026-12-14 to finish the update first and plan these fixes afterwards. Each item records what was seen, how many transcripts are affected, and a first idea. None of them blocks the release. The [build record](/operations/releases.md) has the context.

# 1. Exon structure mismatches in load-exonset

**Status 2026-12-14:** the doubling across GFFs is fixed in `ncbi_parse_genomic_gff.py` (648 pairs). Simulated on RefSeq 238 files, mismatches drop from 3,749 to 3,214 (`NW_` 1,761 → 1,221). The remaining ~3,200 still need classifying.

`load-exonset` compares the number of exons in each genome alignment with the transcript's own exon structure (`alt_aln_method = 'transcript'`) and skips the alignment if they differ. uta_20261214 logged **3,797 mismatches for 2,817 distinct transcripts**. Most are on GRCh37 patch and alternate-locus contigs (`NW_` 1,771, `NT_` 893), with 682 on T2T and 451 on primary chromosomes (375 GRCh37, 76 GRCh38). In 2,244 cases the transcript has more exons than the alignment; in 1,553 it has fewer.[^load-exonsets-log]

Known cause for part of it (about 600 cases, where the alignment has exactly twice the exons): GRCh37 patch contigs such as `NW_003871093.1` are annotated in both the GRCh37 and the GRCh38 GFF. `ncbi_parse_genomic_gff.py` reads all GFFs and joins exons for the same transcript and contig, so each exon appears twice (`NM_001257309.1` on `NW_003871093.1`: `4258,5284;4258,5284`). The same doubling caused the 3 `n_errors` (unique violation on `end_i_must_be_unique_in_exon_set`).[^genomic-gff]

To plan:

* Deduplicate exons per transcript and contig in `ncbi_parse_genomic_gff.py`, or key the alignments by assembly as well as contig.
* Classify the other ~3,200: fewer alignment exons than transcript exons (small introns or indels merged, partial alignments on patch contigs) versus more (split alignments). Decide which can be loaded, for example as a different `alt_aln_method`.
* Compare with uta_20241220 to see whether these transcripts had exon sets on those contigs before, so it's clear whether the release lost anything.
* Make `load-exonset` log one line per skipped alignment instead of a full traceback.
* Idea (user, 2026-12-14): load partial alignments instead of skipping them, as long as the missing exons can be identified afterwards. Conditions for doing it safely:
  1. Pair exons by coordinates, not by order. `tx_alt_exon_pairs_v` pairs transcript and genome exons by `ord`, and hgvs builds its coordinate mapper from those pairs, so loading 14 genome exons against a 17-exon transcript as-is would pair them wrongly and shift every mapped variant without any error. Use the transcript coordinates in the `cDNA_match` `Target` attribute to find which transcript exon each genome exon belongs to, and give it that exon's `ord`.
  2. Store them under a separate `alt_aln_method` (for example `splign-partial`), so clients that ask for `splign` never get an incomplete alignment.
  3. Missing exons are then gaps in `ord` (transcript exon count minus alignment exon count). A report query or view lists every partial alignment and the exons it covers.

  Classify the mismatches first: exons doubled by the parser (bug, about 600) and representation differences (an indel shown as a tiny intron, or an exon split at a gap) should load as complete alignments once fixed. Only genuinely partial alignments, such as a patch contig that ends partway through the gene, need the partial path. The 849 records without exon features (item 2) are not partial: their genome alignments are complete.

# 2. GenBank records without exon features

**Status 2026-12-14:** fixed by the new step `sbin/ncbi_fill_txinfo_exons.py` (see [uta-extract](/workflow/uta-extract.md)). 789 of 849 are filled; 60 remain (56 with no GRCh38 `NC_` placement). Simulated: exon sets skipped for missing transcript exons drop from 2,174 to 55. Deriving from `cDNA_match` alone was tried first and covers only 175 transcripts, because NCBI writes `cDNA_match` only for alignments with indels.

`load-txinfo` skipped **849 transcripts (61 NM, 788 NR)** with "no exons?!". 818 of them are new in this release. Their GenBank records have no `exon` features (for example `NR_199598.1`, GRIK1-AS3, dated 06-MAY-2025, has only `source`, `gene` and `ncRNA`). UTA takes a transcript's exon structure only from `exon` features, so these transcripts and their 2,174 genome alignments are missing.[^load-txinfo-log][^seqrecord]

To plan:

* Scan result (all 95,626 NM/NR records in the 15 `human.N.rna.gbff.gz` files): exactly the 849 skipped records have no `exon` feature; every other record has at least one. It doesn't depend on record date: by LOCUS year, 2020: 15, 2021: 6, 2022: 120, 2023: 411, 2024: 45, 2025: 179, 2026: 73. It isn't limited to single-exon transcripts either: of the 773 that have a GRCh38/GRCh37 primary alignment, 702 align as multi-exon and 71 as single-exon. So it's a property of certain records, not a new NCBI policy. Still to check: RefSeq status (VALIDATED, PROVISIONAL, ...) and the `COMMENT` / `PRIMARY` block of these records.
* Derive the transcript exon structure from NCBI's `cDNA_match` alignments (transcript coordinates in `Target`) when the record has no exon features, or treat a record without exon features but with a single-block alignment as single-exon.
* Load the 849 transcripts in a follow-up pass.

# 3. Smaller items found during this build

* `create-new-schema.sh` runs `psql` without `ON_ERROR_STOP`, so SQL errors while copying the source schema are ignored. See [known issues](/operations/known-issues.md).
* `uta-extract` step logs are empty because of the `2>&1` placement. See [known issues](/operations/known-issues.md).
* `ncbi-parse-gbff` doesn't use its fast filter, and computes the gene total with `^=` instead of `|=`. See [known issues](/operations/known-issues.md).
* `uta-diff` doesn't compare `translation_exception`.

[^load-exonsets-log]: uta_20261214 load-exonset log
[^genomic-gff]: sbin/ncbi_parse_genomic_gff.py
[^load-txinfo-log]: uta_20261214 load-txinfo log
[^seqrecord]: src/uta/parsers/seqrecord.py (exons_se_i)
