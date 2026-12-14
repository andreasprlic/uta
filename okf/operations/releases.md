---
type: Reference
title: UTA releases
description: Release names referenced in the repo and dumps present in the local work directory.
tags: [releases, history]
status: draft
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T02:15:00Z }
stale_after: 2027-06-13T00:00:00Z
sources:
  - id: readme
    resource: https://github.com/invitae/uta/blob/main/README.md
    title: README
  - id: local-artifacts
    resource: output/artifacts in the local checkout (not version-controlled)
    title: Local work directory listing, 2026-12-13
---

# Referenced in the repo

* `uta_20210129b`: last public biocommons release before this project, schema `1.1`. It is the default source in the README and the hard-coded source of the [gene_id backfill](/one-time/gene-id-backfill.md).[^readme]
* `uta_20240512`: example destination name in the README.

# uta_20261214 (in progress)

| Field | Value |
|-------|-------|
| Base release | `uta_20241220` (`biocommons/uta:uta_20241220`, schema_version 1.2) |
| Passes | 2A only (mito and splign-manual carried over from the base) |
| SeqRepo snapshot | `2024-12-20`, the latest remote instance as of 2026-12-14. Pulled `master`: 1,144,093 sequences, 5,865,328 aliases, 35 namespaces, 13.5 GB |
| NCBI download date | 2026-12-14 (UTC), over HTTPS. RefSeq release 238; `mRNA_Prot` files dated 2026-12-08 |
| Repo commit | branch `okf-knowledge-base-and-pass-chaining` at 91905d3 or later |
| Work dirs | `ncbi-data/2026-12`, `output/2026-12/{artifacts,logs}` |
| uta-diff | pending |

Progress:

* 2026-12-14: setup done. The first `docker build` failed on `pkg_resources` (fixed by pinning setuptools <82). `grant-permissions` added to `uta-load`. The image was rebuilt and smoke-tested.
* 2026-12-14: step 1 `seqrepo-pull` finished without errors. Verified `master` with `show-status`, opened it writable, and fetched `NM_000059.4` and `NC_000001.11`. The volume uses 15 GB including the hard-linked snapshot.
* 2026-12-14: `ncbi-download` could not run, because NCBI retired rsync on 2026-06-01. Rewrote it to use HTTPS. Tested with a dry run (56 files: 15 `human.N` RNA/protein sets plus 3 assemblies) and a real download of the assembly reports (md5 ok). GRCh38.p14 is still the newest GRCh38 patch.
* 2026-12-14: `ncbi-download` started over HTTPS: 56 files at about 18 MB/s. `gene2refseq.gz` alone is 2.45 GB, since it covers all species.
* 2026-12-14: `ncbi-download` complete: 56 files, 10 GB, every file passed its size check and its md5 or gzip check. `gene2refseq.gz` took 156 s.
* 2026-12-14: `uta-extract` started. `geneinfo.gz`: 194,230 human genes, none with an empty `hgnc`.
* 2026-12-14: `assocacs.gz`: 277,172 rows (NM 74,830 / XM 126,668 / NR 25,088 / XR 50,573), of which 197,697 link to a protein. Non-coding rows have `pro_ac` `-`. 13 mitochondrial proteins (YP_) have `tx_ac` `-`, because mito genes have no RNA accession; they are covered by the mito pass.
* 2026-12-14: `ncbi-parse-gbff` runs at about 1–8 minutes per file (`human.4`: 11,978 NM + 295 NR; `human.15`: 2,543 NM + 229 NR plus 63k XM/XR skipped; `human.10`: XM/XR only).
* 2026-12-14: `ncbi-parse-gbff` done after 15 files (02:08, about 1 h 50 min): NM 70,993 / NR 24,633 / XM 126,668 / XR 50,573. The XM and XR totals match `assocacs` exactly.
* 2026-12-14: `txinfo.gz` holds 70,993 NM + 24,633 NR, which is 3,837 NM and 455 NR fewer than `assocacs`. None of the 4,294 missing accessions appear in the release's `human.*.rna.fna.gz` (272,867 sequences), so they are listed in `gene2refseq` but not in this RefSeq mRNA release. They can't be loaded, because there is no record or sequence for them. Two accessions differ only by version (`NM_001004065.5` and `NM_001198656.2` in txinfo, the older version in `gene2refseq`).
* 2026-12-14: `codon_table` is 1 for all 70,993 NM and empty for NR. 91 transcripts have a `transl_except`.
* 2026-12-14: exonsets. Coalescing `cdna_match` and `exon_block` gave 300,809 exonsets and skipped 25,077 duplicates; the `cdna_match` copy wins. Each skipped duplicate logs a WARNING, many of them on the T2T-CHM13 chromosomes (`NC_0609xx`). This is expected. `filter_exonset_transcripts` dropped exonsets for 312 transcripts that have no txinfo (`filtered_tx_acs.txt` has 337 lines), which leaves 300,472 `splign` exonsets in `exonsets.gz`. FASTA files were copied into the work dir.
* 2026-12-14: `uta-extract` complete without errors.
* Next: `seqrepo-load`, then `uta-load`.

# Dumps seen locally

Found in `output/artifacts/` in the author's checkout. The timestamps are file modification times.[^local-artifacts]

| Dump | Written | Size (bytes) | Change vs. previous |
|------|---------|--------------|---------------------|
| `uta_20210129c` | 2024-09-12 16:46 | 296,292,416 | |
| `uta_20240817` | 2024-09-12 19:30 | 324,072,198 | +27.8 MB |
| `uta_20240912` | 2024-09-12 22:12 | 324,070,268 | ≈ 0 |
| `uta_20240913` | 2024-09-13 08:31 | 324,071,267 | ≈ 0 |
| `uta_20240914` | 2024-09-14 13:29 | 359,750,519 | +35.7 MB |
| `uta_20240915` | 2024-09-14 22:23 | 359,769,016 | +18 KB |

All six were written within three days, which fits a series of [chained passes](/workflow/update-procedure.md#passes-must-be-chained). The last local `load-txinfo.log` shows a 37-transcript load (37 new), which would be consistent with the tiny `uta_20240915` step being the mito pass. **This is unconfirmed.** Whoever ran these builds should record what each one contains, which source it was cloned from, the NCBI download date, and the SeqRepo snapshot.

# What to record per release

| Field | Why |
|-------|-----|
| Name and source release | Lineage, since every release is incremental |
| NCBI download date | NCBI files change in place |
| SeqRepo snapshot name | From `seqrepo list-remote-instances` |
| Passes run (2A/2B/2C, backfills) | Determines contents |
| `uta-diff` output | Sanity check against the previous release |
| Git commit of this repo | Reproducibility |

[^readme]: README
[^local-artifacts]: Local work directory listing, 2026-12-13
