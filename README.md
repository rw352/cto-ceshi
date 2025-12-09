# Wayback NBA Archive

A data collection system for archiving historical NBA game previews and recaps from ESPN via the Internet Archive's Wayback Machine.

## Overview

This project systematically collects ~20 years of NBA game coverage (previews, recaps, and box score commentary) from ESPN's archived pages. The data can be used for sports journalism research, historical analysis, NLP training datasets, or archival purposes.

## Documentation

- **[System Design Document](docs/system-design.md)** - Comprehensive architecture and design documentation covering:
  - End-to-end data flow
  - Module responsibilities
  - Data schemas (SQLite, Parquet)
  - Technology stack decisions
  - Operational considerations
  - Extensibility patterns

## Features

- 🕸️ **Wayback Machine Integration** - Query CDX API to discover archived ESPN snapshots
- 📅 **Season-based Scheduling** - Organize crawls by NBA season with checkpoint/resume
- 🔄 **Robust Crawling** - Rate limiting, exponential backoff, and retry handling
- 📝 **Multi-layout Parsing** - Handle ESPN's evolving page designs (2003-present)
- 🧹 **Text Cleaning Pipeline** - Normalize and deduplicate extracted content
- 💾 **Flexible Storage** - SQLite for metadata, Parquet for analysis exports

## Quick Start

```bash
# Install dependencies
pip install -e .

# Run a crawl for a specific season
wayback-nba crawl --season 2023-24

# Resume an interrupted crawl
wayback-nba crawl --season 2023-24 --resume

# Export data to Parquet
wayback-nba export --season 2023-24 --output ./exports/
```

## Project Structure

```
wayback-nba-archive/
├── docs/
│   └── system-design.md    # Architecture documentation
├── src/
│   └── wayback_nba/        # Main package
│       ├── cli.py          # Command-line interface
│       ├── wayback_client.py
│       ├── scheduler.py
│       ├── crawler.py
│       ├── parser.py
│       ├── cleaner.py
│       ├── storage.py
│       └── orchestrator.py
├── tests/                  # Test suite
├── data/
│   ├── raw/               # Cached HTML files
│   ├── db/                # SQLite database
│   └── export/            # Parquet exports
└── logs/                  # Application logs
```

## Technology Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.11+ |
| HTTP Client | requests |
| HTML Parsing | BeautifulSoup4 + lxml |
| Database | SQLite |
| Data Export | PyArrow / Parquet |
| CLI | Click |
| Logging | structlog |

## Data Coverage

| Seasons | Games | Articles (est.) | Storage |
|---------|-------|-----------------|---------|
| 2003-2024 | ~24,600 | ~49,200 | ~10 GB raw |

## Rate Limits

The system respects Wayback Machine's rate limits:
- Web archive: 15 requests/minute
- CDX API: 5 requests/minute
- Automatic backoff on 429/503 responses

## License

[MIT License](LICENSE)

## Contributing

Contributions welcome! Please read the [system design document](docs/system-design.md) to understand the architecture before submitting PRs.
