"""Evidence-only generation with canonical citations and fail-closed checks."""
from .service import AnswerService, validate_generation

__all__ = ['AnswerService', 'validate_generation']
