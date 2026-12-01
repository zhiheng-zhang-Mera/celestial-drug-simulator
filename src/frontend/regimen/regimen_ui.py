"""Compatibility import for the regimen editor."""
import sys
from src.ui import regimen_editor as implementation
sys.modules[__name__] = implementation
