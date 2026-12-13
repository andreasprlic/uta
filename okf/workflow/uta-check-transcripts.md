---
type: Workflow Step
title: uta-check-transcripts
description: Optional QA step listing NM/NR transcripts in the previous UTA release that are missing from the new txinfo file.
resource: https://github.com/invitae/uta/blob/main/sbin/uta-check-transcripts
tags: [workflow, qa, check]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: script
    resource: https://github.com/invitae/uta/blob/main/sbin/uta-check-transcripts
    title: sbin/uta-check-transcripts
  - id: loading
    resource: https://github.com/invitae/uta/blob/main/src/uta/loading.py
    title: uta.loading.check_transcripts
  - id: pr47
    resource: https://github.com/invitae/uta/pull/47
    title: IPVC-3107 detect transcripts in UTA but not in txinfo
---

# What it does

Runs `uta check-transcripts --prefixes=NM,NR <txinfo.gz> <old schema> <out>` with `UTA_USE_SCHEMA=false`. It selects `transcript.ac` from the old schema where the accession starts with `NM` or `NR`, subtracts every `ac` in `txinfo.gz`, and writes the sorted remainder to `$UTA_ETL_WORK_DIR/check-transcripts.txt`.[^loading]

Needs `uta-extract` to have run, and waits for the `uta` service (the old release image) to be healthy.[^script]

# Interpreting the output

These are transcripts NCBI no longer ships in the current RefSeq release, usually because they were superseded or suppressed. The pipeline does not act on the list. What to do about them depends on the case.[^script] Options include the [RefSeq historical backfill](/one-time/refseq-historical-backfill.md), or feeding the list to [check-transl-except](/one-time/check-transl-except.md).[^pr47]

[^script]: sbin/uta-check-transcripts
[^loading]: uta.loading.check_transcripts
[^pr47]: IPVC-3107 detect transcripts in UTA but not in txinfo
