"""Compatibility entry point for src.system_relations."""
import sys

from src.backend.physiology import system_relations as implementation

sys.modules[__name__] = implementation
