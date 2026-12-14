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

**Status 2026-12-14:** the doubling across GFFs is fixed in `ncbi_parse_genomic_gff.py` (648 pairs). In the rerun, `load-exonset` mismatches dropped from 3,797 to 3,264 and the 3 `UniqueViolation` errors are gone. The remaining ~3,260 still need classifying.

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

**Status 2026-12-14:** fixed by the new step `sbin/ncbi_fill_txinfo_exons.py` (see [uta-extract](/workflow/uta-extract.md)). 789 of 849 are filled; 60 remain (56 with no GRCh38 `NC_` placement). In the rerun, `load-txinfo` skipped 60 instead of 849 and loaded 785 more transcripts (10 NM, 775 NR). Deriving from `cDNA_match` alone was tried first and covers only 175 transcripts, because NCBI writes `cDNA_match` only for alignments with indels.

`load-txinfo` skipped **849 transcripts (61 NM, 788 NR)** with "no exons?!". 818 of them are new in this release. Their GenBank records have no `exon` features (for example `NR_199598.1`, GRIK1-AS3, dated 06-MAY-2025, has only `source`, `gene` and `ncRNA`). UTA takes a transcript's exon structure only from `exon` features, so these transcripts and their 2,174 genome alignments are missing.[^load-txinfo-log][^seqrecord]

To plan:

* Scan result (all 95,626 NM/NR records in the 15 `human.N.rna.gbff.gz` files): exactly the 849 skipped records have no `exon` feature; every other record has at least one. It doesn't depend on record date: by LOCUS year, 2020: 15, 2021: 6, 2022: 120, 2023: 411, 2024: 45, 2025: 179, 2026: 73. It isn't limited to single-exon transcripts either: of the 773 that have a GRCh38/GRCh37 primary alignment, 702 align as multi-exon and 71 as single-exon. So it's a property of certain records, not a new NCBI policy. Still to check: RefSeq status (VALIDATED, PROVISIONAL, ...) and the `COMMENT` / `PRIMARY` block of these records.
* Derive the transcript exon structure from NCBI's `cDNA_match` alignments (transcript coordinates in `Target`) when the record has no exon features, or treat a record without exon features but with a single-block alignment as single-exon.
* Load the 849 transcripts in a follow-up pass.

# 3. transcript.hgnc is empty for transcripts added since uta_20241220

**Status 2026-12-14: fixed.** `load-txinfo` sets `hgnc` from `gene_symbol` again, for new transcripts and for existing ones whose `hgnc` is empty. In uta_20261214 all 5,769 were filled from `gene.symbol` (identical to txinfo `gene_symbol` for the 5,767 still in RefSeq; `NR_197358.1` and `NR_004430.3` are no longer in RefSeq), and the dump was redone. No matview reads `transcript.hgnc`, so no refresh was needed.

**Found 2026-12-14.** IPVC-2264 (gene_id, PR #24) removed `hgnc=ti.gene_symbol` from `load-txinfo`, so new transcripts get `gene_id` but no `transcript.hgnc`. uta_20241220 was the first release built that way: its 251 transcripts added on 2024-12-20 have no `hgnc`. In uta_20261214 the number is 5,769 (251 + 5,518 new).

* Views built on `gene` are fine: `tx_exon_aln_v`, `tx_exon_set_summary_dv` and `tx_def_summary_v` read `gene.symbol AS hgnc` (for example `NM_001407761.1` → `EFNA4-EFNA3`).
* hgvs reads `transcript.hgnc` directly in two queries (`hgvs/dataproviders/uta.py`). `tx_for_gene` (`get_tx_for_gene`) never returns these transcripts, and `tx_info` (`get_tx_info`) returns `hgnc` as null for them.
* All 5,769 have a `gene` row with a symbol. Before the change, `transcript.hgnc` matched `gene.symbol` for 328,648 of 328,839 transcripts and `gene.hgnc` for 325,591, so `gene.symbol` is the value to use.

Idea: set `hgnc=ti.gene_symbol` again in `load-txinfo`, and backfill in the release (`update transcript t set hgnc = g.symbol from gene g where t.gene_id = g.gene_id and coalesce(t.hgnc, '') = ''`). This is a candidate to fix before publishing uta_20261214, not after.

# 4. Stable gene identifiers: HGNC ID

**Status 2026-12-14: UTA part done** (user decision: in this release). Migration `3b7d2c9e1f40` adds `gene.hgnc_id`, and `load-geneinfo` sets it. Schema version is now 1.3. Still to do: the hgvs side (`get_tx_for_hgnc_id`, and possibly `get_tx_for_gene_id`), as a PR to biocommons/hgvs.

Gene symbols change over time; HGNC IDs and NCBI Gene IDs don't. UTA stores the NCBI Gene ID as `gene.gene_id` (primary key) and `transcript.gene_id`. The HGNC ID is only inside the free-text `gene.xrefs` (`HGNC:HGNC:1100` for BRCA1). hgvs uses neither; it looks transcripts up by `transcript.hgnc` symbol.

Measured on uta_20261214: 45,701 genes have exactly one HGNC ID. 158,380 of 161,604 NM/NR transcripts (98%) reach one through `gene_id`; the rest belong to genes without an HGNC name (mostly `LOC…`). Six HGNC IDs sit on two Gene IDs each, where NCBI replaced a Gene ID and UTA kept the old row (for example `GLYATL1-AS1`: 283194 and 137805481).

Proposal: a `gene.hgnc_id` column (Alembic migration with index and backfill from `xrefs`, set in `load-geneinfo`), and a new hgvs method `get_tx_for_hgnc_id("HGNC:1100")` that joins `transcript` to `gene`.

# 5. Smaller items found during this build

* `create-new-schema.sh` runs `psql` without `ON_ERROR_STOP`, so SQL errors while copying the source schema are ignored. See [known issues](/operations/known-issues.md).
* `uta-extract` step logs are empty because of the `2>&1` placement. See [known issues](/operations/known-issues.md).
* `ncbi-parse-gbff` doesn't use its fast filter, and computes the gene total with `^=` instead of `|=`. See [known issues](/operations/known-issues.md).
* `uta-diff` doesn't compare `translation_exception`.
* `uta-load` runs `DROP SCHEMA IF EXISTS <new> CASCADE` before renaming `uta`. A second run with the same release name silently deletes the first; rename it beforehand (done here as `uta_20261214_baseline`).

[^load-exonsets-log]: uta_20261214 load-exonset log
[^genomic-gff]: sbin/ncbi_parse_genomic_gff.py
[^load-txinfo-log]: uta_20261214 load-txinfo log
[^seqrecord]: src/uta/parsers/seqrecord.py (exons_se_i)
