---
type: Data Source
title: NCBI input files
description: Gene, RefSeq RNA/protein and genome assembly files rsynced from ftp.ncbi.nlm.nih.gov for each UTA update.
resource: https://github.com/invitae/uta/blob/main/etc/ncbi-files.txt
tags: [data, ncbi, refseq, assemblies]
generated: { by: claude-code/claude-opus-5-5, at: 2026-12-13T23:36:48Z }
sources:
  - id: files
    resource: https://github.com/invitae/uta/blob/main/etc/ncbi-files.txt
    title: etc/ncbi-files.txt
  - id: extract
    resource: https://github.com/invitae/uta/blob/main/sbin/uta-extract
    title: sbin/uta-extract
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
