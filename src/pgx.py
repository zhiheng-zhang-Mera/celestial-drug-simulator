"""Compatibility entry point for src.pgx."""
import sys

from src.backend.populations import pgx as implementation

sys.modules[__name__] = implementation
