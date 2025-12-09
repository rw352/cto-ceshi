# Content Pipeline: Crawler and Parser for ESPN Wayback Content

A robust Python package for downloading and parsing ESPN sports content from Wayback Machine URLs. Features resilient HTML parsing with fallback selectors, intelligent caching, throttling, and comprehensive error handling.

## Features

- **Web Crawler**: Downloads HTML content with caching, retry logic, and rate limiting
- **ESPN Parser**: Extracts structured data using BeautifulSoup with multiple fallback selectors
- **Command-line Interface**: Easy-to-use CLI for processing metadata files
- **Resume Capability**: Can resume from last processed snapshot
- **Error Handling**: Robust error handling and logging
- **Cache Management**: Intelligent caching system with statistics

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

### 1. Create Sample Metadata
```bash
python -m src.content_pipeline.orchestrator sample --output sample_metadata.json
```

### 2. Process Metadata File
```bash
python -m src.content_pipeline.orchestrator process sample_metadata.json
```

### 3. Process Single URL
```bash
python -m src.content_pipeline.orchestrator url https://www.espn.com/nba/story/_/id/123456/game-recap
```

### 4. Run Demo
```bash
python demo.py
```

## Command Line Usage

### Main Commands

#### `process` - Process metadata file
```bash
python -m src.content_pipeline.orchestrator process <metadata_file> [options]

Options:
  --output, -o          Output JSON file (default: parsed_results.json)
  --cache-dir, -c       Cache directory (default: cache)
  --delay, -d           Delay between requests in seconds (default: 1.0)
  --force-refresh, -f    Skip cache and re-download all content
```

#### `url` - Process single URL
```bash
python -m src.content_pipeline.orchestrator url <url> [options]

Options:
  --output, -o          Output JSON file (default: parsed_results.json)
  --cache-dir, -c       Cache directory (default: cache)
  --delay, -d           Delay between requests in seconds (default: 1.0)
  --force-refresh, -f    Skip cache and re-download content
```

#### `sample` - Create sample metadata
```bash
python -m src.content_pipeline.orchestrator sample [options]

Options:
  --output, -o          Output file (default: sample_metadata.json)
```

#### `cache` - Cache management
```bash
# Show cache statistics
python -m src.content_pipeline.orchestrator cache stats [--cache-dir DIR]

# Clear cache
python -m src.content_pipeline.orchestrator cache clear [--cache-dir DIR]
```

## Metadata Format

The system expects metadata in JSON format with the following structure:

```json
[
  {
    "url": "https://www.espn.com/nba/story/_/id/1234567/game-recap",
    "timestamp": "2023-12-01T20:00:00Z",
    "title": "Game Recap: Lakers vs Celtics"
  },
  {
    "url": "https://www.espn.com/nba/story/_/id/7654321/another-game",
    "timestamp": "2023-12-02T19:30:00Z",
    "title": "Another Game Story"
  }
]
```

## Output Format

The parser outputs structured JSON with the following fields:

```json
{
  "url": "https://www.espn.com/nba/story/_/id/1234567/game-recap",
  "parsed_at": "2023-12-15T10:30:00.123456",
  "title": "Lakers Defeat Celtics 120-115 in Thrilling Overtime Battle",
  "date": "2023-12-15T23:30:00Z",
  "teams": ["Boston Celtics", "Los Angeles Lakers"],
  "content": "Full article content text...",
  "key_paragraphs": [
    "The Los Angeles Lakers secured a dramatic 120-115 overtime victory...",
    "The game was a back-and-forth affair from start to finish...",
    "Key moments in the fourth quarter included a game-tying three-pointer..."
  ],
  "metadata": {
    "description": "Game recap and highlights",
    "author": "ESPN Staff",
    "keywords": "NBA, Lakers, Celtics, basketball",
    "category": "NBA"
  }
}
```

## Architecture

### WebCrawler Class
- Downloads HTML content with retry logic
- Implements intelligent caching with hash-based file names
- Supports rate limiting with configurable delays
- Tracks processed URLs for resume capability
- Provides cache statistics and management

### ESPNParser Class
- Uses BeautifulSoup for HTML parsing
- Implements primary and fallback CSS selectors
- Extracts: title, date, teams, content, key paragraphs
- Resilient to ESPN layout changes
- Normalizes dates and cleans team names

### ContentPipelineOrchestrator Class
- Coordinates crawler and parser
- Provides command-line interface
- Handles batch processing of metadata files
- Manages cache and output

## Error Handling

The system includes comprehensive error handling:

- **Network Errors**: Automatic retry with exponential backoff
- **Parsing Errors**: Fallback selectors and graceful degradation
- **Cache Errors**: Warning logs and continue processing
- **Invalid URLs**: Skip with warning message

## Caching Strategy

- **Hash-based**: URLs are hashed for unique cache file names
- **Persistent**: Cache persists across sessions
- **Trackable**: JSON file tracks processed URLs
- **Configurable**: Cache directory and behavior can be customized

## Demo

Run the demo to see the system in action:

```bash
python demo.py
```

The demo will:
1. Show parser functionality with mock ESPN HTML
2. Demonstrate crawler caching
3. Create sample metadata
4. Run full pipeline processing
5. Generate sample output files

## Dependencies

- `requests>=2.31.0` - HTTP client with retry logic
- `beautifulsoup4>=4.12.0` - HTML parsing
- `lxml>=4.9.0` - XML/HTML parser
- `click>=8.1.0` - Command-line interface (optional)
- `python-dateutil>=2.8.0` - Date parsing

## Configuration

### Environment Variables
- `CONTENT_PIPELINE_CACHE_DIR` - Default cache directory
- `CONTENT_PIPELINE_DELAY` - Default delay between requests
- `CONTENT_PIPELINE_LOG_LEVEL` - Logging level

### Default Settings
- Cache directory: `cache/`
- Request delay: `1.0` seconds
- Retry attempts: `3`
- Timeout: `30` seconds
- User-Agent: Chrome browser string

## Performance

- **Throttling**: Configurable delays prevent rate limiting
- **Caching**: Avoids re-downloading processed content
- **Batch Processing**: Efficient handling of multiple URLs
- **Resume**: Can continue from last processed snapshot

## Extending

### Adding New Selectors
```python
# Add to ESPNParser.__init__
self.primary_selectors['new_field'] = ['.new-selector', '.fallback-selector']
```

### Custom Parsers
```python
from src.content_pipeline.parser import ESPNParser

class CustomParser(ESPNParser):
    def _extract_custom_field(self, soup):
        # Custom extraction logic
        return custom_value
```

## Troubleshooting

### Common Issues

1. **Empty Results**: Check if selectors match current ESPN layout
2. **Rate Limiting**: Increase delay between requests
3. **Cache Issues**: Clear cache with `cache clear` command
4. **Parsing Errors**: Enable debug logging for detailed info

### Logging
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## License

This project is licensed under the MIT License.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## Support

For issues and questions:
- Check the demo script for usage examples
- Review the command-line help: `python -m src.content_pipeline.orchestrator --help`
- Enable debug logging for detailed troubleshooting
