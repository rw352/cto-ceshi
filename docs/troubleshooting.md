# Troubleshooting Guide

This guide covers common issues encountered when using the Wayback Machine Crawler and provides solutions.

## Common Issues

### No Snapshots Available

**Symptom**: `WaybackNoSnapshotsError: No snapshots available for <URL>`

**Solution**: 
- Verify the URL is correct and was active during the Wayback Machine's crawl period
- Check if the URL requires specific parameters or has changed
- Try different URL variations (with/without `www.`, `http://` vs `https://`)

```python
# Example: Try different URL formats
urls = [
    "https://example.com",
    "http://example.com", 
    "https://www.example.com",
    "example.com"
]
crawler.crawl_urls(urls)
```

### API Rate Limiting

**Symptom**: `WaybackAPIError: HTTP error: 429` (Too Many Requests)

**Solution**:
- Increase `delay_between_requests` in your config
- Reduce `max_workers` to decrease concurrent requests
- Implement exponential backoff

```python
config = CrawlerConfig(
    max_workers=2,  # Reduce concurrency
    delay_between_requests=2.0,  # Increase delay
    max_retries=5   # More retry attempts
)
```

### Timeout Errors

**Symptom**: `WaybackTimeoutError: Request timed out`

**Solution**:
- Increase `timeout` value in configuration
- Check network connectivity
- Try reducing the load by processing fewer URLs simultaneously

```python
config = CrawlerConfig(
    timeout=60,  # Increase timeout to 60 seconds
    max_workers=3  # Reduce concurrent workers
)
```

### Network and API Problems

**Symptoms**: Connection errors, DNS issues, API failures

**Solutions**:
1. Check internet connectivity:
   ```bash
   ping web.archive.org
   ```

2. Verify DNS resolution:
   ```bash
   nslookup web.archive.org
   ```

3. Test with curl:
   ```bash
   curl -I "http://web.archive.org/cdx/search/cdx?url=example.com&output=json"
   ```

### Performance Issues

**Symptoms**: Slow processing, high memory usage

**Solutions**:

1. **Optimize Configuration**:
   ```python
   config = CrawlerConfig(
       max_workers=4,  # Adjust based on your system
       max_snapshots_per_url=5,  # Limit snapshots per URL
       delay_between_requests=0.5  # Balance between speed and courtesy
   )
   ```

2. **Batch Processing**:
   ```python
   # Process URLs in smaller batches
   all_urls = [f"https://site{i}.com" for i in range(100)]
   batch_size = 10
   
   for i in range(0, len(all_urls), batch_size):
       batch = all_urls[i:i + batch_size]
       results = crawler.crawl_urls(batch)
   ```

## Running Pipeline Stages

### 1. Pre-flight Checks

Before running large crawling operations:

```python
# Test connectivity and API access
def preflight_check():
    client = WaybackClient(timeout=10)
    
    try:
        # Test with a known URL
        snapshots = client.get_available_snapshots("https://www.archive.org")
        print(f"API accessible. Test URL has {len(snapshots)} snapshots")
        return True
    except Exception as e:
        print(f"Preflight check failed: {e}")
        return False
    finally:
        client.close()

if preflight_check():
    print("Ready to start crawling")
else:
    print("Resolve issues before proceeding")
```

### 2. Incremental Crawling

For large datasets, process in stages:

```python
def incremental_crawl(urls, stage_size=50):
    """Crawl URLs in stages with recovery capability."""
    results = []
    
    for i in range(0, len(urls), stage_size):
        stage = urls[i:i + stage_size]
        print(f"Processing stage {i//stage_size + 1}: {len(stage)} URLs")
        
        try:
            stage_results = crawler.crawl_urls(stage)
            results.extend(stage_results)
            
            # Save stage results
            stage_file = f"stage_{i//stage_size + 1}_results.json"
            with open(stage_file, 'w') as f:
                import json
                json.dump([r.__dict__ for r in stage_results], f, indent=2)
            
            print(f"Stage {i//stage_size + 1} completed")
            
        except Exception as e:
            print(f"Stage {i//stage_size + 1} failed: {e}")
            # Save partial results and continue
            if 'stage_results' in locals():
                stage_file = f"stage_{i//stage_size + 1}_partial.json"
                with open(stage_file, 'w') as f:
                    json.dump([r.__dict__ for r in stage_results], f, indent=2)
    
    return results
```

### 3. Rerunning Failed URLs

After a partial failure, rerun only the failed URLs:

```python
def rerun_failed_urls(results, max_retries=3):
    """Rerun URLs that failed in the previous attempt."""
    failed_urls = [r.url for r in results if not r.success]
    
    if not failed_urls:
        print("No failed URLs to rerun")
        return []
    
    print(f"Rerunning {len(failed_urls)} failed URLs")
    
    # Create new crawler for fresh attempt
    new_crawler = WaybackCrawler(config)
    
    try:
        retry_results = new_crawler.crawl_urls(failed_urls)
        
        # Combine original successful results with retry results
        successful_results = [r for r in results if r.success]
        final_results = successful_results + retry_results
        
        return final_results
        
    finally:
        new_crawler.close()
```

## Getting Help

### Running Diagnostic Tests

```bash
# Run diagnostic tests
pytest tests/test_comprehensive.py::TestWaybackClient -v

# Test with sample data
pytest tests/test_comprehensive.py::TestWaybackCrawlerResilience -v
```

### Check System Resources

```python
import psutil
import platform

print(f"Python version: {platform.python_version()}")
print(f"Available memory: {psutil.virtual_memory().available / 1024 / 1024 / 1024:.2f} GB")
print(f"CPU count: {psutil.cpu_count()}")
```

### Create Minimal Reproduction

For bug reports, create a minimal test case:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Minimal reproduction script
def minimal_test():
    config = CrawlerConfig(max_workers=1, timeout=10)
    crawler = WaybackCrawler(config)
    
    try:
        # Test with a single problematic URL
        result = crawler.crawl_single_url("https://problematic-url.com")
        print(f"Result: {result.__dict__}")
    except Exception as e:
        print(f"Exception: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
    finally:
        crawler.close()

minimal_test()
```