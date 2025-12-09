import json
import logging
import time
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Set, Any
from urllib.parse import urlparse
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)

class WebCrawler:
    def __init__(
        self,
        cache_dir: str = "cache",
        delay_seconds: float = 1.0,
        max_retries: int = 3,
        timeout: int = 30,
        user_agent: str = None
    ):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.delay_seconds = delay_seconds
        self.timeout = timeout
        self.processed_urls = self._load_processed_urls()
        
        # Setup session with retry strategy
        self.session = requests.Session()
        retry_strategy = Retry(
            total=max_retries,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"],
            backoff_factor=1
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # Set headers
        if user_agent:
            self.session.headers.update({"User-Agent": user_agent})
        else:
            self.session.headers.update({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            })

    def _get_cache_path(self, url: str) -> Path:
        url_hash = hashlib.md5(url.encode()).hexdigest()
        return self.cache_dir / f"{url_hash}.html"

    def _load_processed_urls(self) -> Set[str]:
        processed_file = self.cache_dir / "processed_urls.json"
        if processed_file.exists():
            try:
                with open(processed_file, 'r') as f:
                    return set(json.load(f))
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Error loading processed URLs: {e}")
        return set()

    def _save_processed_urls(self):
        processed_file = self.cache_dir / "processed_urls.json"
        try:
            with open(processed_file, 'w') as f:
                json.dump(list(self.processed_urls), f)
        except IOError as e:
            logger.warning(f"Error saving processed URLs: {e}")

    def _is_cached(self, url: str) -> bool:
        cache_path = self._get_cache_path(url)
        return cache_path.exists() and cache_path.stat().st_size > 0

    def _load_from_cache(self, url: str) -> Optional[str]:
        cache_path = self._get_cache_path(url)
        if cache_path.exists():
            try:
                with open(cache_path, 'r', encoding='utf-8') as f:
                    return f.read()
            except IOError as e:
                logger.warning(f"Error loading from cache {url}: {e}")
        return None

    def _save_to_cache(self, url: str, content: str):
        cache_path = self._get_cache_path(url)
        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                f.write(content)
            logger.debug(f"Cached content for {url}")
        except IOError as e:
            logger.warning(f"Error saving to cache {url}: {e}")

    def download_url(self, url: str, force_refresh: bool = False) -> Optional[str]:
        """
        Download HTML content from a URL with caching and error handling.
        
        Args:
            url: URL to download
            force_refresh: Skip cache and re-download
            
        Returns:
            HTML content string or None if failed
        """
        # Check cache first (unless forcing refresh)
        if not force_refresh and self._is_cached(url):
            logger.info(f"Loading from cache: {url}")
            return self._load_from_cache(url)
        
        # Check if already processed
        if url in self.processed_urls and not force_refresh:
            logger.info(f"Already processed, skipping: {url}")
            return self._load_from_cache(url)
        
        try:
            logger.info(f"Downloading: {url}")
            
            # Add delay to avoid rate limiting
            if self.delay_seconds > 0:
                time.sleep(self.delay_seconds)
            
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            content_type = response.headers.get('content-type', '').lower()
            if 'text/html' not in content_type:
                logger.warning(f"Non-HTML content type {content_type} for {url}")
                return None
            
            html_content = response.text
            
            # Cache the content
            self._save_to_cache(url, html_content)
            
            # Mark as processed
            self.processed_urls.add(url)
            self._save_processed_urls()
            
            return html_content
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error downloading {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error downloading {url}: {e}")
            return None

    def download_metadata_batch(
        self, 
        metadata_list: List[Dict[str, Any]], 
        force_refresh: bool = False
    ) -> Dict[str, Optional[str]]:
        """
        Download HTML content for a batch of URLs from metadata.
        
        Args:
            metadata_list: List of metadata dictionaries containing URLs
            force_refresh: Skip cache and re-download
            
        Returns:
            Dictionary mapping URLs to HTML content or None
        """
        results = {}
        
        for i, metadata in enumerate(metadata_list):
            url = metadata.get('url')
            if not url:
                logger.warning(f"Metadata entry {i} missing URL, skipping")
                continue
                
            results[url] = self.download_url(url, force_refresh)
            
            if i % 10 == 0:
                logger.info(f"Processed {i + 1}/{len(metadata_list)} URLs")
        
        logger.info(f"Completed downloading {len(metadata_list)} URLs")
        return results

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        cache_files = list(self.cache_dir.glob("*.html"))
        total_size = sum(f.stat().st_size for f in cache_files)
        
        return {
            'cached_files': len(cache_files),
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'processed_urls': len(self.processed_urls),
            'cache_dir': str(self.cache_dir)
        }

    def clear_cache(self):
        """Clear all cached content."""
        cache_files = list(self.cache_dir.glob("*.html"))
        for cache_file in cache_files:
            try:
                cache_file.unlink()
            except IOError as e:
                logger.warning(f"Error deleting cache file {cache_file}: {e}")
        
        logger.info(f"Cleared {len(cache_files)} cache files")
        self.processed_urls.clear()
        self._save_processed_urls()


def load_metadata_from_file(file_path: str) -> List[Dict[str, Any]]:
    """
    Load metadata from a JSON file.
    
    Args:
        file_path: Path to JSON file containing metadata
        
    Returns:
        List of metadata dictionaries
    """
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        logger.error(f"Could not load metadata from {file_path}: {e}")
        return []
