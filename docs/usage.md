# Usage Guide

This guide provides detailed usage instructions for the Wayback Machine Crawler, including examples and best practices.

## Basic Usage

### Simple Crawl

```python
from src.wayback_crawler import WaybackCrawler, CrawlerConfig

# Create default configuration
config = CrawlerConfig()
crawler = WaybackCrawler(config)

# Crawl a single URL
results = crawler.crawl_urls(["https://example.com"])

for result in results:
    print(f"URL: {result.url}")
    print(f"Success: {result.success}")
    print(f"Snapshots found: {result.snapshots_found}")

crawler.close()
```

### Multiple URLs

```python
urls = [
    "https://example.com",
    "https://python.org",
    "https://github.com"
]

results = crawler.crawl_urls(urls)

# Process results
for result in results:
    if result.success:
        print(f"✅ {result.url}: {result.snapshots_processed} snapshots processed")
    else:
        print(f"❌ {result.url}: {len(result.errors)} errors")
        for error in result.errors:
            print(f"   Error: {error}")
```

## Configuration Options

### Timeout and Retry Configuration

```python
config = CrawlerConfig(
    timeout=60,          # 60 second timeout per request
    max_retries=5,       # Retry failed requests 5 times
    delay_between_requests=2.0  # Wait 2 seconds between requests
)

crawler = WaybackCrawler(config)
```

### Concurrency Control

```python
# For high-performance crawling (beware of rate limits)
config = CrawlerConfig(
    max_workers=10,      # 10 concurrent workers
    delay_between_requests=0.5  # Minimal delay
)

# For respectful crawling
config = CrawlerConfig(
    max_workers=2,       # 2 concurrent workers
    delay_between_requests=2.0  # 2-second delay
)

crawler = WaybackCrawler(config)
```

### Output Customization

```python
import os
from pathlib import Path

# Custom output directory
output_dir = Path("my_crawl_results")
output_dir.mkdir(exist_ok=True)

config = CrawlerConfig(
    output_dir=str(output_dir),
    max_snapshots_per_url=20  # Process up to 20 snapshots per URL
)

crawler = WaybackCrawler(config)
results = crawler.crawl_urls(urls)

# Check output files
for result in results:
    if result.output_file:
        file_path = Path(result.output_file)
        if file_path.exists():
            file_size = file_path.stat().st_size
            print(f"Result saved: {file_path} ({file_size} bytes)")
```

## Advanced Examples

### Incremental Crawling for Large Datasets

```python
def crawl_large_dataset(urls, batch_size=50):
    """Crawl large datasets in manageable batches."""
    config = CrawlerConfig(
        max_workers=3,
        delay_between_requests=1.0,
        output_dir="incremental_results"
    )
    
    crawler = WaybackCrawler(config)
    all_results = []
    
    for i in range(0, len(urls), batch_size):
        batch = urls[i:i + batch_size]
        batch_num = i // batch_size + 1
        total_batches = (len(urls) + batch_size - 1) // batch_size
        
        print(f"Processing batch {batch_num}/{total_batches} ({len(batch)} URLs)")
        
        try:
            batch_results = crawler.crawl_urls(batch)
            all_results.extend(batch_results)
            
            # Save batch results immediately
            batch_file = f"batch_{batch_num:03d}_results.json"
            with open(batch_file, 'w') as f:
                import json
                json.dump([r.__dict__ for r in batch_results], f, indent=2)
            
            print(f"Batch {batch_num} completed: {len([r for r in batch_results if r.success])}/{len(batch_results)} successful")
            
        except KeyboardInterrupt:
            print(f"Interrupted during batch {batch_num}")
            break
        except Exception as e:
            print(f"Batch {batch_num} failed: {e}")
            # Save partial results and continue
            if 'batch_results' in locals():
                partial_file = f"batch_{batch_num:03d}_partial.json"
                with open(partial_file, 'w') as f:
                    json.dump([r.__dict__ for r in batch_results], f, indent=2)
    
    crawler.close()
    return all_results
```

