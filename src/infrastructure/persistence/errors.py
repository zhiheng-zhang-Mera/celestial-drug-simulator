"""Storage exceptions exposed to application callers."""
from sqlite3 import Error as StorageError, IntegrityError as StorageConflict
