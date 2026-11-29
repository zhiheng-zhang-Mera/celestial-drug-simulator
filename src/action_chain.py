"""Compatibility entry point for src.action_chain."""
import sys

from src.backend.mechanisms import action_chain as implementation

sys.modules[__name__] = implementation
