---
type: Playbook
title: check-transl-except
description: Translates each listed transcript's CDS and compares it to its associated protein to find transcripts likely missing a transl_except.
resource: https://github.com/invitae/uta/blob/main/misc/check-transl-except/docker-compose.yml
tags: [qa, transl_except, check]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: compose
    resource: https://github.com/invitae/uta/blob/main/misc/check-transl-except/docker-compose.yml
    title: misc/check-transl-except/docker-compose.yml
  - id: loading
    resource: https://github.com/invitae/uta/blob/main/src/uta/loading.py
    title: uta.loading.check_transl_except
  - id: pr48
    resource: https://github.com/invitae/uta/pull/48
    title: IPVC-3107 detect transcripts missing transl_except
---

# Run

```bash
export UTA_VERSION=uta_20240915        # schema to check
export SEQREPO_DIR=/path/to/seqrepo/master
export WORK_DIR=/path/with/transcripts.txt
docker compose -f misc/check-transl-except/docker-compose.yml run uta-check-transl-except
```

`$WORK_DIR/transcripts.txt` lists one transcript accession per line, for example the output of [uta-check-transcripts](/workflow/uta-check-transcripts.md). The result is written to `$WORK_DIR/check-transl-except.txt`.[^compose]

# Logic

For each transcript:[^loading]

1. Look up `cds_start_i` and `cds_end_i` in `transcript`, and `pro_ac` in `associated_accessions`.
2. Fetch the CDS and protein sequences from SeqRepo.
3. `translate_cds(..., full_codons=False, ter_symbol='X')`, then strip the trailing `*`.
4. If the translation does not equal the protein sequence, report the transcript.

Transcripts with no protein, no transcript sequence, or no protein sequence are logged as warnings and left out of the output. The check uses the standard code, so a mismatch may be a selenocysteine (`Sec`), a stop read-through, or a non-standard codon table. See [translation exceptions](/concepts/translation-exceptions.md).

[^compose]: misc/check-transl-except/docker-compose.yml
[^loading]: uta.loading.check_transl_except
