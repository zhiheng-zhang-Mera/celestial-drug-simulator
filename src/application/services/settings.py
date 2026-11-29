"""Application-facing operations for settings."""
from src.infrastructure.persistence.backup import backup_database as save_backup
from src.infrastructure.filesystem.paths import research_database


def backup_database(current, destination):
    from src.infrastructure.persistence.connection import connect
    save_backup(connect, current, destination)
