---
type: Workflow Step
title: ncbi-download
description: Downloads every path listed in etc/ncbi-files.txt from ftp.ncbi.nlm.nih.gov over HTTPS into UTA_ETL_NCBI_DIR (rsync was retired by NCBI).
resource: https://github.com/invitae/uta/blob/main/sbin/ncbi-download
tags: [workflow, ncbi, download]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T03:00:00Z }
sources:
  - id: script
    resource: https://github.com/invitae/uta/blob/main/sbin/ncbi-download
    title: sbin/ncbi-download
  - id: files
    resource: https://github.com/invitae/uta/blob/main/etc/ncbi-files.txt
    title: etc/ncbi-files.txt
  - id: ncbi-rsync
    resource: https://ncbiinsights.ncbi.nlm.nih.gov/2026/03/25/retire-rsync-support-ftp-downloads/
    title: NCBI Will Retire rsync Support for FTP Downloads on June 1, 2026
    author: team:ncbi-insights
---

# What it does

Reads `etc/ncbi-files.txt`, skipping comments and blank lines. Each line is a path on `ftp.ncbi.nlm.nih.gov`. Since 2026-12-14 it downloads over **HTTPS** with the Python standard library:[^script]

* A glob in the last path component, such as `refseq/H_sapiens/mRNA_Prot/human.*.rna.gbff.gz`, is matched against the HTTPS directory listing.
* Each file goes to `<download_dir>/<path>`, the same layout the old rsync version produced, so [uta-extract](/workflow/uta-extract.md) is unchanged.
* Files already present with the size NCBI reports are skipped, so an interrupted run can be restarted.
* Files are checked against the directory's `md5checksums.txt` where there is one; genome assembly directories have one. Other `.gz` files (`mRNA_Prot`, `gene`) are decompressed once to check their gzip CRC-32. That catches truncated or corrupt downloads, but not a file NCBI replaced mid-release.
* `--dry-run` lists the expanded file set without downloading. For the 2026-12 config that was 56 files, including 15 `human.N` sets.

The script prints one line per file and nothing while a file transfers. `gene2refseq.gz` (about 2.4 GB) took about 2 minutes at the 18 MB/s seen in 2026-12. To watch progress, check the size of the `<file>.part` in the NCBI dir. `docker compose run` without `--rm` leaves `*-run-*` containers behind, which compose then reports as "orphan containers". They are harmless; remove them with `docker container prune` or use `run --rm`.

The compose service mounts the repo at `/opt/repos/uta`, so changes to this script take effect without rebuilding the image.

# Why not rsync

NCBI retired rsync for its FTP site on 2026-06-01. Connections to port 873 are refused, while FTP and HTTPS still work.[^ncbi-rsync] The original script (`rsync -DHPRprtv ftp.ncbi.nlm.nih.gov::<path>`) fails with "Connection refused". `dl.biocommons.org` still serves rsync, so [seqrepo-pull](/workflow/seqrepo-pull.md) is unaffected.

# Why not the NCBI Datasets CLI

NCBI recommends its Datasets CLI (`datasets`) to former rsync users. It covers genome assemblies (sequence, GFF3, reports) and gene data packages, but not the RefSeq release files in `refseq/H_sapiens/mRNA_Prot/` (the `human.N.rna.gbff.gz` that build `txinfo`). Its gene output is also not the `gene_info` / `gene2refseq` flat files the parsers read. It writes zipped data packages with its own file names (`ncbi_dataset/data/<accession>/genomic.gff`), so using it for assemblies would mean renaming files to match `uta-extract`'s `GCF_*_genomic.gff.gz` glob, for files that HTTPS already serves with md5 checksums. HTTPS is NCBI's supported path for these FTP-site files.

# What it fetches

See [NCBI sources](/data/ncbi-sources.md).[^files]

# Notes

NCBI updates these files in place. A fresh download directory gets whatever is current, so record the download date with the release (see [releases](/operations/releases.md)).

[^script]: sbin/ncbi-download
[^files]: etc/ncbi-files.txt
