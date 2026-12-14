#!/usr/bin/env python

"""Fill in missing transcript exon structures in a txinfo file from the NCBI GRCh38 GFF.

ncbi-parse-gbff takes a transcript's exon structure from the `exon` features of its GenBank
record. Some RefSeq records have no `exon` features at all (849 NM/NR records in RefSeq
release 238, from every record year, most of them multi-exon). Their txinfo rows have an
empty `exons_se_i`, and `uta load-txinfo` skips them ("no exons?!").

The GRCh38 GFF still places these transcripts on the genome, in one of two ways:

* `cDNA_match` lines, written by NCBI only when the transcript has indels relative to the
  genome. Each line is one exon block, and its `Target` attribute holds the block's
  transcript coordinates, which are used as they are.
* `exon` features otherwise. They have genome coordinates only. With no `cDNA_match`, the
  alignment has no indels, so every transcript exon is as long as its genome exon; summing
  the genome exon lengths in exon order gives the transcript coordinates.

A derived structure is used only when it is unambiguous and checkable:

* it comes from an `NC_` sequence in the given GFF (pass the GRCh38 GFF);
* for `cDNA_match`: pct_coverage is 100 and pct_identity_gap is above the threshold (default
  95, the strict threshold of ncbi-parse-gff);
* the exons tile the transcript from 0 and end exactly at the transcript's length, read from
  the RNA FASTA files of the release;
* if the transcript is placed more than once (for example PAR copies on X and Y), all
  placements give the same structure.

Rows that don't qualify are written unchanged, so load-txinfo skips them as before.

With --compare, nothing is filled. The same derivation is applied to every row that already
has exons, and the script reports how often the derived structure equals the GenBank one.

Usage:
    ncbi_fill_txinfo_exons.py --gff GRCh38_genomic.gff.gz --fasta human.*.rna.fna.gz -- txinfo.gz > out
    ncbi_fill_txinfo_exons.py --gff GRCh38_genomic.gff.gz --fasta human.*.rna.fna.gz --compare -- txinfo.gz
"""

import argparse
import collections
import importlib_resources
import logging.config
import sys
from typing import Dict, Iterable, List, Optional, Set, Tuple

from uta.formats.txinfo import TxInfoReader, TxInfoWriter
from uta.tools.file_utils import open_file

logger = logging.getLogger(__name__)

ExonsSeI = Tuple[Tuple[int, int], ...]


def _attrs(col9: str) -> Dict[str, str]:
    return dict(kv.split("=", 1) for kv in col9.split(";") if "=" in kv)


def read_gff_placements(lines: Iterable[str], wanted: Set[str], min_pct_identity_gap: float = 95.0):
    """Collect, per wanted transcript, its cDNA_match alignments and exon-feature placements on NC_ sequences.

    Returns (cdna, exons):
      cdna[tx]  -> list of alignments; each a list of (tx_start0, tx_end, pct_coverage, pct_identity_gap)
      exons[tx] -> list of placements; each a list of (exon_number, genome_length)
    """
    cdna = collections.defaultdict(lambda: collections.defaultdict(list))
    exons = collections.defaultdict(lambda: collections.defaultdict(list))
    for line in lines:
        if line.startswith("#"):
            continue
        f = line.rstrip("\n").split("\t")
        if len(f) != 9 or not f[0].startswith("NC_") or f[2] not in ("cDNA_match", "exon"):
            continue
        a = _attrs(f[8])
        if f[2] == "cDNA_match":
            target = a.get("Target", "").split()
            if len(target) < 3 or target[0] not in wanted:
                continue
            cdna[target[0]][(f[0], a.get("ID"))].append(
                (int(target[1]) - 1, int(target[2]),
                 float(a.get("pct_coverage", 0)), float(a.get("pct_identity_gap", 0))))
        else:
            tx = a.get("transcript_id")
            if tx not in wanted:
                continue
            exon_number = int(a.get("ID", "").rsplit("-", 1)[-1])
            exons[tx][(f[0], a.get("Parent"))].append((exon_number, int(f[4]) - int(f[3]) + 1))
    return ({tx: list(v.values()) for tx, v in cdna.items()},
            {tx: list(v.values()) for tx, v in exons.items()})


def read_fasta_lengths(fasta_files: List[str], wanted: Set[str]) -> Dict[str, int]:
    lengths: Dict[str, int] = {}
    for fn in fasta_files:
        with open_file(fn) as fh:
            ac, n = None, 0
            for line in fh:
                if line.startswith(">"):
                    if ac in wanted:
                        lengths[ac] = n
                    ac, n = line[1:].split(None, 1)[0], 0
                else:
                    n += len(line.strip())
            if ac in wanted:
                lengths[ac] = n
    return lengths


