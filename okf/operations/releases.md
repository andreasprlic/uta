---
type: Reference
title: UTA releases
description: Release names referenced in the repo and dumps present in the local work directory.
tags: [releases, history]
status: draft
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T02:15:00Z }
stale_after: 2027-06-13T00:00:00Z
sources:
  - id: txinfo-te
    resource: output/2026-12/artifacts/txinfo.gz
    title: uta_20261214 txinfo.gz transl_except column
  - id: readme
    resource: https://github.com/invitae/uta/blob/main/README.md
    title: README
  - id: local-artifacts
    resource: output/artifacts in the local checkout (not version-controlled)
    title: Local work directory listing, 2026-12-13
---

# Referenced in the repo

* `uta_20210129b`: last public biocommons release before this project, schema `1.1`. It is the default source in the README and the hard-coded source of the [gene_id backfill](/one-time/gene-id-backfill.md).[^readme]
* `uta_20240512`: example destination name in the README.

# uta_20261214 (in progress)

| Field | Value |
|-------|-------|
| Base release | `uta_20241220` (`biocommons/uta:uta_20241220`, schema_version 1.2) |
| Passes | 2A only (mito and splign-manual carried over from the base) |
| SeqRepo snapshot | `2024-12-20`, the latest remote instance as of 2026-12-14. Pulled `master`: 1,144,093 sequences, 5,865,328 aliases, 35 namespaces, 13.5 GB |
| NCBI download date | 2026-12-14 (UTC), over HTTPS. RefSeq release 238; `mRNA_Prot` files dated 2026-12-08 |
| Repo commit | branch `okf-knowledge-base-and-pass-chaining` at 91905d3 or later |
| Work dirs | `ncbi-data/2026-12`, `output/2026-12/{artifacts,logs}` |
| uta-diff | see progress below (transcript +4,733) |

Progress:

