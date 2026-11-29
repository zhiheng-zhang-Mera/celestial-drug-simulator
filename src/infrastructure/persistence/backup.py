"""Create a consistent SQLite snapshot and replace the destination atomically."""
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile


def backup_database(connect, current, target):
    temp = None
    try:
        destination = Path(target).resolve()
        if destination.parent == current.parent.resolve():
            raise ValueError('请将备份保存到研究数据库目录之外。')
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as file:
            temp = Path(file.name)
        with closing(connect()) as source, closing(sqlite3.connect(temp)) as copy:
            source.backup(copy)
        os.replace(temp, destination)
    finally:
        if temp:
            temp.unlink(missing_ok=True)
