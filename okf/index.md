---
okf_version: "0.2"
---

# UTA Update Project

Knowledge bundle for building a new release of the Universal Transcript Archive (UTA) from NCBI data and updating SeqRepo alongside it.

* [Overview](overview.md) - What the UTA update project is, who uses the output, and how the pieces fit together.

# Sections

* [Workflow](workflow/) - The regular update procedure, step by step (docker compose services).
* [One-time workflows](one-time/) - Backfills and checks that are run once or on demand, not on every release.
* [Data](data/) - NCBI inputs and the intermediate TSV files produced during extraction.
* [Schema](schema/) - The UTA PostgreSQL schema, its tables, and the Alembic migration chain.
* [Concepts](concepts/) - Domain topics that explain why the pipeline does what it does.
* [Operations](operations/) - Configuration, releases, and known issues.
