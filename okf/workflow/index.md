# Regular update procedure

* [Update procedure](update-procedure.md) - End-to-end playbook for producing a new UTA release.
* [Run checklist](run-checklist.md) - Practical sequence for a regular 2A update from the latest release, with pre-flight checks and macOS notes.
* [seqrepo-pull](seqrepo-pull.md) - Step 1: copy the latest SeqRepo snapshot into a docker volume.
* [ncbi-download](ncbi-download.md) - Step 2A.1: rsync the NCBI input files.
* [uta-extract](uta-extract.md) - Step 2A.2: parse NCBI files into intermediate TSV files.
* [uta-check-transcripts](uta-check-transcripts.md) - Optional: list transcripts in the old release that are missing from the new txinfo.
* [seqrepo-load](seqrepo-load.md) - Load new FASTA sequences into SeqRepo.
* [uta-load](uta-load.md) - Load intermediate files into a working schema, align, diff and dump.
* [Mitochondrial extract](mito-extract.md) - Step 2B: extract mitochondrial transcripts from NC_012920.1.
* [Splign-manual load](splign-manual.md) - Step 2C: load hand-curated splign alignments.
