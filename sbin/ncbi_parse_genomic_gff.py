#!/usr/bin/env python

"""Write exonsets from NCBI GFF alignments, as obtained from
ftp://ftp.ncbi.nlm.nih.gov/genomes/refseq/vertebrate_mammalian/Homo_sapiens/all_assembly_versions
This service appeared in April 2015 and is due to update weekly.

See uta.formats for a description of those file formats.

In a nutshell, this means that you'll get data like this:

ncbi-gff.exonsets.gz:
tx_ac   alt_ac  method  strand  exons_se_i
NM_130786.3 NC_000019.9 splign  -1  58864769,58864865;588646...
NM_130786.3 NC_018930.2 splign  -1  58858699,58858795;588585...
NM_130786.3 AC_000151.1 splign  -1  55173924,55174020;551738...
NM_138933.2 NC_000010.10    splign  -1  52645340,52645435;52...

UTA requires that the exon structure of a transcript accession as
defined on its own sequence is unique. Although this is mostly true,
there are instances where NCBI reports different exon structures for a
single transcript. For example, NM_001300954.1 aligns with 11 exons on
NC_000011.9 and 5 exons on NW_003871081.1, and the differences are NOT
due merely to concatenation of adjacent spans.
"""

import argparse
import importlib_resources
import logging.config
import sys
from collections import defaultdict
from dataclasses import dataclass
from typing import List, Optional

from uta.formats.exonset import ExonSet, ExonSetWriter
from uta.tools.file_utils import open_file

logger = logging.getLogger(__name__)


@dataclass
class GFFRecord:
    seqid: str
    start: int
    end: int
    strand: str
    exon_number: int
    parent_id: str
    transcript_id: str

    @property
    def key(self) -> str:
        return f"{self.transcript_id}:{self.seqid}"


def _sort_exons(exons: List[GFFRecord]) -> List[GFFRecord]:
    return sorted(exons, key=lambda e: e.exon_number)


def parse_gff_record(line: str) -> Optional[GFFRecord]:
    """Parses a single line from a GFF file and returns a GFFRecord if record is an exon aligned to an NC_ chromosome and has a transcript id starting with NM_ or NR_."""
    # NC_000001.10	BestRefSeq	exon	11874	12227	.	+	.	ID=exon-NR_046018.2-1;Parent=rna-NR_046018.2;Dbxref=GeneID:100287102,Genbank:NR_046018.2,HGNC:HGNC:37102;gbkey=misc_RNA;gene=DDX11L1;product=DEAD/H-box helicase 11 like 1 (pseudogene);pseudo=true;transcript_id=NR_046018.2
    # NC_000001.10	BestRefSeq	exon	12613	12721	.	+	.	ID=exon-NR_046018.2-2;Parent=rna-NR_046018.2;Dbxref=GeneID:100287102,Genbank:NR_046018.2,HGNC:HGNC:37102;gbkey=misc_RNA;gene=DDX11L1;product=DEAD/H-box helicase 11 like 1 (pseudogene);pseudo=true;transcript_id=NR_046018.2
    # NC_000001.10	BestRefSeq	exon	13221	14409	.	+	.	ID=exon-NR_046018.2-3;Parent=rna-NR_046018.2;Dbxref=GeneID:100287102,Genbank:NR_046018.2,HGNC:HGNC:37102;gbkey=misc_RNA;gene=DDX11L1;product=DEAD/H-box helicase 11 like 1 (pseudogene);pseudo=true;transcript_id=NR_046018.2

    fields = line.strip().split("\t")
    if len(fields) != 9:
        raise ValueError(f"Expected 9 tab-separated fields, got {len(fields)}")

    seqid, source, feature, start, end, score, strand, phase, attributes_str = fields

    if feature != "exon":
        return

    attributes = {}
    for attr_str in attributes_str.split(";"):
        if "=" in attr_str:
            key, value = attr_str.split("=")
            attributes[key.lower()] = value

    parent_id = attributes.get("parent")
    transcript_id = attributes.get("transcript_id")
    if (
        not transcript_id
        or (not transcript_id.startswith("NM_") and not transcript_id.startswith("NR_"))
        or not parent_id
    ):
        return
    try:
        exon_number = _get_exon_number_from_id(alignment_id=attributes.get("id"))
    except (ValueError, IndexError):
        raise ValueError(f'Failed to parse exon number from {attributes.get("id")}')

    return GFFRecord(
        seqid=seqid,
        start=int(start),
        end=int(end),
        strand=strand,
        exon_number=exon_number,
        parent_id=parent_id,
        transcript_id=transcript_id,
    )


