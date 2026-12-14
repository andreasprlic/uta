---
type: Workflow Step
title: seqrepo-pull
description: Copies the latest biocommons SeqRepo snapshot into the seqrepo docker volume and builds a writable master instance.
resource: https://github.com/invitae/uta/blob/main/sbin/seqrepo-pull
tags: [workflow, seqrepo]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T02:30:00Z }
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

# Verifying the result

The output ends with the `cp -alv` lines for the newest `sequences/<year>/<mmdd>/` directory. To check the instance:

```bash
docker run --rm -v uta_seqrepo-volume:/biocommons/dl.biocommons.org/seqrepo uta-update \
  seqrepo --root-directory /biocommons/dl.biocommons.org/seqrepo show-status --instance-name master
```

For snapshot `2024-12-20` this showed 1,144,093 sequences, 5,865,328 aliases and 13.5 GB (2026-12-14). The year directories under `master/sequences` are read-only hard links into the snapshot. [seqrepo-load](/workflow/seqrepo-load.md) adds new files under a new year directory, so that is expected.

# Downstream

[seqrepo-load](/workflow/seqrepo-load.md) writes to `master`. [uta-load](/workflow/uta-load.md) reads from it through the `[sequences].seqrepo` setting in `etc/global.conf`.

[^script]: sbin/seqrepo-pull
