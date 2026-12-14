import unittest

from sbin.ncbi_fill_txinfo_exons import derive, read_gff_placements, structure_from_exon_features


def gff(seqid, feature, start, end, col9):
    return "\t".join([seqid, "RefSeq", feature, str(start), str(end), ".", "+", ".", col9]) + "\n"


class TestFillTxinfoExons(unittest.TestCase):
    def test_exon_features_are_summed_in_exon_order(self):
        # exon features may appear in any order; exon number defines transcript order
        lines = [
            gff("NC_000021.9", "exon", 500, 649, "ID=exon-NR_1.1-2;Parent=rna-NR_1.1;transcript_id=NR_1.1"),
            gff("NC_000021.9", "exon", 100, 199, "ID=exon-NR_1.1-1;Parent=rna-NR_1.1;transcript_id=NR_1.1"),
        ]
        cdna, exons = read_gff_placements(lines, {"NR_1.1"})
        self.assertEqual(cdna, {})
        self.assertEqual(derive("NR_1.1", cdna, exons, 250, 95.0), (((0, 100), (100, 250)), "exon features"))

    def test_length_mismatch_is_rejected(self):
        lines = [gff("NC_000021.9", "exon", 100, 199, "ID=exon-NR_1.1-1;Parent=rna-NR_1.1;transcript_id=NR_1.1")]
        cdna, exons = read_gff_placements(lines, {"NR_1.1"})
        exons_, reason = derive("NR_1.1", cdna, exons, 101, 95.0)
        self.assertIsNone(exons_)
        self.assertIn("don't tile", reason)

    def test_non_nc_placements_are_ignored(self):
        lines = [gff("NW_003871093.1", "exon", 1, 100, "ID=exon-NR_1.1-1;Parent=rna-NR_1.1;transcript_id=NR_1.1")]
        cdna, exons = read_gff_placements(lines, {"NR_1.1"})
        self.assertEqual(derive("NR_1.1", cdna, exons, 100, 95.0), (None, "no NC_ placement in GFF"))

    def test_cdna_match_takes_precedence_and_uses_target_coordinates(self):
        # with indels, genome block lengths differ from transcript block lengths
        attrs = "ID=aln1;Target=NM_1.1 {} {} +;pct_coverage=100;pct_identity_gap=99.5;pct_identity_ungap=99.9"
        lines = [
            gff("NC_000001.11", "cDNA_match", 1000, 1101, attrs.format(1, 100)),
            gff("NC_000001.11", "cDNA_match", 2000, 2049, attrs.format(101, 150)),
            gff("NC_000001.11", "exon", 1000, 1101, "ID=exon-NM_1.1-1;Parent=rna-NM_1.1;transcript_id=NM_1.1"),
            gff("NC_000001.11", "exon", 2000, 2049, "ID=exon-NM_1.1-2;Parent=rna-NM_1.1;transcript_id=NM_1.1"),
        ]
        cdna, exons = read_gff_placements(lines, {"NM_1.1"})
        self.assertEqual(derive("NM_1.1", cdna, exons, 150, 95.0), (((0, 100), (100, 150)), "cDNA_match"))

    def test_low_coverage_cdna_match_is_rejected(self):
        attrs = "ID=aln1;Target=NM_1.1 1 100 +;pct_coverage=90;pct_identity_gap=99.5;pct_identity_ungap=99.9"
        cdna, exons = read_gff_placements([gff("NC_000001.11", "cDNA_match", 1, 100, attrs)], {"NM_1.1"})
        self.assertIsNone(derive("NM_1.1", cdna, exons, 100, 95.0)[0])

    def test_disagreeing_placements_are_rejected(self):
        lines = [
            gff("NC_000023.11", "exon", 1, 100, "ID=exon-NR_1.1-1;Parent=rna-NR_1.1;transcript_id=NR_1.1"),
            gff("NC_000024.10", "exon", 1, 50, "ID=exon-NR_1.1-1;Parent=rna-NR_1.1-2;transcript_id=NR_1.1"),
            gff("NC_000024.10", "exon", 80, 129, "ID=exon-NR_1.1-2;Parent=rna-NR_1.1-2;transcript_id=NR_1.1"),
        ]
        cdna, exons = read_gff_placements(lines, {"NR_1.1"})
        self.assertEqual(derive("NR_1.1", cdna, exons, 100, 95.0)[1], "exon features: placements disagree")

    def test_structure_from_exon_features(self):
        self.assertEqual(structure_from_exon_features([(2, 5), (1, 10)]), ((0, 10), (10, 15)))


if __name__ == "__main__":
    unittest.main()
