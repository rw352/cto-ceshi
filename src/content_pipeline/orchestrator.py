import json
import logging
import argparse
from pathlib import Path
from typing import Dict, List, Any

from .crawler import WebCrawler, load_metadata_from_file
from .parser import ESPNParser

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ContentPipelineOrchestrator:
    def __init__(
        self,
        cache_dir: str = "cache",
        delay_seconds: float = 1.0,
        output_file: str = "parsed_results.json"
    ):
        self.cache_dir = cache_dir
        self.delay_seconds = delay_seconds
        self.output_file = output_file
        
        self.crawler = WebCrawler(
            cache_dir=cache_dir,
            delay_seconds=delay_seconds
        )
        self.parser = ESPNParser()

    def process_metadata_file(self, metadata_file: str, force_refresh: bool = False):
        """
        Process a metadata file containing Wayback URLs.
        
        Args:
            metadata_file: Path to JSON metadata file
            force_refresh: Skip cache and re-download
        """
        logger.info(f"Loading metadata from {metadata_file}")
        
        # Load metadata
        metadata_list = load_metadata_from_file(metadata_file)
        if not metadata_list:
            logger.error("No metadata loaded")
            return
        
        logger.info(f"Loaded {len(metadata_list)} metadata entries")
        
        # Download HTML content
        logger.info("Starting HTML download...")
        html_contents = self.crawler.download_metadata_batch(
            metadata_list, 
            force_refresh=force_refresh
        )
        
        successful_downloads = sum(1 for html in html_contents.values() if html is not None)
        logger.info(f"Successfully downloaded {successful_downloads}/{len(metadata_list)} pages")
        
        # Parse HTML content
        logger.info("Starting HTML parsing...")
        parsed_results = self.parser.parse_multiple(html_contents)
        
        successful_parses = sum(1 for result in parsed_results if 'error' not in result)
        logger.info(f"Successfully parsed {successful_parses}/{len(parsed_results)} pages")
        
        # Save results
        self.parser.save_results(parsed_results, self.output_file)
        
        # Show cache statistics
        cache_stats = self.crawler.get_cache_stats()
        logger.info(f"Cache statistics: {cache_stats}")
        
        return parsed_results

    def process_single_url(self, url: str, force_refresh: bool = False):
        """
        Process a single URL.
        
        Args:
            url: URL to process
            force_refresh: Skip cache and re-download
        """
        logger.info(f"Processing single URL: {url}")
        
        # Download HTML content
        html_content = self.crawler.download_url(url, force_refresh=force_refresh)
        if not html_content:
            logger.error("Failed to download HTML content")
            return None
        
        # Parse HTML content
        result = self.parser.parse_html(html_content, url)
        
        # Save result
        results = [result]
        self.parser.save_results(results, self.output_file)
        
        return result

    def create_sample_metadata(self, output_file: str = "sample_metadata.json"):
        """Create a sample metadata file for testing."""
        sample_metadata = [
            {
                "url": "https://www.espn.com/nba/story/_/id/1234567/sample-game-recap",
                "timestamp": "2023-12-01T20:00:00Z",
                "title": "Sample Game Recap"
            },
            {
                "url": "https://www.espn.com/nba/story/_/id/7654321/another-game-story",
                "timestamp": "2023-12-02T19:30:00Z",
                "title": "Another Game Story"
            }
        ]
        
        with open(output_file, 'w') as f:
            json.dump(sample_metadata, f, indent=2)
        
        logger.info(f"Created sample metadata file: {output_file}")

def main():
    parser = argparse.ArgumentParser(
        description="Content Pipeline: Crawl and parse ESPN content from Wayback URLs"
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Process metadata file command
    metadata_parser = subparsers.add_parser(
        'process', 
        help='Process metadata file containing Wayback URLs'
    )
    metadata_parser.add_argument(
        'metadata_file',
        help='Path to JSON metadata file'
    )
    metadata_parser.add_argument(
        '--output', '-o',
        default='parsed_results.json',
        help='Output JSON file (default: parsed_results.json)'
    )
    metadata_parser.add_argument(
        '--cache-dir', '-c',
        default='cache',
        help='Cache directory (default: cache)'
    )
    metadata_parser.add_argument(
        '--delay', '-d',
        type=float,
        default=1.0,
        help='Delay between requests in seconds (default: 1.0)'
    )
    metadata_parser.add_argument(
        '--force-refresh', '-f',
        action='store_true',
        help='Skip cache and re-download all content'
    )
    
    # Process single URL command
    url_parser = subparsers.add_parser(
        'url',
        help='Process a single URL'
    )
    url_parser.add_argument(
        'url',
        help='URL to process'
    )
    url_parser.add_argument(
        '--output', '-o',
        default='parsed_results.json',
        help='Output JSON file (default: parsed_results.json)'
    )
    url_parser.add_argument(
        '--cache-dir', '-c',
        default='cache',
        help='Cache directory (default: cache)'
    )
    url_parser.add_argument(
        '--delay', '-d',
        type=float,
        default=1.0,
        help='Delay between requests in seconds (default: 1.0)'
    )
    url_parser.add_argument(
        '--force-refresh', '-f',
        action='store_true',
        help='Skip cache and re-download content'
    )
    
    # Create sample metadata command
    sample_parser = subparsers.add_parser(
        'sample',
        help='Create sample metadata file'
    )
    sample_parser.add_argument(
        '--output', '-o',
        default='sample_metadata.json',
        help='Output file (default: sample_metadata.json)'
    )
    
    # Cache management command
    cache_parser = subparsers.add_parser(
        'cache',
        help='Cache management'
    )
    cache_subparsers = cache_parser.add_subparsers(dest='cache_command')
    
    cache_stats_parser = cache_subparsers.add_parser(
        'stats',
        help='Show cache statistics'
    )
    cache_stats_parser.add_argument(
        '--cache-dir', '-c',
        default='cache',
        help='Cache directory (default: cache)'
    )
    
    cache_clear_parser = cache_subparsers.add_parser(
        'clear',
        help='Clear cache'
    )
    cache_clear_parser.add_argument(
        '--cache-dir', '-c',
        default='cache',
        help='Cache directory (default: cache)'
    )
    
    args = parser.parse_args()
    
    if args.command == 'process':
        orchestrator = ContentPipelineOrchestrator(
            cache_dir=args.cache_dir,
            delay_seconds=args.delay,
            output_file=args.output
        )
        orchestrator.process_metadata_file(args.metadata_file, args.force_refresh)
    
    elif args.command == 'url':
        orchestrator = ContentPipelineOrchestrator(
            cache_dir=args.cache_dir,
            delay_seconds=args.delay,
            output_file=args.output
        )
        orchestrator.process_single_url(args.url, args.force_refresh)
    
    elif args.command == 'sample':
        orchestrator = ContentPipelineOrchestrator()
        orchestrator.create_sample_metadata(args.output)
    
    elif args.command == 'cache':
        if args.cache_command == 'stats':
            crawler = WebCrawler(cache_dir=args.cache_dir)
            stats = crawler.get_cache_stats()
            print(json.dumps(stats, indent=2))
        
        elif args.cache_command == 'clear':
            crawler = WebCrawler(cache_dir=args.cache_dir)
            crawler.clear_cache()
            print("Cache cleared")
    
    else:
        parser.print_help()

if __name__ == '__main__':
    main()
