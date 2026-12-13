---
type: Workflow Step
title: ncbi-download
description: Rsyncs every path listed in etc/ncbi-files.txt from the NCBI FTP rsync server into UTA_ETL_NCBI_DIR.
resource: https://github.com/invitae/uta/blob/main/sbin/ncbi-download
tags: [workflow, ncbi, download]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: script
    resource: https://github.com/invitae/uta/blob/main/sbin/ncbi-download
    title: sbin/ncbi-download
  - id: files
    resource: https://github.com/invitae/uta/blob/main/etc/ncbi-files.txt
    title: etc/ncbi-files.txt
---

# What it does

Reads `etc/ncbi-files.txt`, skipping comments and blank lines. Each line is a path on `ftp.ncbi.nlm.nih.gov`. The first path segment is the rsync module (`gene`, `refseq`, `genomes`). Each file is pulled with `rsync -DHPRprtv` into `<download_dir>/<module>/...`, so the local layout mirrors NCBI's.[^script]

Glob lines such as `refseq/H_sapiens/mRNA_Prot/human.*.rna.gbff.gz` are expanded by rsync on the server.

# What it fetches

See [NCBI sources](/data/ncbi-sources.md).[^files]

# Notes

NCBI updates these files in place. A re-run picks up whatever is current, so record the download date with the release (see [releases](/operations/releases.md)).

[^script]: sbin/ncbi-download
[^files]: etc/ncbi-files.txt
