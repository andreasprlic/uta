---
type: Playbook
title: Run checklist for a regular update from the latest release
description: Tested sequence for a nuclear-only (2A) update on top of the newest UTA release, with pre-flight checks and macOS/Rancher Desktop notes.
tags: [workflow, playbook, checklist, macos]
status: draft
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T03:00:00Z }
sources:
  - id: readme
    resource: https://github.com/invitae/uta/blob/main/README.md#uta-update-procedure
    title: README, UTA update procedure
  - id: run-2026-12
    resource: /operations/releases.md
    title: uta_20261214 build record
---

This is the practical version of the [update procedure](/workflow/update-procedure.md), written while building [uta_20261214](/operations/releases.md#uta_20261214-in-progress). It stays `draft` until a build has gone all the way through it.

# Decide first

* **Base release:** the newest one you can run as a `biocommons/uta:<tag>` image (for example `uta_20241220`). Every release is cloned from its predecessor, so mito and splign-manual transcripts carry forward. A regular update is **pass 2A only**. Run [2B](/workflow/mito-extract.md) or [2C](/workflow/splign-manual.md) only if their inputs changed, and then [chain the passes](/workflow/update-procedure.md#passes-must-be-chained).
* **New name:** `uta_<YYYYMMDD of the NCBI download>`.

# Pre-flight

* Stop any other UTA or Postgres container on port 5432. The pipeline's `uta` service uses host networking.
* Use **fresh** NCBI and work directories per run. `ncbi-download` uses rsync without `--delete`, and `uta-extract` picks up every `human.*.rna.gbff.gz` it finds, so stale files from an old download would be loaded.
* Run every step from **one shell** that has the exports. Otherwise compose silently uses empty paths.
* The image bakes in `sbin/` and `src/`. **Rebuild it after any code change** (about 1 minute with the layer cache).

# Steps

```bash
export RUN=2026-12
mkdir -p ncbi-data/$RUN output/$RUN/artifacts output/$RUN/logs
export UTA_ETL_OLD_UTA_IMAGE_TAG=uta_20241220
export UTA_ETL_OLD_UTA_VERSION=$UTA_ETL_OLD_UTA_IMAGE_TAG
export UTA_ETL_NEW_UTA_VERSION=uta_20261214
export UTA_ETL_NCBI_DIR=./ncbi-data/$RUN
export UTA_ETL_WORK_DIR=./output/$RUN/artifacts
export UTA_ETL_LOG_DIR=./output/$RUN/logs
docker build --target uta -t uta-update .

# 1. SeqRepo: fresh master in the docker volume
docker volume rm uta_seqrepo-volume     # if a stale container blocks it: docker ps -a --filter volume=uta_seqrepo-volume
docker compose run seqrepo-pull         # note the snapshot it picks

# 2A
docker compose run ncbi-download          # HTTPS; restartable; preview with: docker compose run ncbi-download sbin/ncbi-download --dry-run etc/ncbi-files.txt /ncbi-dir
docker compose run uta-extract
docker compose run uta-check-transcripts   # optional QA
docker compose run seqrepo-load
# uta-load needs the old release in the `uta` service. dl.biocommons.org blocks the
# image's scripted download, so start it on a copy of an already-restored volume:
docker volume create uta_etl_db
docker run --rm -v <restored-volume>:/src:ro -v uta_etl_db:/dst alpine cp -a /src/$UTA_ETL_OLD_UTA_IMAGE_TAG /dst/
export UTA_ETL_DB_VOLUME=uta_etl_db
docker compose -f docker-compose.yml -f misc/existing-db/docker-compose-existing-db.yml run --rm uta-load
```

# After the load

* Read `uta-diff` in the `uta-load` output. Gains and losses should be plausible against the previous release.
* Check the end of `align-exons.log` for "distinct sequence accessions not found".
* Confirm grants: `\dp <new>.tx_exon_aln_v` should show `=r/uta_admin` (PUBLIC read).
* Fill in the [release record](/operations/releases.md), including the RefSeq release number from `https://ftp.ncbi.nlm.nih.gov/refseq/release/RELEASE_NUMBER`.

# Known build problems (fixed on branch okf-knowledge-base-and-pass-chaining)

| Symptom | Cause | Fix |
|---------|-------|-----|
| `docker build` fails in `pip install -e .` with `No module named 'pkg_resources'` | setuptools 82 removed `pkg_resources`; `setuptools_scm==1.11.1`, `uta` and `yoyo` import it | pin `setuptools<82` (commit 02f519c) |
| Published schema not readable by `anonymous` | `uta-load` never re-granted after migrations | `grant-permissions` step (commit 91905d3) |
| `ncbi-download` fails: `failed to connect to ftp.ncbi.nlm.nih.gov ... Connection refused` | NCBI retired rsync on 2026-06-01 | HTTPS downloader (commit c6be60b) |
| `pg_dump: error: aborting because of server version mismatch` (14 vs 17) in `create-new-schema.sh` | Dockerfile installed `postgresql-client-14`; `biocommons/uta` is PostgreSQL 17 since uta_20241220 | client 17 from PGDG, `postgres_client_version` build arg |
| `ERROR: could not resize shared memory segment ... No space left on device` during a matview refresh | 64 MB default `/dev/shm` in the `uta` container | `shm_size: 1g`, plus a `refresh-matviews` step in `uta-load` |
| `uta` never healthy; `uta-load` fails with `dependency failed to start: container uta is unhealthy` | `dl.biocommons.org` redirects scripted downloads to `human-verify.html`, so the image restores nothing | existing-volume overlay (see [known issues](/operations/known-issues.md#dlbiocommonsorg-blocks-scripted-downloads)) |
| 2C can't reach SeqRepo | splign-manual service lacked `seqrepo-volume` | mount added (commit 3312e99) |

# macOS / Rancher Desktop

* "Host" networking means the Linux VM. Containers on host networking can't reach a UTA container that publishes its port to the Mac, so the pipeline needs its own `uta` service.
* `biocommons/uta` is linux/amd64 and runs emulated on Apple Silicon, so loading and `align-exons` are slow. `uta-update` builds natively on arm64.
* Bind mounts from `/usr/local/share/seqrepo` work, but keep the pipeline's writable SeqRepo in the docker volume. SQLite writes across the VM file share are slow and risky.
* If Kubernetes is enabled, the kubelet deletes images no container is using once the VM disk passes 85% (rechecked every 5 minutes). `uta-update` then vanishes between steps and `docker compose run` fails with "pull access denied for uta-update". Keep the VM disk below 85% (`docker system df`; the build needs about 10 GB free for `uta-load`), or disable Kubernetes. Rebuild the image right before a step if it is gone.
* The `uta --version` inside the image is `0.0.0` (`.git` is not copied in), so the release's `meta` says `uta version 0.0.0`.

[^readme]: README, UTA update procedure
[^run-2026-12]: uta_20261214 build record
