---
type: Concept
title: Release names and schema_version
description: A UTA release is named for its data date (uta_YYYYMMDD); the schema contract is versioned separately in meta.schema_version.
tags: [versioning, meta]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: models
    resource: https://github.com/invitae/uta/blob/main/src/uta/models.py
    title: src/uta/models.py
  - id: loading
    resource: https://github.com/invitae/uta/blob/main/src/uta/loading.py
    title: uta.loading.update_meta_data
  - id: pr41
    resource: https://github.com/invitae/uta/pull/41
    title: IPVC-2445 update schema version
---

# Two different versions

| | Example | Where | Meaning |
|---|---|---|---|
| Release / data version | `uta_20240915` | PostgreSQL schema name, Docker tag, dump filename | When the data was loaded. An optional letter suffix (`b`, `c`) marks a re-cut. |
| Schema version | `1.3` | `meta.schema_version`; `schema_version` in `src/uta/models.py` | Shape of the tables and views. Clients check it for compatibility. |

`uta_20210129b` is schema `1.1`. The gene_id changes moved the code to `1.2`, and `gene.hgnc_id` moved it to `1.3` (uta_20261214).[^models] `uta update-meta-data` (run by [uta-load](/workflow/uta-load.md)) sets `meta.schema_version` to the code's value if they differ, and sets `meta."updated on"` to now.[^loading]

# Rule of thumb

Bump `schema_version` when a [migration](/schema/migrations.md) changes something clients depend on, such as a key, a removed column, or changed view semantics. Additive columns have historically been bundled into the same bump.

[^models]: src/uta/models.py
[^loading]: uta.loading.update_meta_data