* 2026-12-14: setup done. The first `docker build` failed on `pkg_resources` (fixed by pinning setuptools <82). `grant-permissions` added to `uta-load`. The image was rebuilt and smoke-tested.
* 2026-12-14: step 1 `seqrepo-pull` finished without errors. Verified `master` with `show-status`, opened it writable, and fetched `NM_000059.4` and `NC_000001.11`. The volume uses 15 GB including the hard-linked snapshot.
* 2026-12-14: `ncbi-download` could not run, because NCBI retired rsync on 2026-06-01. Rewrote it to use HTTPS. Tested with a dry run (56 files: 15 `human.N` RNA/protein sets plus 3 assemblies) and a real download of the assembly reports (md5 ok). GRCh38.p14 is still the newest GRCh38 patch.
* 2026-12-14: `ncbi-download` started over HTTPS: 56 files at about 18 MB/s. `gene2refseq.gz` alone is 2.45 GB, since it covers all species.
* 2026-12-14: `ncbi-download` complete: 56 files, 10 GB, every file passed its size check and its md5 or gzip check. `gene2refseq.gz` took 156 s.
* 2026-12-14: `uta-extract` started. `geneinfo.gz`: 194,230 human genes, none with an empty `hgnc`.
* 2026-12-14: `assocacs.gz`: 277,172 rows (NM 74,830 / XM 126,668 / NR 25,088 / XR 50,573), of which 197,697 link to a protein. Non-coding rows have `pro_ac` `-`. 13 mitochondrial proteins (YP_) have `tx_ac` `-`, because mito genes have no RNA accession; they are covered by the mito pass.
* 2026-12-14: `ncbi-parse-gbff` runs at about 1–8 minutes per file (`human.4`: 11,978 NM + 295 NR; `human.15`: 2,543 NM + 229 NR plus 63k XM/XR skipped; `human.10`: XM/XR only).
* 2026-12-14: `ncbi-parse-gbff` done after 15 files (02:08, about 1 h 50 min): NM 70,993 / NR 24,633 / XM 126,668 / XR 50,573. The XM and XR totals match `assocacs` exactly.
* 2026-12-14: `txinfo.gz` holds 70,993 NM + 24,633 NR, which is 3,837 NM and 455 NR fewer than `assocacs`. None of the 4,294 missing accessions appear in the release's `human.*.rna.fna.gz` (272,867 sequences), so they are listed in `gene2refseq` but not in this RefSeq mRNA release. They can't be loaded, because there is no record or sequence for them. Two accessions differ only by version (`NM_001004065.5` and `NM_001198656.2` in txinfo, the older version in `gene2refseq`).
* 2026-12-14: `codon_table` is 1 for all 70,993 NM and empty for NR. 91 transcripts have a `transl_except`.
* 2026-12-14: exonsets. Coalescing `cdna_match` and `exon_block` gave 300,809 exonsets and skipped 25,077 duplicates; the `cdna_match` copy wins. Each skipped duplicate logs a WARNING, many of them on the T2T-CHM13 chromosomes (`NC_0609xx`). This is expected. `filter_exonset_transcripts` dropped exonsets for 312 transcripts that have no txinfo (`filtered_tx_acs.txt` has 337 lines), which leaves 300,472 `splign` exonsets in `exonsets.gz`. FASTA files were copied into the work dir.
* 2026-12-14: `uta-extract` complete without errors.
* 2026-12-14: `seqrepo-load` finished in 3 min 6 s for 33 FASTA files. It saw 471,567 sequences and added 3,625 new sequences and 8,051 new aliases to `master`; the counters in `seqrepo-load.log` are cumulative across files. A read-only check against `master/aliases.sqlite3` found every `txinfo` transcript (95,626), every linked protein (70,991) and every exonset contig (665) under a current NCBI alias. `master` now has 893,164 current NCBI aliases.
* Observation: only 3,625 new sequences against the 2024-12-20 snapshot. Most of this release's sequences were already in SeqRepo, so the 8,051 new aliases are mostly new accession versions for sequences it already held.
* Observation: the step logs from `uta-extract` are all 0 bytes, which is the `2>&1` placement issue in [known issues](/operations/known-issues.md). The only record of the parse is the terminal output.
* 2026-12-14: the first `uta-load` failed after 820 s with "container uta is unhealthy". `dl.biocommons.org` now answers scripted downloads with a 302 to `human-verify.html`. The image's `load-uta.sh` saved that 138-byte HTML as the dump, `gzip` failed with "not in gzip format", the script still printed "installed", and the health check never found `uta_20241220.meta`. Fix: copied the already-restored `uta_20241220` data directory from the hgvs `uta_vol` volume into a new volume `uta_etl_db`, and started `uta` on it with the new overlay `misc/existing-db/docker-compose-existing-db.yml`. It was healthy within seconds, with no restore under emulation.
* 2026-12-14: base `uta_20241220` checks: 329,090 transcripts, 37 mito (`NC_012920.1_%`), `alembic_version` and `translation_exception` present, `schema_version` 1.2.
* 2026-12-14: `uta-load` with the overlay reached the `uta` server, but `create-new-schema.sh` failed: `pg_dump` 14.25 (the image's Ubuntu 22.04 client) refused to dump the PostgreSQL 17.4 server ("aborting because of server version mismatch"). Fix: the Dockerfile now installs `postgresql-client-17` from the PostgreSQL apt repository (PGDG). Rebuilt the image, and `pg_dump` 17.12 then dumped the `uta_20241220` schema (12 tables).
* 2026-12-14: the rerun failed with "pull access denied for uta-update": the image had been deleted. The Rancher Desktop VM disk was 94% full (87 of 98 GB), and Kubernetes' kubelet deletes images no container is using once disk use passes 85%, checking every 5 minutes (`image_gc_manager` in `~/Library/Logs/rancher-desktop/k3s.log`). With the user's approval, deleted three volumes no container used (an anonymous 33 GB `uta_20210129b` PostgreSQL 14 data directory from 2024-07-25, `misc_seqrepo_vol` with three interrupted SeqRepo pulls, and `misc_uta_vol` with a partial restore). Disk is now 49% (47 GB free). Rebuilt `uta-update`.
* 2026-12-14: `uta-load` rerun started. While the source schema was being copied, `REFRESH MATERIALIZED VIEW uta.tx_def_summary_mv` failed with "could not resize shared memory segment ... No space left on device": the parallel workers ran out of Docker's default 64 MB `/dev/shm`. `create-new-schema.sh` runs `psql` without `ON_ERROR_STOP`, so the load went on, leaving `tx_def_summary_mv` (and possibly `tx_exon_aln_mv`) unpopulated, and nothing later in `uta-load` refreshes matviews. Live mitigation: `ALTER SYSTEM SET max_parallel_workers_per_gather = 0` plus a config reload on the build database (`uta_etl_db` only). Repo fixes for next time: `shm_size: 1g` on the `uta` service, and a `refresh-matviews` step in `uta-load` before `grant-permissions`. This run uses the image built before that change, so the matviews must be refreshed by hand in `uta_20261214` and the dump redone after the run.
* 2026-12-14: schema copy done (04:30). `tx_exon_aln_mv` refreshed; only `tx_def_summary_mv` is unpopulated. The working schema `uta` has 329,090 transcripts (same as the source). `alembic upgrade head` had nothing to apply (head `77076df4224c`). `update-meta-data`: schema version 1.2 already current. `exonset-to-seqinfo` started.
* 2026-12-14: `load-txinfo` (389 s): 4,733 new, 90,030 unchanged, 0 cds changed, 14 exons changed. It skipped 849 transcripts (61 NM, 788 NR) whose GenBank records have no `exon` features.
* 2026-12-14: `load-exonset` (1,169 s): 10,461 new, 284,024 unchanged, 37 deprecated, 5,947 skipped, 3 errors. Skipped: 2,150 alignments of the 849 transcripts above, plus 3,797 exon structure mismatches. The 3 errors are unique violations caused by exons doubled across the GRCh37 and GRCh38 GFFs. Both problems are planned for after the release in [follow-ups](/operations/follow-ups.md).
* 2026-12-14: `load-seqinfo` (208 s): 96,265 sequences, about 4,860 annotations created. `align-exons` (748 s): 131,983 exon pairs aligned at about 200/s. The only warning was `NW_001839676.1: Not in sequence sources`, which comes from one legacy exon set (`NM_001187.1`, `splign`) carried over from uta_20241220 on a contig that isn't in SeqRepo. `grant-permissions` granted PUBLIC SELECT on every table, view and matview.
* Decision (user, 2026-12-14): let this run finish as a baseline candidate, then fix the [follow-ups](/operations/follow-ups.md) on the branch and rebuild (`uta-extract` + `uta-load`, about 3 hours) for comparison.
* 2026-12-14: `uta-diff` (`uta_20241220` → `uta`): transcript +4,733; exon_set +15,296 / −51; exon +192,598; exon_aln +131,981; gene +935; seq +4,821; seq_anno +4,855; associated_accessions +3,489; meta 1 changed (`updated on`). Nothing unique to the old schema except the 51 exon sets that changed: 37 deprecated alignments plus 14 transcripts with new exon structure. Their old versions are kept under `<method>/<sha1[:8]>`. The schema was renamed to `uta_20261214` and dumped.
* 2026-12-14: the dump written by `uta-load` had no `REFRESH` for `tx_def_summary_mv`, which was left unpopulated by the `/dev/shm` failure. Refreshed all four matviews in `uta_20261214` with parallel query off, and dumped again with `pg_dump` 17.12. `output/2026-12/artifacts/uta_20261214.pgd.gz` is 369,866,015 bytes, passes `gzip -t`, and contains all four `REFRESH MATERIALIZED VIEW` statements. The first dump is kept as `uta_20261214.pgd.gz.no-matview-refresh`. Checks: `tx_def_summary_mv` 333,823 rows; `tx_exon_aln_v` has PUBLIC SELECT; `meta` `updated on` 2026-12-14T04:30:15, `schema_version` 1.2. `uta version` still reads `0.2.0a2.dev11+n52ed6e969cfc`, because `update-meta-data` doesn't touch it.
* 2026-12-14: **baseline candidate `uta_20261214` complete.** Not published.

## Report notes for uta_20261214

* **Changed exon structures vs. MANE (MANE GRCh38 v1.5).** The 51 changed exon sets belong to 19 transcripts. One is MANE Select: `NM_001415000.1` (LOC128125817, an 81 nt transcript whose CDS covers its whole length). NCBI fixed its exon structure from one exon `0,68`, which ended before the CDS end at 81, to `0,68;68,81` without changing the version. Five are non-MANE MSH2 transcripts (`NM_001406635.1`, `NM_001406636.1`, `NM_001406640.1`, `NM_001406642.1`, `NR_176242.1`); MSH2's MANE Select `NM_000251.3` is unchanged. The rest: `NM_000913.6` (OPRL1, alt-locus alignment only), 10 LOC105376944 and 2 LOC105372669 non-coding transcripts. To repeat the check, look for exon sets whose method contains `/` and that are new since the previous release.
* **translation_exception:** 299 → 302 rows. New: `NM_001436107.1` 166–169 Met (FNDC5, non-AUG start), `NM_001441699.1` 115–118 Met (RESP18, non-AUG start), `NM_001446757.1` 649–651 TERM (TMEM247, stop completed by poly(A)). The other 88 transcripts with `transl_except` in txinfo were already loaded with the same exceptions.

* 2026-12-14: parser fixes on the branch. (1) `ncbi_parse_genomic_gff.py` takes each transcript/sequence pair from the first GFF only (648 doubled pairs). (2) New step `ncbi_fill_txinfo_exons.py` fills 789 of the 849 empty exon structures from the GRCh38 GFF. Offline simulation of load-exonset's exon count check on RefSeq 238 files: loadable exon sets 294,549 → 297,203, skipped for missing transcript exons 2,174 → 55, mismatches 3,749 → 3,214.
* 2026-12-14: before the rerun, the first build was kept as schema `uta_20261214_baseline` and folders `output/2026-12/artifacts.baseline` and `logs.baseline` (`uta-load` drops an existing schema of the target name).
* 2026-12-14: rerun with both fixes. `uta-extract` output matched the offline simulation exactly. Results against the baseline:

| | Baseline | Rerun |
|---|---|---|
| `load-txinfo` skipped for no exons | 849 | 60 |
| `load-txinfo` new transcripts | 4,733 | 5,518 (10 NM, 775 NR more) |
| `load-exonset` new / unchanged / skipped / errors | 10,461 / 284,024 / 5,947 / 3 | 12,542 / 284,584 / 3,307 / 0 |
| Exon structure mismatches | 3,797 | 3,264 |
| `align-exons` pairs | 131,983 | 139,317 |
| `transcript` rows | 333,823 | 334,608 |
| `splign` exon sets | 506,864 | 508,945 |
| `exon_aln` rows | 7,076,524 | 7,083,858 |
| `tx_def_summary_mv` rows | 333,823 | 334,608 |

  * No transcript of the baseline is missing. Of the 785 new transcripts, 73 are single-exon. Their GRCh38 and T2T alignments: 13 have one, 274 two, 477 three, 21 four or five. None is MANE.
  * Of the 789 filled records, 4 already existed in uta_20241220. 3 got the same exons as before. The fourth, `NR_135638.1` (LOC101928475), had the stored exon `54,976`, which doesn't start at 0. The derived structure `0,54;54,976` covers the full 976 nt. Its `NC_000017.11` and `NC_060941.1` alignments gain the matching 54 nt first exon, and the old versions are kept as `splign/<sha>` and `transcript/<sha>`.
  * `uta-diff` against uta_20241220: transcript +5,518, exon_set +18,168 / −54, exon +202,756, exon_aln +139,315, gene +935, seq +4,821, seq_anno +4,855, associated_accessions +3,489.
  * Dump `uta_20261214.pgd.gz`: 370,092,631 bytes. `gzip -t` passes, and the dump has the four REFRESH statements and the PUBLIC grants. `meta.updated on` is 2026-12-14T12:35:44. The baseline dump is in `artifacts.baseline`.
  * Found: `transcript.hgnc` is empty for all transcripts added since uta_20241220 (5,769). hgvs `get_tx_for_gene` misses them. See [follow-ups](/operations/follow-ups.md).
* 2026-12-14: `transcript.hgnc` fixed (user: must have). `load-txinfo` sets it again. In uta_20261214, 5,769 rows were backfilled from `gene.symbol`, and `meta.updated on` was set. hgvs's `tx_for_gene` query now finds the new transcripts (for example `EFNA4-EFNA3` → `NM_001407761.1` on GRCh37, GRCh38 and T2T). New dump: 370,038,739 bytes, `gzip -t` passes, with the REFRESH statements and grants. The previous dump is kept as `.before-hgnc-fix`.
* 2026-12-14: `gene.hgnc_id` added (user decision). Migration `3b7d2c9e1f40` was applied to uta_20261214 by renaming it to `uta`, running `alembic upgrade head` and `update-meta-data` from the `uta-update` image, and renaming it back. 45,701 of 230,103 genes have an HGNC ID, and none was missed by the backfill. Schema version is now 1.3. Looking up transcripts by HGNC ID uses the new index; `HGNC:1100` returns the same 376 BRCA1 transcripts as `gene_id = '672'`. Symbols drift and IDs don't: `HGNC:7422` is now `COX3` (formerly MT-CO3), and `HGNC:58086` finds a transcript whose `transcript.hgnc` is still `LOC283194`. New dump: 370,129,510 bytes, verified. Earlier dumps are kept as `.before-hgnc-id`, `.before-hgnc-fix` and `.no-matview-refresh`.
* Next: publish uta_20261214, then the hgvs PR for HGNC ID lookup.

## Translation exceptions in uta_20261214

91 nuclear NM transcripts carry `transl_except` (101 positions: 86 transcripts have one, 2 have two, and 3 have ten). Counted from `txinfo.gz`. Mito transcripts are not included, because they come from the earlier mito pass.[^txinfo-te]

| `aa:` | Positions | Meaning | Genes |
|-------|-----------|---------|-------|
| `Sec` | 82 | UGA recoded as selenocysteine | the 25 human selenoprotein genes: DIO1–3, GPX1–4/6, MSRB1, SELENOF/H/I/K/M/N/O/P/S/T/V/W, SEPHS2, TXNRD1–3. SELENOP has 10 Sec codons per transcript. |
| `Met` | 20 | non-AUG start codon translated as Met | CEBPA, EIF4G2 (×3), FNDC5 (×2), KCTD11, MDFIC (×2), MRTFA (×3), PRPS1L1, RESP18, SP3, TEAD1, TEAD3 (×2), TRPV6, WDR26 |
| `OTHER` | 14 | programmed stop-codon readthrough; the inserted residue is not specified | ACP2, AGO1, AQP4 (×3), LDHB, MAPK10, MDH1, MPZ, MTCH2, OPRK1, OPRL1, SACM1L, VDR |
| `TERM` | 2 | stop codon completed by the poly(A) tail | TMEM247 (×2) |
| `Leu` | 1 | CUG start translated as Leu (PTEN-L isoform) | PTEN `NM_001304717.5` |
| `Ser` | 1 | readthrough with Ser inserted (VEGF-Ax) | VEGFA `NM_001317010.2` |

These are stored in the `translation_exception` table (see [translation exceptions](/concepts/translation-exceptions.md)). `uta-diff` doesn't compare that table, so a release-to-release check has to query it directly (see [known issues](/operations/known-issues.md)).

[^txinfo-te]: output/2026-12/artifacts/txinfo.gz, column transl_except

# Dumps seen locally

Found in `output/artifacts/` in the author's checkout. The timestamps are file modification times.[^local-artifacts]

| Dump | Written | Size (bytes) | Change vs. previous |
|------|---------|--------------|---------------------|
| `uta_20210129c` | 2024-09-12 16:46 | 296,292,416 | |
| `uta_20240817` | 2024-09-12 19:30 | 324,072,198 | +27.8 MB |
| `uta_20240912` | 2024-09-12 22:12 | 324,070,268 | ≈ 0 |
| `uta_20240913` | 2024-09-13 08:31 | 324,071,267 | ≈ 0 |
| `uta_20240914` | 2024-09-14 13:29 | 359,750,519 | +35.7 MB |
| `uta_20240915` | 2024-09-14 22:23 | 359,769,016 | +18 KB |

All six were written within three days, which fits a series of [chained passes](/workflow/update-procedure.md#passes-must-be-chained). The last local `load-txinfo.log` shows a 37-transcript load (37 new), which would be consistent with the tiny `uta_20240915` step being the mito pass. **This is unconfirmed.** Whoever ran these builds should record what each one contains, which source it was cloned from, the NCBI download date, and the SeqRepo snapshot.

# What to record per release

| Field | Why |
|-------|-----|
| Name and source release | Lineage, since every release is incremental |
| NCBI download date | NCBI files change in place |
| SeqRepo snapshot name | From `seqrepo list-remote-instances` |
| Passes run (2A/2B/2C, backfills) | Determines contents |
| `uta-diff` output | Sanity check against the previous release |
| Git commit of this repo | Reproducibility |

[^readme]: README
[^local-artifacts]: Local work directory listing, 2026-12-13
