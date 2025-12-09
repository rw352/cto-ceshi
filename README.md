# Wayback Machine Crawler

A robust, production-ready crawler for the Internet Archive Wayback Machine with comprehensive error handling, resilience testing, and CI/CD integration.

## Features

- **Robust Error Handling**: Gracefully handles network failures, API timeouts, missing snapshots, and malformed responses
- **Comprehensive Testing**: Extensive test suite with mocking, resilience testing, and failure simulation
- **Production Ready**: Full CI/CD pipeline with linting, testing, and coverage reporting
- **Flexible Configuration**: Customizable timeouts, retries, concurrency, and error handling
- **Detailed Logging**: Comprehensive logging for debugging and monitoring
- **Statistics Tracking**: Built-in statistics for performance monitoring

## Installation

```bash
# Clone the repository
git clone https://github.com/your-org/wayback-crawler.git
cd wayback-crawler

# Install dependencies
pip install -r requirements.txt

# Install in development mode
pip install -e .
```

## Quick Start

```python
from src.wayback_crawler import WaybackCrawler, CrawlerConfig

# Configure the crawler
config = CrawlerConfig(
    max_workers=5,
    timeout=30,
    max_retries=3,
    output_dir="crawl_results",
    max_snapshots_per_url=10,
    delay_between_requests=1.0
)

# Create and run crawler
crawler = WaybackCrawler(config)
results = crawler.crawl_urls([
    "https://example.com",
    "https://another-site.org"
])

# Print results
for result in results:
    print(f"URL: {result.url}")
    print(f"Success: {result.success}")
    print(f"Snapshots found: {result.snapshots_found}")
    print(f"Processing time: {result.processing_time:.2f}s")
    if result.errors:
        print(f"Errors: {result.errors}")

crawler.close()
```

## Documentation

- [Usage Guide](docs/usage.md) - Detailed usage instructions and examples
- [Architecture Overview](docs/architecture.md) - Technical architecture and design decisions
- [Troubleshooting Guide](docs/troubleshooting.md) - Common issues and solutions

## Testing

The project includes comprehensive testing covering all failure scenarios:

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src/wayback_crawler --cov-report=html

# Run specific test categories
pytest tests/test_comprehensive.py::TestWaybackClient -v                    # API client tests
pytest tests/test_comprehensive.py::TestWaybackCrawler -v                  # End-to-end tests  
pytest tests/test_comprehensive.py::TestWaybackCrawlerResilience -v        # Resilience tests
pytest tests/test_comprehensive.py::TestSnapshotProcessor -v               # Snapshot processing tests

# Run resilience tests (simulate failures)
pytest tests/test_comprehensive.py::TestWaybackCrawlerResilience -v --tb=short
```

### Test Categories

1. **Unit Tests**: API client functionality with mocked responses
2. **Integration Tests**: End-to-end crawling with mock data
3. **Resilience Tests**: Simulated failures, network issues, and recovery
4. **Snapshot Processing Tests**: Content processing and anomaly handling

## CI/CD Pipeline

The project includes a comprehensive CI/CD pipeline with multiple stages:

### GitHub Actions Workflow

- **Linting**: Code quality checks (flake8, black, mypy)
- **Testing**: Multi-version Python testing (3.8-3.10)
- **Coverage**: Code coverage reporting
- **Resilience Testing**: Dedicated resilience test suite

### Running Locally

```bash
# Run linting
flake8 src tests
black --check src tests
mypy src

# Run all tests
pytest tests/

# Run with coverage
pytest tests/ --cov=src/wayback_crawler
```

## Configuration

### CrawlerConfig Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `max_workers` | int | 5 | Maximum number of concurrent workers |
| `timeout` | int | 30 | Request timeout in seconds |
| `max_retries` | int | 3 | Maximum retry attempts |
| `output_dir` | str | "crawl_results" | Directory for output files |
| `max_snapshots_per_url` | int | 10 | Maximum snapshots to process per URL |
| `delay_between_requests` | float | 1.0 | Delay between requests in seconds |

## Error Handling

The crawler handles various error scenarios:

- **Network Failures**: Connection timeouts, DNS resolution failures
- **API Errors**: HTTP 4xx/5xx responses, rate limiting (429)
- **Missing Snapshots**: URLs with no available snapshots
- **Malformed Responses**: Invalid JSON, truncated responses
- **Parsing Anomalies**: Content processing errors, unexpected formats

## Troubleshooting

For common issues and solutions, see the [Troubleshooting Guide](docs/troubleshooting.md).

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Setup

```bash
# Install development dependencies
pip install -r requirements.txt
pip install -e .

# Run tests before committing
pytest tests/ -v
flake8 src tests
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.