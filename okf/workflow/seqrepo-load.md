---
type: Workflow Step
title: seqrepo-load
description: Loads every FASTA file in the work directory into the SeqRepo master instance under the NCBI namespace.
resource: https://github.com/invitae/uta/blob/main/sbin/seqrepo-load
tags: [workflow, seqrepo]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: script
    resource: https://github.com/invitae/uta/blob/main/sbin/seqrepo-load
    title: sbin/seqrepo-load
---

# What it does

Finds `*.f[an]a*` in `$UTA_ETL_WORK_DIR` (RNA `.fna`, protein `.faa`, genome `.fna`, and mito outputs) and runs:

```bash
seqrepo --root-directory /biocommons/dl.biocommons.org/seqrepo \
    load -n NCBI --instance-name master <files...>
```

SeqRepo deduplicates by sequence digest, so reloading sequences it already has only adds aliases.[^script]

# Ordering

It must run before [uta-load](/workflow/uta-load.md), because `exonset-to-seqinfo` and `align-exons` read sequences from SeqRepo. It is run again after [mito-extract](/workflow/mito-extract.md) to load the mito FASTA.

[^script]: sbin/seqrepo-load
