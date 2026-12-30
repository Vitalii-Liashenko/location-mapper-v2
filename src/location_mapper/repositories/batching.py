from collections.abc import Iterable, Mapping
from itertools import batched

from sqlalchemy import Connection, TextClause

BATCH_SIZE = 1000


def execute_in_batches(
    connection: Connection, statement: TextClause, rows: Iterable[Mapping[str, object]]
) -> None:
    """Executes the statement for all rows in batches; the caller manages the transaction."""
    for batch in batched(rows, BATCH_SIZE, strict=False):
        connection.execute(statement, list(batch))
