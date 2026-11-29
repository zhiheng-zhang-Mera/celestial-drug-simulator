"""Compatibility entry point for src.webview_host."""
import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.frontend.physiology import webview_host as implementation

if __name__ == '__main__':
    implementation.main()
else:
    sys.modules[__name__] = implementation
