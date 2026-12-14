---
type: Data Source
title: NCBI input files
description: Gene, RefSeq RNA/protein and genome assembly files rsynced from ftp.ncbi.nlm.nih.gov for each UTA update.
resource: https://github.com/invitae/uta/blob/main/etc/ncbi-files.txt
tags: [data, ncbi, refseq, assemblies]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-14T03:30:00Z }
sources:
  - id: files
    resource: https://github.com/invitae/uta/blob/main/etc/ncbi-files.txt
    title: etc/ncbi-files.txt
  - id: extract
    resource: https://github.com/invitae/uta/blob/main/sbin/uta-extract
    title: sbin/uta-extract
  - id: mrna-readme
    resource: https://ftp.ncbi.nlm.nih.gov/refseq/H_sapiens/mRNA_Prot/README
    title: NCBI README for species-specific RefSeq directories
    author: team:ncbi-refseq
    last_modified: 2018-05-23T00:00:00Z
---

# Files

| NCBI path | Used by | Produces |
|-----------|---------|----------|
| `gene/DATA/GENE_INFO/Mammalia/Homo_sapiens.gene_info.gz` | `ncbi-parse-geneinfo` | `geneinfo.gz` → `gene` |
| `gene/DATA/gene2refseq.gz` | `ncbi-parse-gene2refseq` | `assocacs.gz` → `associated_accessions` |
| `refseq/H_sapiens/mRNA_Prot/human.*.rna.gbff.gz` | `ncbi-parse-gbff` | `txinfo.gz` → `transcript`, `translation_exception` |
| `refseq/H_sapiens/mRNA_Prot/human.*.rna.fna.gz` | `seqrepo-load` | transcript sequences |
| `refseq/H_sapiens/mRNA_Prot/human.*.protein.faa.gz` | `seqrepo-load` | protein sequences |
| `genomes/.../<assembly>/<assembly>_genomic.gff.gz` | `ncbi-parse-gff`, `ncbi_parse_genomic_gff.py` | `exonsets.gz` → `exon_set`, `exon` |
| `genomes/.../<assembly>/<assembly>_genomic.fna.gz` | `seqrepo-load` | genome sequences for alignment |
| `genomes/.../<assembly>/<assembly>_assembly_report.txt` | reference only | |

Paths are relative to `https://ftp.ncbi.nlm.nih.gov/`. rsync is no longer offered, as of 2026-06-01. Genome paths sit under `genomes/refseq/vertebrate_mammalian/Homo_sapiens/all_assembly_versions/`.[^files]

# RefSeq file numbering

The `N` in `human.N.rna.gbff.gz` is a size-based split number, not a chromosome. NCBI splits the species set by file size and numbers the parts in sequence.[^mrna-readme] Accession types are mixed across files, and so are chromosomes. In 2026-12, chromosome 10 records were in `human.1`, `human.4`, `human.8`, `human.15` and others. `human.10` held only predicted XM records, so [ncbi-parse-gbff](/workflow/uta-extract.md#ncbi-parse-gbff) logged "0 genes" for it. The number of files changes between releases (14 in 2024-09, 15 in 2026-12).

# Assemblies

| Assembly | Accession |
|----------|-----------|
| GRCh37.p13 | `GCF_000001405.25` |
| GRCh38.p14 | `GCF_000001405.40` |
| T2T-CHM13v2.0 | `GCF_009914755.1` |

To add or bump an assembly patch, edit `etc/ncbi-files.txt`. `uta-extract` picks up every `GCF_*_genomic.gff.gz` it finds.[^extract]

# Not from these files

* Mitochondrial transcripts come from E-utilities: [mito-extract](/workflow/mito-extract.md).
* Historical transcripts come from the RS_2023_03 historical release: [historical backfill](/one-time/refseq-historical-backfill.md).

[^files]: etc/ncbi-files.txt
[^extract]: sbin/uta-extract
[^mrna-readme]: NCBI README for species-specific RefSeq directories
