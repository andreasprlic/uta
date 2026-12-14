---
type: Playbook
title: RefSeq historical backfill
description: Downloads NCBI's GRCh38 RS_2023_03 historical known-RefSeq GBFF and alignments and extracts txinfo and exonsets for older transcript versions.
resource: https://github.com/invitae/uta/blob/main/misc/refseq-historical-backfill/uta-extract-historical
tags: [one-time, backfill, refseq, transl_except]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T03:00:00Z }
sources:
  - id: script
    resource: https://github.com/invitae/uta/blob/main/misc/refseq-historical-backfill/uta-extract-historical
    title: uta-extract-historical
  - id: pr32
    resource: https://github.com/invitae/uta/pull/32
    title: IPVC-2386 Backfill transl_excepts
---

# Why

The current RefSeq release only has current transcript versions. NCBI's historical release has records for older versions that UTA already holds or that users still cite. It was used to backfill `transl_except` data, among other things.[^pr32]

# Run

```bash
docker compose -f docker-compose.yml -f misc/refseq-historical-backfill/docker-compose-backfill.yml run uta-extract-historical
```

# Steps

Under `refseq/H_sapiens/historical/GRCh38/GCF_000001405.40-RS_2023_03_historical/`:[^script]

1. Download `GCF_000001405.40-RS_2023_03_knownrefseq_rna.gbff.gz` and `..._knownrefseq_alns.gff.gz` with `sbin/ncbi-download` (over HTTPS, since NCBI retired rsync; rebuild the image first, because this service doesn't mount the repo).
2. `misc/refseq-historical-backfill/ncbi_extract_gbff.py` → `txinfo.gz` and related intermediate files.
3. `sbin/ncbi_parse_genomic_gff.py` on the alignments GFF → `unfiltered_exonsets.gz`.
4. `sbin/filter_exonset_transcripts.py` → `exonsets.gz`.

The outputs go into `$UTA_ETL_WORK_DIR` under the standard [intermediate file](/data/intermediate-files.md) names, and are then loaded with [uta-load](/workflow/uta-load.md). Like [mito-extract](/workflow/mito-extract.md), this overwrites any nuclear intermediates already in the work dir.

[^script]: uta-extract-historical
[^pr32]: IPVC-2386 Backfill transl_excepts
