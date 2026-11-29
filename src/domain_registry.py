"""Compatibility entry point for src.domain_registry."""
import sys

from src.backend.domains import domain_registry as implementation

sys.modules[__name__] = implementation
