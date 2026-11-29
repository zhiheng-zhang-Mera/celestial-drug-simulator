"""Compatibility entry point for src.observation_dialog."""
import sys

from src.frontend.physiology import observation_dialog as implementation

sys.modules[__name__] = implementation
