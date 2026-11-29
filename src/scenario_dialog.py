"""Compatibility entry point for src.scenario_dialog."""
import sys

from src.frontend.regimen import scenario_dialog as implementation

sys.modules[__name__] = implementation