### Error Handling Examples

```python
def crawl_with_error_handling(crawler, urls):
    """Crawl URLs with comprehensive error handling."""
    results = crawler.crawl_urls(urls)
    
    successful = []
    failed = []
    
    for result in results:
        if result.success:
            successful.append(result)
        else:
            failed.append(result)
            # Analyze failure types
            for error in result.errors:
                if "No snapshots available" in error:
                    print(f"No snapshots for {result.url}")
                elif "Timeout" in error:
                    print(f"Timeout for {result.url}")
                elif "API error" in error:
                    print(f"API issue for {result.url}")
    
    print(f"Successfully processed: {len(successful)}")
    print(f"Failed to process: {len(failed)}")
    
    return successful, failed
```

### Monitoring and Statistics

```python
def crawl_with_monitoring(crawler, urls, progress_interval=10):
    """Crawl with real-time monitoring."""
    print(f"Starting crawl of {len(urls)} URLs")
    print("Progress updates every {} URLs".format(progress_interval))
    
    results = []
    processed = 0
    
    for result in crawler.crawl_urls(urls):
        results.append(result)
        processed += 1
        
        if processed % progress_interval == 0:
            # Get current statistics
            stats = crawler.get_statistics()
            success_rate = (stats['urls_succeeded'] / max(stats['urls_processed'], 1)) * 100
            
            print(f"Progress: {processed}/{len(urls)} URLs")
            print(f"  Success rate: {success_rate:.1f}%")
            print(f"  Total snapshots: {stats['total_snapshots_processed']}")
            print(f"  Total errors: {stats['total_errors']}")
    
    # Final statistics
    final_stats = crawler.get_statistics()
    print(f"\nFinal Results:")
    print(f"  Total URLs processed: {final_stats['urls_processed']}")
    print(f"  Successful: {final_stats['urls_succeeded']}")
    print(f"  Failed: {final_stats['urls_failed']}")
    print(f"  Total snapshots processed: {final_stats['total_snapshots_processed']}")
    
    return results
```

## Best Practices

### 1. Rate Limiting

Always respect the Wayback Machine's rate limits:

```python
config = CrawlerConfig(
    max_workers=2,                    # Conservative concurrency
    delay_between_requests=2.0,       # 2-second delay between requests
    timeout=30                        # Reasonable timeout
)

crawler = WaybackCrawler(config)
```

### 2. Resource Management

Always close resources when done:

```python
try:
    crawler = WaybackCrawler(config)
    results = crawler.crawl_urls(urls)
    # Process results
finally:
    crawler.close()  # Always close
```

### 3. Batch Processing

For large datasets, use batch processing with restart capability:

```python
def robust_batch_crawl(urls, batch_size=25):
    """Robust batch crawling with restart capability."""
    config = CrawlerConfig(
        max_workers=2,
        delay_between_requests=1.0
    )
    
    completed_urls = set()  # Track completed URLs
    remaining_urls = [url for url in urls if url not in completed_urls]
    
    print(f"Processing {len(remaining_urls)} remaining URLs")
    
    for i in range(0, len(remaining_urls), batch_size):
        batch = remaining_urls[i:i + batch_size]
        
        try:
            crawler = WaybackCrawler(config)
            results = crawler.crawl_urls(batch)
            
            # Mark completed URLs
            for result in results:
                if result.success:
                    completed_urls.add(result.url)
            
            crawler.close()
            
        except KeyboardInterrupt:
            print("Crawl interrupted by user")
            if 'crawler' in locals():
                crawler.close()
            break
        except Exception as e:
            print(f"Batch failed: {e}")
            if 'crawler' in locals():
                crawler.close()
            continue
```

These examples demonstrate the flexibility and robustness of the Wayback Machine Crawler. Adjust the configurations and approaches based on your specific use case and requirements.