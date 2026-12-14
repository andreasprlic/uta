---
type: Reference
title: Known issues and open questions
description: Pitfalls found while reading the pipeline code, with suggested handling; none confirmed by a maintainer yet.
tags: [issues, troubleshooting, qa]
status: draft
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T03:00:00Z }
sources:
  - id: uta-load-refresh
    resource: sbin/uta-load
    title: sbin/uta-load (refresh-matviews step)
  - id: dockerfile-pg
    resource: Dockerfile
    title: Dockerfile (PostgreSQL client install)
  - id: bc-302
    resource: https://dl.biocommons.org/uta/uta_20241220.pgd.gz
    title: dl.biocommons.org human-verify redirect (observed 2026-12-14)
  - id: existing-db
    resource: misc/existing-db/docker-compose-existing-db.yml
    title: compose overlay for an existing database volume
  - id: readme
    resource: https://github.com/invitae/uta/blob/main/README.md
    title: README
  - id: load
    resource: https://github.com/invitae/uta/blob/main/sbin/uta-load
    title: sbin/uta-load
  - id: mito
    resource: https://github.com/invitae/uta/blob/main/sbin/ncbi_process_mito.py
    title: sbin/ncbi_process_mito.py
  - id: create
    resource: https://github.com/invitae/uta/blob/main/etc/scripts/create-new-schema.sh
    title: etc/scripts/create-new-schema.sh
  - id: makefile
    resource: https://github.com/invitae/uta/blob/main/loading/Makefile
    title: loading/Makefile (legacy)
  - id: diff
    resource: https://github.com/invitae/uta/blob/main/sbin/uta-diff
    title: sbin/uta-diff
---

These come from reading the code on 2026-12-13 and 2026-12-14. Each one needs confirming by someone who has run the pipeline.

# Pass chaining

*Documented in the README on 2026-12-14. The code is unchanged.*

Two things in the code force 2A, 2B and 2C to be separate, chained passes:

* `ncbi_process_mito.py` writes `txinfo.gz`, `exonsets.gz`, `geneinfo.gz`, `assocacs.gz` and `seqinfo.gz` into the same `$UTA_ETL_WORK_DIR` as [uta-extract](/workflow/uta-extract.md), overwriting it.[^mito] The [historical backfill](/one-time/refseq-historical-backfill.md) does the same.
* [uta-load](/workflow/uta-load.md) always drops `uta` and re-clones it from `$UTA_ETL_OLD_UTA_VERSION`.[^load]

The workaround is to set `UTA_ETL_OLD_UTA_VERSION` to the previous pass's output before each pass (see the [update procedure](/workflow/update-procedure.md#passes-must-be-chained)). The six local dumps from 2024-09-12 to 2024-09-14 fit this pattern. The 2024 work dir's `geneinfo.gz` has only 37 genes, the mito set, which confirms that the mito pass overwrote the nuclear intermediates there (checked 2026-12-14). See [releases](/operations/releases.md).