def _get_exon_number_from_id(alignment_id: str) -> int:
    """
    Pulls the exon number from the alignment id. Expects the id to be in the format
    exon-<transcript_id>-<exon_number>
    """
    return int(alignment_id.split("-")[-1])


def parse_gff_files(file_paths: List[str]) -> dict[str, List[GFFRecord]]:
    """Read exon records from GFF files, grouped by transcript and sequence.

    A sequence can be annotated in more than one GFF: GRCh37 patch scaffolds such as
    NW_003871093.1 also appear in the GRCh38 GFF. Each transcript/sequence pair is taken from
    the first file that has it; later files are ignored for that pair. Merging them would
    list every exon twice, which load-exonset then rejects as an exon structure mismatch.
    """
    tx_data = defaultdict(list)
    key_source = {}  # key -> file it was first read from
    for file_path in file_paths:
        file_data = defaultdict(list)
        with open_file(file_path) as f:
            for line in f:
                if line.startswith("#"):
                    continue
                try:
                    record = parse_gff_record(line)
                except ValueError as e:
                    raise Exception(f"Failed at line :{line} with error: {e}")
                if record:
                    file_data[record.key].append(record)
        n_dup = n_diff = 0
        for key, records in file_data.items():
            if key in key_source:
                n_dup += 1
                if _exon_spans(records) != _exon_spans(tx_data[key]):
                    n_diff += 1
                    logger.warning(
                        f"{key}: exons in {file_path} differ from {key_source[key]}; keeping the latter"
                    )
                continue
            key_source[key] = file_path
            tx_data[key] = records
        if n_dup:
            logger.info(
                f"{file_path}: ignored {n_dup} transcript/sequence pairs already read from an earlier file "
                f"({n_diff} with different exons)"
            )
    return {k: _sort_exons(v) for k, v in tx_data.items()}


def _exon_spans(records: List[GFFRecord]) -> List[tuple]:
    return sorted((r.start, r.end, r.strand) for r in records)


def get_zero_based_exon_ranges(transcript_exons: List[GFFRecord]) -> str:
    """Convert exon ranges to 0-based half-open format"""
    formatted_exons = []
    for ex in transcript_exons:
        formatted_exons.append(",".join(map(str, (ex.start - 1, ex.end))))
    return ";".join(formatted_exons)


if __name__ == "__main__":
    logging_conf_fn = importlib_resources.files("uta").joinpath("etc/logging.conf")
    logging.config.fileConfig(logging_conf_fn, disable_existing_loggers=False)
    logging.getLogger().setLevel(logging.INFO)
    logger = logging.getLogger(__name__)

    parser = argparse.ArgumentParser(description="Parse GFF file.")
    parser.add_argument("gff_files", nargs="+", type=str, help="Path to GFF file(s)")
    args = parser.parse_args()

    gff_files = args.gff_files
    esw = ExonSetWriter(sys.stdout)

    transcript_alignments = parse_gff_files(gff_files)
    logger.info(
        f"read {len(transcript_alignments)} transcript alignments from file(s): {', '.join(gff_files)}"
    )

    for transcript_exons in transcript_alignments.values():
        exons_se = get_zero_based_exon_ranges(transcript_exons)
        e = transcript_exons[0]
        es = ExonSet(
            tx_ac=e.transcript_id,
            alt_ac=e.seqid,
            method="splign",
            strand=-1 if e.strand == "-" else 1,
            exons_se_i=exons_se,
        )
        esw.write(es)
