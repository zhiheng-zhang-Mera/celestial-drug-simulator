"""Compatibility entry point for src.web_body."""
import sys

from src.frontend.physiology import web_body as implementation

sys.modules[__name__] = implementation
