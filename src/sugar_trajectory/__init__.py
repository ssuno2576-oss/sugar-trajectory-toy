"""Synthetic demonstration of fixed multivariate trajectory calculations."""

from .api import AnalysisResult, analyze, analyze_groups, reference_settings
from .core import SUGARS
from .toy import make_toy_data

__version__ = "0.1.0"
__all__ = ["AnalysisResult", "analyze", "analyze_groups", "reference_settings", "make_toy_data", "SUGARS"]
