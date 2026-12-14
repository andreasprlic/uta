# Bundle Update Log

## 2026-12-14
* **Update**: Added `gene.hgnc_id` (migration `3b7d2c9e1f40`, schema 1.3) to the code and to uta_20261214. Updated [migrations](/schema/migrations.md), [tables](/schema/tables.md), [schema versioning](/concepts/schema-versioning.md), [follow-ups](/operations/follow-ups.md) and the [build record](/operations/releases.md).
* **Update**: Fixed empty `transcript.hgnc` in the loader and in uta_20261214, and re-dumped. Added the HGNC ID column proposal to [follow-ups](/operations/follow-ups.md).
* **Update**: Rerun of uta_20261214 with both parser fixes, compared with the baseline, in the [build record](/operations/releases.md). Added the empty `transcript.hgnc` regression to [follow-ups](/operations/follow-ups.md).
* **Update**: The bundle can now be browsed as a web site: `sbin/okf-site.py serve` locally, and GitHub Pages through `.github/workflows/okf-pages.yml`. See the [index](/index.md).
* **Update**: Two parser fixes. Documented them in [uta-extract](/workflow/uta-extract.md), [intermediate files](/data/intermediate-files.md), [follow-ups](/operations/follow-ups.md) and the [build record](/operations/releases.md).
* **Update**: Baseline candidate uta_20261214 complete. The [build record](/operations/releases.md) has the `uta-diff` results, the matview refresh and second dump, the MANE cross-check of changed exon structures, and the new translation exceptions.
* **Creation**: Added [follow-ups](/operations/follow-ups.md) for problems left until after the release: exon structure mismatches (including exons doubled across GFFs) and GenBank records without exon features.
* **Update**: A matview refresh failed on the 64 MB `/dev/shm`. Added `shm_size` and a `refresh-matviews` step, and recorded both in [known issues](/operations/known-issues.md), the [run checklist](/workflow/run-checklist.md) and the [build record](/operations/releases.md).
* **Update**: Kubernetes image garbage collection in Rancher Desktop deleted `uta-update` because the disk was over 85%. Documented it in the [run checklist](/workflow/run-checklist.md#macos--rancher-desktop) and the [build record](/operations/releases.md).
* **Update**: The Dockerfile now installs PostgreSQL client 17, after `pg_dump` 14 refused to dump the 17 server. Updated [known issues](/operations/known-issues.md), the [run checklist](/workflow/run-checklist.md) and the [build record](/operations/releases.md).
* **Update**: `dl.biocommons.org` now blocks scripted dump downloads, so the `uta` service starts empty and never becomes healthy. Added the existing-volume overlay, a [known issues](/operations/known-issues.md#dlbiocommonsorg-blocks-scripted-downloads) entry and the [build record](/operations/releases.md) entry.
* **Update**: uta_20261214 `seqrepo-load` done. The [build record](/operations/releases.md) has the load counts and a completeness check against SeqRepo.
* **Update**: The [build record](/operations/releases.md#translation-exceptions-in-uta_20261214) now breaks down the 91 transcripts with `transl_except` by type.
* **Update**: uta_20261214 `uta-extract` finished. The [build record](/operations/releases.md) now has the txinfo, exonset and filter counts, and explains the 4,294 NM/NR accessions in `gene2refseq` that are missing from the RefSeq mRNA release.
* **Update**: [NCBI sources](/data/ncbi-sources.md) now explains that `human.N` is a size-based split number, not a chromosome.
* **Update**: `ncbi-download` now checks gzip integrity for files without md5 checksums. [ncbi-download](/workflow/ncbi-download.md) explains why HTTPS was chosen over the NCBI Datasets CLI.
* **Update**: NCBI retired rsync. Rewrote `ncbi-download` to use HTTPS, and updated [ncbi-download](/workflow/ncbi-download.md), [known issues](/operations/known-issues.md), the [run checklist](/workflow/run-checklist.md), the [build record](/operations/releases.md), [NCBI sources](/data/ncbi-sources.md) and the [historical backfill](/one-time/refseq-historical-backfill.md).
* **Update**: uta_20261214 step 1 (`seqrepo-pull`) done. Recorded the snapshot stats in the [build record](/operations/releases.md), and added verification steps to [seqrepo-pull](/workflow/seqrepo-pull.md).
* **Creation**: Added the [run checklist](/workflow/run-checklist.md) and started the uta_20261214 [build record](/operations/releases.md).
* **Update**: `uta-load` now runs `grant-permissions`. Updated [uta-load](/workflow/uta-load.md) and [known issues](/operations/known-issues.md#matviews-and-grants).
* **Correction**: [Views](/schema/views.md) and known issues wrongly said `tx_exon_aln_mv` stays empty and can ship empty. The migration refreshes it, and dumps rebuild it with `REFRESH` on restore. Added notes on its size and that hgvs doesn't use it.
* **Update**: The splign-manual compose service now mounts `seqrepo-volume`. Updated [splign-manual](/workflow/splign-manual.md) and [known issues](/operations/known-issues.md).
* **Update**: Moved the bundle from `knowledge/` to `okf/`, because a global gitignore pattern ignores any directory named `knowledge`.
* **Update**: Documented pass chaining for 2A, 2B and 2C in the [update procedure](/workflow/update-procedure.md), [mito-extract](/workflow/mito-extract.md) and [splign-manual](/workflow/splign-manual.md), matching the README change.
* **Update**: In [known issues](/operations/known-issues.md), "Mito run ordering" became "Pass chaining" and now covers the 2C schema gap and the wrong compose file in the README. The README variable typo is marked fixed.
* **Update**: [Releases](/operations/releases.md) now lists all six local dumps with dates and sizes. The first version missed `uta_20240817` and `uta_20240913`.

## 2026-12-13
* **Initialization**: Created the bundle from the repository at commit 2d0eaf8 (README, `sbin/`, `misc/`, `src/uta/`, Alembic migrations, and git history through IPVC-3107).