def _tiles(exons: ExonsSeI, length: Optional[int]) -> bool:
    if not exons or exons[0][0] != 0:
        return False
    if any(s != prev_e for (_, prev_e), (s, _) in zip(exons, exons[1:])):
        return False
    return length is not None and exons[-1][1] == length


def structure_from_cdna_match(blocks, min_pct_identity_gap: float) -> Optional[ExonsSeI]:
    if blocks[0][2] < 100.0 or blocks[0][3] <= min_pct_identity_gap:
        return None
    return tuple(sorted((s, e) for s, e, _, _ in blocks))


def structure_from_exon_features(features) -> ExonsSeI:
    out, pos = [], 0
    for _, glen in sorted(features):
        out.append((pos, pos + glen))
        pos += glen
    return tuple(out)


def derive(tx_ac: str, cdna, exon_placements, length: Optional[int],
           min_pct_identity_gap: float) -> Tuple[Optional[ExonsSeI], str]:
    """Return (exons, source) or (None, reason)."""
    if length is None:
        return None, "transcript not in RNA FASTA"
    if tx_ac in cdna:
        # cDNA_match exists only for alignments with indels; exon features would be off.
        structures = {structure_from_cdna_match(b, min_pct_identity_gap) for b in cdna[tx_ac]}
        source = "cDNA_match"
    elif tx_ac in exon_placements:
        structures = {structure_from_exon_features(p) for p in exon_placements[tx_ac]}
        source = "exon features"
    else:
        return None, "no NC_ placement in GFF"
    if None in structures:
        return None, f"{source}: alignment below coverage/identity threshold"
    if len(structures) > 1:
        return None, f"{source}: placements disagree"
    exons = structures.pop()
    if not _tiles(exons, length):
        return None, f"{source}: exons don't tile the transcript length"
    return exons, source


def serialize(exons: ExonsSeI) -> str:
    return ";".join(f"{s},{e}" for s, e in exons)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("txinfo", help="txinfo file (gzip ok)")
    ap.add_argument("--gff", required=True, help="NCBI GRCh38 genomic GFF")
    ap.add_argument("--fasta", nargs="+", required=True, help="RNA FASTA files of the release (for lengths)")
    ap.add_argument("--min-pct-identity-gap", type=float, default=95.0)
    ap.add_argument("--compare", action="store_true",
                    help="don't fill; compare derived and GenBank exons for rows that have exons")
    opts = ap.parse_args(argv)

    with open_file(opts.txinfo) as f:
        rows = list(TxInfoReader(f))
    wanted = {r.ac for r in rows if bool(r.exons_se_i) == opts.compare}
    logger.info(f"{len(rows)} txinfo rows; {len(wanted)} to {'compare' if opts.compare else 'fill'}")

    with open_file(opts.gff) as f:
        cdna, exon_placements = read_gff_placements(f, wanted)
    lengths = read_fasta_lengths(opts.fasta, wanted)
    logger.info(f"GFF: {len(cdna)} with cDNA_match, {len(exon_placements)} with exon features; "
                f"{len(lengths)} lengths from FASTA")

    stats = collections.Counter()
    examples = collections.defaultdict(list)
    tiw = None if opts.compare else TxInfoWriter(sys.stdout)
    for r in rows:
        if r.ac in wanted:
            exons, how = derive(r.ac, cdna, exon_placements, lengths.get(r.ac), opts.min_pct_identity_gap)
            if opts.compare:
                if exons is None:
                    outcome = "not derivable: " + how
                else:
                    outcome = ("identical" if serialize(exons) == r.exons_se_i else "DIFFERENT") + f" ({how})"
                if len(examples[outcome]) < 5 and not outcome.startswith("identical"):
                    examples[outcome].append(
                        f"{r.ac} genbank={r.exons_se_i} derived={serialize(exons) if exons else '-'}")
            else:
                if exons is None:
                    outcome = "left empty: " + how
                    if len(examples[outcome]) < 5:
                        examples[outcome].append(r.ac)
                else:
                    r.exons_se_i = serialize(exons)
                    outcome = f"filled ({how})"
            stats[outcome] += 1
        if tiw is not None:
            tiw.write(r)

    for outcome, n in stats.most_common():
        logger.info(f"{n:7d} {outcome}")
    for outcome, exs in examples.items():
        for e in exs:
            logger.info(f"  e.g. {outcome}: {e[:300]}")
    return 0


if __name__ == "__main__":
    logging_conf_fn = importlib_resources.files("uta").joinpath("etc/logging.conf")
    logging.config.fileConfig(logging_conf_fn, disable_existing_loggers=False)
    logging.getLogger().setLevel(logging.INFO)
    sys.exit(main())
