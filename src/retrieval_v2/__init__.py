"""Directed, date-valid graph retrieval with vector fallback (Spec 005 follow-up)."""
from .core import Config, retrieve, mentions
from .service import DirectedRetriever

__all__ = ['Config', 'retrieve', 'mentions', 'DirectedRetriever']
