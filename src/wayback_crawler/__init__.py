"""Wayback Machine Crawler - Core components."""

import logging
import time
import json
from typing import Dict, List, Any, Optional
from urllib.parse import urlparse
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# Custom Exceptions
class WaybackError(Exception):
    """Base exception for Wayback operations."""
    pass

class WaybackAPIError(WaybackError):
    """API-related errors."""
    pass

class WaybackTimeoutError(WaybackError):
    """Timeout errors."""
    pass

class WaybackNoSnapshotsError(WaybackError):
    """No snapshots available."""
    pass


# Core Client
class WaybackClient:
    """Client for Internet Archive Wayback Machine API."""
    
    def __init__(self, timeout: int = 30, max_retries: int = 3):
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = self._create_session()
        self.logger = logging.getLogger(__name__)
    
    def _create_session(self) -> requests.Session:
        """Create HTTP session with retry strategy."""
        session = requests.Session()
        
        # Configure retry strategy
        retry_strategy = Retry(
            total=self.max_retries,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"],
            backoff_factor=1
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        session.headers.update({
            'User-Agent': 'Wayback-Crawler/1.0 (Research)',
            'Accept': 'application/json'
        })
        
        return session
    
    def validate_url(self, url: str) -> bool:
        """Validate URL format."""
        try:
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            
            parsed = urlparse(url)
            
            # Check for basic requirements
            if not (parsed.scheme and parsed.netloc):
                return False
            
            # Basic domain validation (must have at least one dot in domain)
            domain = parsed.netloc
            if '.' not in domain:
                return False
            
            # Check for valid characters in domain (basic check)
            if not all(c.isalnum() or c in '.-' for c in domain):
                return False
            
            # Must not start or end with dot or dash
            if domain.startswith('.') or domain.endswith('.') or domain.startswith('-') or domain.endswith('-'):
                return False
            
            return True
        except Exception:
            return False
    
    def get_available_snapshots(self, url: str) -> List[Dict[str, Any]]:
        """Get available snapshots for URL."""
        if not self.validate_url(url):
            raise WaybackAPIError(f"Invalid URL: {url}")
        
        # Normalize URL
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        api_url = "http://web.archive.org/cdx/search/cdx"
        params = {
            'url': url,
            'output': 'json',
            'fl': 'timestamp,original,statuscode,digest',
            'limit': 100
        }
        
        try:
            response = self.session.get(api_url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            if not data or len(data) < 2 or len(data) == 1:
                raise WaybackNoSnapshotsError(f"No snapshots for {url}")
            
            snapshots = []
            for row in data[1:]:  # Skip header
                if len(row) >= 4:
                    snapshot = {
                        'timestamp': row[0],
                        'url': row[1],
                        'status_code': row[2],
                        'digest': row[3]
                    }
                    snapshots.append(snapshot)
            
            return snapshots
            
        except requests.exceptions.Timeout:
            raise WaybackTimeoutError(f"Timeout for {url}")
        except requests.exceptions.RequestException as e:
            raise WaybackAPIError(f"Request failed: {e}")
    
    def get_snapshot_content(self, url: str, timestamp: str) -> Dict[str, Any]:
        """Get content of specific snapshot."""
        clean_url = url if url.startswith(('http://', 'https://')) else 'https://' + url
        formatted_timestamp = timestamp[:14] if len(timestamp) >= 14 else timestamp
        snapshot_url = f"http://web.archive.org/web/{formatted_timestamp}/{clean_url}"
        
        try:
            response = self.session.get(snapshot_url, timeout=self.timeout)
            response.raise_for_status()
            
            # Check for redirect to original (snapshot not available)
            if response.url == clean_url and response.history:
                raise WaybackNoSnapshotsError(f"Snapshot {formatted_timestamp} not available")
            
            return {
                'url': clean_url,
                'snapshot_url': snapshot_url,
                'timestamp': formatted_timestamp,
                'content': response.text,
                'status_code': response.status_code,
                'headers': dict(response.headers),
                'content_length': len(response.content),
                'final_url': response.url
            }
            
        except requests.exceptions.Timeout:
            raise WaybackTimeoutError(f"Timeout for snapshot {timestamp}")
        except requests.exceptions.RequestException as e:
            raise WaybackAPIError(f"Request failed: {e}")
    
    def close(self):
        """Close session."""
        if self.session:
            self.session.close()


# Data Classes
from dataclasses import dataclass, asdict

@dataclass
class CrawlResult:
    """Result of crawling a URL."""
    url: str
    success: bool
    snapshots_found: int
    snapshots_processed: int
    errors: List[str]
    processing_time: float
    output_file: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class CrawlerConfig:
    """Crawler configuration."""
    max_workers: int = 5
    timeout: int = 30
    max_retries: int = 3
    output_dir: str = "crawl_results"
    max_snapshots_per_url: int = 10
    delay_between_requests: float = 1.0


# Snapshot Processor
class SnapshotProcessor:
    """Process and analyze snapshots."""
    
    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        self.logger = logging.getLogger(__name__)
    
    def process_snapshot(self, snapshot: Dict[str, Any], url: str) -> Dict[str, Any]:
        """Process a single snapshot."""
        try:
            content_analysis = self._analyze_content(snapshot)
            parsing = self._simulate_parsing(snapshot)
            
            # Determine overall status based on parsing success and content
            status = 'success'
            errors = []
            
            # If parsing failed, mark as error
            if not parsing['success']:
                status = 'error'
                errors.extend(parsing['errors'])
            
            result = {
                'url': url,
                'snapshot': snapshot,
                'processing_timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'status': status,
                'content_analysis': content_analysis,
                'parsing': parsing,
                'errors': errors
            }
            return result
            
        except Exception as e:
            return {
                'url': url,
                'snapshot': snapshot,
                'processing_timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'status': 'error',
                'errors': [f"Processing failed: {str(e)}"],
                'content_analysis': {},
                'parsing': {}
            }
    
    def _analyze_content(self, snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze snapshot content."""
        content = snapshot.get('content', '')
        analysis = {
            'content_length': len(content),
            'title_extracted': False,
            'links_found': 0,
            'images_found': 0,
            'word_count': 0
        }
        
        if content:
            # Simple content analysis
            if '<title>' in content and '</title>' in content:
                analysis['title_extracted'] = True
            
            analysis['links_found'] = content.count('<a ') + content.count('<link ')
            analysis['images_found'] = content.count('<img ')
            
            # Word count
            import re
            words = re.findall(r'\b\w+\b', content)
            analysis['word_count'] = len(words)
        
        return analysis
    
    def _simulate_parsing(self, snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate parsing with potential anomalies."""
        import random
        
        parsing = {
            'success': True,
            'errors': [],
            'anomalies': [],
            'warnings': []
        }
        
        content = snapshot.get('content', '')
        if not content:
            parsing['errors'].append("Empty content")
            parsing['success'] = False
            return parsing
        
        # Simulate random anomalies for testing
        if random.random() < 0.1:  # 10% chance
            parsing['anomalies'].append("Unexpected HTML structure")
        
        if random.random() < 0.05:  # 5% chance
            parsing['errors'].append("Failed to parse malformed HTML")
            parsing['success'] = False
        
        if random.random() < 0.15:  # 15% chance
            parsing['warnings'].append("Content encoding unclear")
        
        return parsing
    
    def save_result(self, result: Dict[str, Any], filename: Optional[str] = None) -> str:
        """Save result to file."""
        import os
        from datetime import datetime
        
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            url_hash = abs(hash(result.get('url', 'unknown'))) % 10000
            filename = f"result_{timestamp}_{url_hash}.json"
        
        os.makedirs(self.output_dir, exist_ok=True)
        file_path = os.path.join(self.output_dir, filename)
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Saved result to {file_path}")
            return file_path
            
        except Exception as e:
            self.logger.error(f"Failed to save result: {e}")
            raise


# Main Crawler
class WaybackCrawler:
    """Main crawler orchestrator."""
    
    def __init__(self, config: Optional[CrawlerConfig] = None):
        self.config = config or CrawlerConfig()
        self.wayback_client = WaybackClient(
            timeout=self.config.timeout,
            max_retries=self.config.max_retries
        )
        self.processor = SnapshotProcessor(self.config.output_dir)
        self.logger = logging.getLogger(__name__)
        
        # Statistics
        self.stats = {
            'urls_processed': 0,
            'urls_succeeded': 0,
            'urls_failed': 0,
            'total_snapshots_found': 0,
            'total_snapshots_processed': 0,
            'total_errors': 0
        }
    
    def crawl_urls(self, urls: List[str]) -> List[CrawlResult]:
        """Crawl multiple URLs."""
        results = []
        
        for url in urls:
            result = self.crawl_single_url(url)
            results.append(result)
            
            if self.config.delay_between_requests > 0:
                time.sleep(self.config.delay_between_requests)
        
        return results
    
    def crawl_single_url(self, url: str) -> CrawlResult:
        """Crawl a single URL."""
        start_time = time.time()
        errors = []
        snapshots_processed = 0
        
        try:
            self.logger.info(f"Crawling {url}")
            
            # Validate URL
            if not self.wayback_client.validate_url(url):
                errors.append(f"Invalid URL format: {url}")
                return CrawlResult(
                    url=url, success=False, snapshots_found=0, snapshots_processed=0,
                    errors=errors, processing_time=time.time() - start_time
                )
            
            # Get snapshots
            try:
                snapshots = self.wayback_client.get_available_snapshots(url)
                self.stats['total_snapshots_found'] += len(snapshots)
            except WaybackNoSnapshotsError:
                errors.append(f"No snapshots available for {url}")
                return CrawlResult(
                    url=url, success=False, snapshots_found=0, snapshots_processed=0,
                    errors=errors, processing_time=time.time() - start_time
                )
            except (WaybackAPIError, WaybackTimeoutError) as e:
                errors.append(f"API error for {url}: {str(e)}")
                return CrawlResult(
                    url=url, success=False, snapshots_found=0, snapshots_processed=0,
                    errors=errors, processing_time=time.time() - start_time
                )
            
            # Store original count before limiting
            total_snapshots_found = len(snapshots)
            
            # Limit snapshots
            if len(snapshots) > self.config.max_snapshots_per_url:
                snapshots = snapshots[:self.config.max_snapshots_per_url]
            
            # Process snapshots
            snapshot_results = []
            for snapshot in snapshots:
                try:
                    # Get content
                    snapshot_content = self.wayback_client.get_snapshot_content(url, snapshot['timestamp'])
                    full_snapshot = {**snapshot, **snapshot_content}
                    
                    # Process
                    result = self.processor.process_snapshot(full_snapshot, url)
                    snapshot_results.append(result)
                    
                    snapshots_processed += 1
                    self.stats['total_snapshots_processed'] += 1
                    
                except (WaybackNoSnapshotsError, WaybackAPIError, WaybackTimeoutError) as e:
                    timestamp = snapshot.get('timestamp', 'unknown')
                    errors.append(f"Snapshot error: {timestamp} - {str(e)}")
                except Exception as e:
                    timestamp = snapshot.get('timestamp', 'unknown')
                    errors.append(f"Processing error: {timestamp} - {str(e)}")
            
            # Save results
            output_file = None
            if snapshot_results:
                metadata = {
                    'url': url,
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                    'total_snapshots': len(snapshots),
                    'processed_snapshots': snapshots_processed,
                    'all_errors': errors,
                    'statistics': {
                        'successful_snapshots': len([r for r in snapshot_results if r['status'] == 'success']),
                        'failed_snapshots': len([r for r in snapshot_results if r['status'] == 'error'])
                    }
                }
                
                final_result = {
                    'metadata': metadata,
                    'snapshots': snapshot_results
                }
                
                output_file = self.processor.save_result(final_result)
            
            # Update stats
            self.stats['urls_processed'] += 1
            if errors:
                self.stats['urls_failed'] += 1
                self.stats['total_errors'] += len(errors)
            else:
                self.stats['urls_succeeded'] += 1
            
            return CrawlResult(
                url=url,
                success=len(errors) == 0,
                snapshots_found=total_snapshots_found,
                snapshots_processed=snapshots_processed,
                errors=errors,
                processing_time=time.time() - start_time,
                output_file=output_file,
                metadata={
                    'total_anomalies': sum(len(s.get('parsing', {}).get('anomalies', [])) for s in snapshot_results),
                    'total_warnings': sum(len(s.get('parsing', {}).get('warnings', [])) for s in snapshot_results)
                }
            )
        
        except Exception as e:
            error_msg = f"Fatal error crawling {url}: {str(e)}"
            self.logger.error(error_msg)
            self.stats['urls_processed'] += 1
            self.stats['urls_failed'] += 1
            self.stats['total_errors'] += 1
            
            return CrawlResult(
                url=url, success=False, snapshots_found=0, snapshots_processed=0,
                errors=[error_msg], processing_time=time.time() - start_time
            )
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get crawling statistics."""
        return self.stats.copy()
    
    def close(self):
        """Clean up resources."""
        self.wayback_client.close()