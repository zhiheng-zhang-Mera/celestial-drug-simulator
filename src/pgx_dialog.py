"""Compatibility entry point for src.pgx_dialog."""
import sys

from src.frontend.physiology import pgx_dialog as implementation

sys.modules[__name__] = implementation
