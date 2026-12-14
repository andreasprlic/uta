"""add gene.hgnc_id

Gene symbols change over time; HGNC IDs don't. NCBI gene_info carries the HGNC ID in its
dbXrefs, which UTA already stores in gene.xrefs (for example "HGNC:HGNC:1100" for BRCA1).
This adds it as its own indexed column, filled from xrefs, so transcripts can be looked up
by HGNC ID through transcript.gene_id -> gene.gene_id. load-geneinfo sets it from then on.

Revision ID: 3b7d2c9e1f40
Revises: 77076df4224c
Create Date: 2026-12-14 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3b7d2c9e1f40'
down_revision: Union[str, None] = '77076df4224c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('gene', sa.Column('hgnc_id', sa.Text(), nullable=True), schema='uta')
    # gene.xrefs is stored as a Postgres array literal, e.g. {MIM:113705,HGNC:HGNC:1100,...}
    op.execute(
        "update uta.gene set hgnc_id = substring(xrefs from '(?:^|[{,])HGNC:(HGNC:[0-9]+)') "
        "where xrefs like '%HGNC:HGNC:%'"
    )
    op.create_index(op.f('ix_uta_gene_hgnc_id'), 'gene', ['hgnc_id'], unique=False, schema='uta')


def downgrade() -> None:
    op.drop_index(op.f('ix_uta_gene_hgnc_id'), table_name='gene', schema='uta')
    op.drop_column('gene', 'hgnc_id', schema='uta')
