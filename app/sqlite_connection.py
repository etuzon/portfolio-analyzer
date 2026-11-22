"""SQLite transaction contexts that also release their owned connection."""
import sqlite3


class ClosingConnection(sqlite3.Connection):
    """Preserve SQLite commit/rollback behavior, then close deterministically.

    The standard connection context only completes the transaction. Waiting
    for its reference cycles to be collected can exhaust file descriptors
    during concurrent inventory and research reads.
    """

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()
