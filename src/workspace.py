"""Compatibility entry point for src.workspace."""
import sys

from src.frontend.home import workspace as implementation

sys.modules[__name__] = implementation
