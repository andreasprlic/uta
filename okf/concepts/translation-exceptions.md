---
type: Concept
title: Translation exceptions
description: GenBank transl_except qualifiers mark codons that don't follow the codon table (selenocysteine, mito stop completion); UTA stores them in translation_exception.
tags: [transl_except, protein, selenocysteine]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: pr28
    resource: https://github.com/invitae/uta/pull/28
    title: IPVC-2390 translation exceptions
  - id: pr32
    resource: https://github.com/invitae/uta/pull/32
    title: IPVC-2386 Backfill transl_excepts
  - id: pr48
    resource: https://github.com/invitae/uta/pull/48
    title: IPVC-3107 detect transcripts missing transl_except
  - id: txinfo
    resource: https://github.com/invitae/uta/blob/main/src/uta/formats/txinfo.py
    title: src/uta/formats/txinfo.py
---

# What they are

A `/transl_except` qualifier on a GenBank CDS overrides the codon table at a position, for example `(pos:333..335,aa:Sec)` for selenocysteine or `(pos:1017,aa:TERM)` for a stop completed by polyadenylation. Without them, translating the CDS doesn't reproduce the RefSeq protein, and hgvs p. projections go wrong.[^pr28]

# Flow through the pipeline

1. `ncbi-parse-gbff` and `ncbi_process_mito.py` read the qualifiers into the [txinfo](/data/intermediate-files.md#txinfo) `transl_except` column, joined by `;`.[^txinfo]
2. `load-txinfo` parses each entry into a `translation_exception` row (`tx_ac`, `start_position`, `end_position`, `amino_acid`). See [tables](/schema/tables.md).
3. Transcripts loaded before IPVC-2390 had none. The [historical backfill](/one-time/refseq-historical-backfill.md) re-extracted them.[^pr32]
4. [check-transl-except](/one-time/check-transl-except.md) finds transcripts whose translation still doesn't match the protein.[^pr48]

[^pr28]: IPVC-2390 translation exceptions
[^pr32]: IPVC-2386 Backfill transl_excepts
[^pr48]: IPVC-3107 detect transcripts missing transl_except
[^txinfo]: src/uta/formats/txinfo.py
