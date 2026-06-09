"""linkaudit: report broken and absolute symlinks under a root."""

from .scanner import LinkRecord, audit, classify, iter_links

__all__ = ["LinkRecord", "audit", "classify", "iter_links"]
__version__ = "0.2.0"
