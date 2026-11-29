"""Stable locations of packaged resources and local research data."""
from pathlib import Path

INSTALL_ROOT = Path(__file__).resolve().parents[3]


def research_database():
    return Path.home() / '.celestial-drug-simulator' / 'research.sqlite'
