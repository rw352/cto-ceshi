"""
Content Pipeline for crawling and parsing ESPN content from Wayback Machine URLs.

This package provides:
- WebCrawler: Downloads and caches HTML content with error handling and throttling
- ESPNParser: Extracts structured data from HTML using BeautifulSoup with fallback selectors
- ContentPipelineOrchestrator: Command-line interface for processing metadata files
"""

from .crawler import WebCrawler, load_metadata_from_file
from .parser import ESPNParser
from .orchestrator import ContentPipelineOrchestrator

__version__ = "1.0.0"
__all__ = [
    'WebCrawler',
    'ESPNParser', 
    'ContentPipelineOrchestrator',
    'load_metadata_from_file'
]