Step 2C has its own gap. `uta-splign-manual` loads into a `uta` schema it never creates, and it never renames or dumps. After any `uta-load`, that schema no longer exists. It needs manual wrapping: see [splign-manual](/workflow/splign-manual.md#running-it-as-a-pass). The README's original `docker compose run splign-manual` also fails, because that service is only defined in `misc/splign-manual/docker-compose-splign-manual.yml`.[^readme]

The 2C compose file (`misc/splign-manual/docker-compose-splign-manual.yml`) also didn't mount `seqrepo-volume`. Yet `uta-splign-manual` runs `seqrepo export`, and `load-seqinfo` and `align-exons` read SeqRepo from `/biocommons/dl.biocommons.org/seqrepo/master`. *Fixed on 2026-12-14*: the service now mounts `seqrepo-volume:/biocommons/dl.biocommons.org/seqrepo`, the same named volume that `seqrepo-pull` and `seqrepo-load` use.

**Suggested code fixes:**


* Have each extract write to its own work subdirectory (`work/nuclear`, `work/mito`), the way splign-manual already uses `work/splign-manual`.
* Have `uta-splign-manual` clone from `source_uta_v` and rename and dump at the end, matching `uta-load`.

# NCBI retired rsync (fixed 2026-12-14)

From 2026-06-01, `ftp.ncbi.nlm.nih.gov` refuses rsync. `sbin/ncbi-download` and the historical backfill's downloader both used it. `ncbi-download` now uses HTTPS: see [ncbi-download](/workflow/ncbi-download.md#why-not-rsync). Port 873 to `dl.biocommons.org` still works, so `seqrepo-pull` is unaffected.

# ncbi-parse-gbff speed and gene total

* `sbin/ncbi-parse-gbff` parses every GenBank record with Biopython, then discards XM/XR. Most of the 15 files' records are XM/XR. The unused `gbff_filter()` in the same script skips non-`LOCUS N[MR]` records before parsing. Wiring it in (`Bio.SeqIO.parse(gbff_filter(flo), "gb")`) should cut the step substantially. Not yet tested.
* The final log line's gene total uses `total_genes ^= genes` (symmetric difference), so genes seen in an even number of files cancel out. Use `|=`. Only the log is affected.

# Matviews and grants

**Grants (fixed 2026-12-14).** `sbin/uta-load` didn't run `uta grant-permissions`, although the legacy `loading/Makefile` did.[^makefile] Migrations drop and recreate views and add tables, which loses their grants. The 2024 build dump `uta_20240915` had no SELECT for `PUBLIC` on `tx_exon_aln_v`, `tx_def_summary_v`, `tx_alt_exon_pairs_v`, `translation_exception`, `tx_exon_aln_mv` or `tx_def_summary_mv`. hgvs reads the first two as `anonymous`. `uta-load` now runs `grant-permissions` after `align-exons`, before the rename and dump, and grants survive the rename. The `tx_exon_aln_mv` migration also grants on the wrong object (`tx_exon_set_summary_mv`); `grant-permissions` covers that too.

**Matviews (no fix needed).** `uta-load` doesn't run `refresh-matviews`, so in the build database the materialized views still show the source release's data. The dump isn't affected: `pg_dump` writes no matview rows, only a `REFRESH MATERIALIZED VIEW` for each populated view, and that rebuilds the view from the new tables on restore. The `tx_exon_aln_mv` migration refreshes the view as it creates it, so the view is always populated. Run `uta ... refresh-matviews` only if you want to query the build database directly. See [views](/schema/views.md).

# Step logs miss stderr

The pattern `cmd ... | gzip -c > out.gz 2>&1 | tee log` applies `2>&1` to `gzip`, not `cmd`. The data goes to the file, so `tee` receives nothing. The parser's stderr (logging, tracebacks) goes to the container console, and the `.log` file stays empty. `uta` CLI steps that use `cmd 2>&1 | tee log` are not affected.[^load] To capture it, use `cmd 2> >(tee log >&2) | gzip -c > out.gz`, or `cmd 2>log | gzip ...`.

# README variable typo (fixed)

The README used to set `export UTA_ETL_OLD_UTA_VERSION=UTA_ETL_OLD_UTA_IMAGE_TAG`, which is the literal string. It now has the `$`, as of 2026-12-14.[^readme]

# Dump path in create-new-schema.sh

`etc/scripts/create-new-schema.sh` writes to `/temp/dumps`, not `/tmp/dumps`. It works because the script runs `mkdir -p`, but the full source dump lands on the container's root filesystem.[^create]

# uta-diff table list

`sbin/uta-diff` doesn't compare `translation_exception`, so transl_except changes are invisible in the diff.[^diff] Query that table directly, or add it to the list.

# Sequences missing from SeqRepo

`align-exons` skips any `alt_ac` that isn't in SeqRepo. One run logged `NW_001839676.1`. Check the end of `align-exons.log` for "distinct sequence accessions not found". A non-zero count usually means a genome FASTA wasn't loaded by [seqrepo-load](/workflow/seqrepo-load.md).

[^readme]: README
[^load]: sbin/uta-load
[^mito]: sbin/ncbi_process_mito.py
[^create]: etc/scripts/create-new-schema.sh
[^makefile]: loading/Makefile (legacy)
[^diff]: sbin/uta-diff

# dl.biocommons.org blocks scripted downloads

Since at least 2026-12-14, `https://dl.biocommons.org/uta/<release>.pgd.gz` redirects non-browser clients (302) to `human-verify.html`.[^bc-302] The `biocommons/uta` image's init script runs `curl` without checking the result, so it stores the HTML, the restore fails, and the script still reports success. The `uta` service then never becomes healthy, and `uta-load` and `uta-check-transcripts` fail with "dependency failed to start".

Workaround: run `uta` on a volume that already holds the restored data directory (`<volume>/<release>/`), using `misc/existing-db/docker-compose-existing-db.yml` and `UTA_ETL_DB_VOLUME`.[^existing-db] Use a copy, because `uta-load` writes to it. Alternatively, download the dump in a browser and mount it at `/tmp/<release>.pgd.gz` in the container; the init script skips `curl` when that file exists. `rsync` from `dl.biocommons.org` (the SeqRepo pull) still works.

[^bc-302]: curl -D - https://dl.biocommons.org/uta/uta_20241220.pgd.gz, 2026-12-14
[^existing-db]: misc/existing-db/docker-compose-existing-db.yml

# PostgreSQL client older than the server (fixed 2026-12-14)

The `uta-update` image installed Ubuntu 22.04's `postgresql-client-14`, while `biocommons/uta:uta_20241220` runs PostgreSQL 17. `pg_dump` refuses to dump a newer server, so `create-new-schema.sh` aborted at the start of `uta-load`. The Dockerfile now installs the client from the PostgreSQL apt repository (PGDG) with build arg `postgres_client_version` (default 17), which must be at least the server version of the base image.[^dockerfile-pg]

[^dockerfile-pg]: Dockerfile, postgres_client_version

# Matview refresh fails on a small /dev/shm (fixed 2026-12-14)

Docker gives containers a 64 MB `/dev/shm`. PostgreSQL's parallel workers allocate dynamic shared memory there, and refreshing `tx_def_summary_mv` while the source schema was copied failed with "could not resize shared memory segment ... No space left on device". `create-new-schema.sh` doesn't stop on SQL errors, so the build went on with the matview unpopulated. `pg_dump` writes `REFRESH` only for populated matviews, so the release would ship it empty. Fixed with `shm_size: 1g` on the `uta` service, and a `refresh-matviews` step in `uta-load` that rebuilds all four matviews from the new data before `grant-permissions`.[^uta-load-refresh] Before that step existed, matviews were never refreshed after loading. A dump made while they still held the source release's contents was correct only because the restore replays `REFRESH`.

[^uta-load-refresh]: sbin/uta-load, refresh-matviews step

