---
type: Workflow Step
title: seqrepo-pull
description: Copies the latest biocommons SeqRepo snapshot into the seqrepo docker volume and builds a writable master instance.
resource: https://github.com/invitae/uta/blob/main/sbin/seqrepo-pull
tags: [workflow, seqrepo]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: script
    resource: https://github.com/invitae/uta/blob/main/sbin/seqrepo-pull
    title: sbin/seqrepo-pull
---

# What it does

1. Finds the newest remote instance with `seqrepo list-remote-instances`.
2. rsyncs it from `dl.biocommons.org::seqrepo/<version>` into `/biocommons/dl.biocommons.org/seqrepo` (the `seqrepo-volume` volume).
3. Builds `master/`: copies `aliases.sqlite3` and `sequences/db.sqlite3` (made writable) and hard-links the `sequences/2???` FASTA directories (`cp -al`), so `master` shares unchanged data with the snapshot.[^script]

Runs as `root`. Takes about 30 minutes and about 13 GB. Leaves a container named `seqrepo` behind.

# Downstream

[seqrepo-load](/workflow/seqrepo-load.md) writes to `master`. [uta-load](/workflow/uta-load.md) reads from it through the `[sequences].seqrepo` setting in `etc/global.conf`.

[^script]: sbin/seqrepo-pull
