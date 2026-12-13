---
type: Concept
title: Exon set versioning across releases
description: Loading is incremental; a changed alignment for an existing (tx_ac, alt_ac, method) keeps the old exon set under method/<sha1-prefix>.
tags: [alignment, loading, history]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: loading
    resource: https://github.com/invitae/uta/blob/main/src/uta/loading.py
    title: uta.loading._upsert_exon_set_record
---

# Behaviour

A new release starts as a copy of the previous one (see [uta-load](/workflow/uta-load.md)), so rows are upserted rather than rebuilt. For each incoming exon set keyed by `(tx_ac, alt_ac, alt_aln_method)`:[^loading]

| Situation | Result |
|-----------|--------|
| No existing set | Insert it |
| Existing set has the same exons | No change, counted as "unchanged" |
| Existing set differs, and `method/<hash>` already exists | Warn and keep both as they are |
| Existing set differs | Rename the existing set's method to `<method>/<first 8 hex of sha1(existing exons)>` and insert the new one under `<method>` |

So an `alt_aln_method` containing `/` (for example `splign/1a2b3c4d`) marks an archived alignment. `tx_alt_exon_pairs_v` and `tx_exon_aln_v` only exclude `alt_aln_method = 'transcript'`, so archived sets still show up there and still get aligned. Consumers that want current data should filter on the plain method name. (`align-exons` filters on `tx_ac !~ '/'`, which is a different condition.)

# Consequences

* Transcripts are never deleted by a load. Ones NCBI dropped stay in the schema, which is why [uta-check-transcripts](/workflow/uta-check-transcripts.md) exists to report them.
* [uta-diff](/workflow/uta-load.md#diff) counts on `exon_set` include archived sets.

[^loading]: uta.loading._upsert_exon_set_record
