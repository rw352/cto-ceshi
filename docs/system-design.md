# Wayback NBA Archive: System Design Document

## Table of Contents

1. [Overview](#overview)
2. [Requirements](#requirements)
3. [Architecture Overview](#architecture-overview)
4. [Module Responsibilities](#module-responsibilities)
5. [Data Flow](#data-flow)
6. [Data Schemas](#data-schemas)
7. [Technology Stack](#technology-stack)
8. [Operational Considerations](#operational-considerations)
9. [Extensibility](#extensibility)
10. [Future Work](#future-work)

---

## Overview

This system collects historical NBA game previews and recaps (~20 years of data) from ESPN archives via the Internet Archive's Wayback Machine. The goal is to build a comprehensive dataset of NBA game coverage for research, analysis, and archival purposes.

### Goals

- **Completeness**: Capture all available NBA preview/recap articles from ESPN archives (2003-2024)
- **Reliability**: Handle network failures, rate limits, and malformed data gracefully
- **Reproducibility**: Support incremental updates and re-crawling of specific date ranges
- **Accessibility**: Store data in portable, query-friendly formats

---

## Requirements

### Functional Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-1 | Query Wayback Machine CDX API for ESPN NBA article snapshots | High |
| FR-2 | Download and parse HTML content from archived pages | High |
| FR-3 | Extract structured data (title, date, teams, content) from articles | High |
| FR-4 | Clean and normalize extracted text | Medium |
| FR-5 | Store raw HTML and processed data persistently | High |
| FR-6 | Support incremental crawling (resume from checkpoint) | Medium |
| FR-7 | Generate crawl reports and statistics | Low |

### Non-Functional Requirements

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-1 | Respect Wayback Machine rate limits | ≤15 req/min |
| NFR-2 | Handle transient failures with exponential backoff | 3 retries |
| NFR-3 | Log all operations for debugging | Structured JSON logs |
| NFR-4 | Process 1 NBA season (~2,500 games × 2 articles) in <24 hours | ~5,000 articles/day |

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           ORCHESTRATION LAYER                                │
│                         (Scheduler / CLI Runner)                             │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              PIPELINE STAGES                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Snapshot   │──▶│   Crawler    │──▶│    Parser    │──▶│   Cleaner    │   │
│  │  Discovery   │  │   (Fetch)    │  │  (Extract)   │  │  (Normalize) │     │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────────────────────┘
          │                  │                  │                  │
          ▼                  ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            STORAGE LAYER                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  CDX Index   │  │   Raw HTML   │  │  SQLite DB   │  │   Parquet    │     │
│  │   (JSON)     │  │   (Files)    │  │  (Metadata)  │  │   (Export)   │     │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Module Responsibilities

### 1. Wayback API Client (`wayback_client.py`)

**Purpose**: Interface with the Internet Archive's CDX Server API to discover archived snapshots.

**Responsibilities**:
- Query CDX API for URL patterns matching ESPN NBA articles
- Parse CDX response format (timestamp, original URL, digest, status code)
- Filter snapshots by date range, HTTP status, and MIME type
- Handle pagination for large result sets

**Key Functions**:
```python
class WaybackClient:
    def search_cdx(self, url_pattern: str, from_date: str, to_date: str) -> List[Snapshot]
    def get_snapshot_url(self, timestamp: str, original_url: str) -> str
    def check_availability(self, url: str) -> Optional[Snapshot]
```

**ESPN URL Patterns**:
```
# Game previews (historical format)
espn.com/nba/preview?gameId=*
espn.go.com/nba/preview?gameId=*
espn.com/nba/preview/_/gameId/*

# Game recaps (historical format)  
espn.com/nba/recap?gameId=*
espn.go.com/nba/recap?gameId=*
espn.com/nba/recap/_/gameId/*

# Older box score pages with embedded content
espn.com/nba/boxscore?gameId=*
```

---

### 2. Snapshot Scheduler (`scheduler.py`)

**Purpose**: Plan and coordinate crawl jobs across date ranges and seasons.

**Responsibilities**:
- Generate crawl manifests for specific NBA seasons
- Track job state (pending, in-progress, completed, failed)
- Support checkpoint/resume functionality
- Prioritize snapshots (prefer closest-to-game-date captures)

**Key Functions**:
```python
class CrawlScheduler:
    def create_season_job(self, season: str) -> CrawlJob
    def get_pending_snapshots(self, job_id: str, batch_size: int) -> List[Snapshot]
    def mark_completed(self, snapshot_id: str, status: str) -> None
    def get_job_progress(self, job_id: str) -> JobProgress
```

**Season Date Ranges**:
```python
NBA_SEASONS = {
    "2003-04": ("2003-10-28", "2004-06-15"),
    "2004-05": ("2004-11-02", "2005-06-23"),
    # ... continues through current season
    "2023-24": ("2023-10-24", "2024-06-17"),
}
```

---

### 3. Crawler (`crawler.py`)

**Purpose**: Fetch archived HTML content from Wayback Machine.

**Responsibilities**:
- Download snapshots via Wayback's web archive URLs
- Implement rate limiting (token bucket algorithm)
- Handle retries with exponential backoff
- Cache raw HTML to local filesystem
- Detect and skip duplicate content (using digest)

**Key Functions**:
```python
class WaybackCrawler:
    def fetch_snapshot(self, snapshot: Snapshot) -> CrawlResult
    def fetch_batch(self, snapshots: List[Snapshot]) -> List[CrawlResult]
    
class RateLimiter:
    def acquire(self, tokens: int = 1) -> None
    def wait_time(self) -> float
```

**Rate Limiting Strategy**:
```
┌─────────────────────────────────────────────┐
│           Token Bucket Algorithm            │
├─────────────────────────────────────────────┤
│  Bucket Capacity: 15 tokens                 │
│  Refill Rate: 15 tokens/minute              │
│  Cost per Request: 1 token                  │
│  Burst Allowance: Up to 15 concurrent       │
└─────────────────────────────────────────────┘
```

---

### 4. Parser (`parser.py`)

**Purpose**: Extract structured data from raw HTML content.

**Responsibilities**:
- Parse HTML using BeautifulSoup
- Handle multiple ESPN page layouts (site evolved over 20 years)
- Extract article metadata (title, author, publish date)
- Extract game context (teams, game ID, score if available)
- Extract article body content

**Key Functions**:
```python
class ArticleParser:
    def parse(self, html: str, url: str) -> ParsedArticle
    def detect_layout_version(self, html: str) -> LayoutVersion
    
class LayoutHandler:
    def extract_title(self, soup: BeautifulSoup) -> Optional[str]
    def extract_body(self, soup: BeautifulSoup) -> Optional[str]
    def extract_metadata(self, soup: BeautifulSoup) -> Dict[str, Any]
```

**Layout Version Detection**:
```python
# ESPN layout evolution (approximate)
LAYOUT_VERSIONS = {
    "v1_classic": (2003, 2009),   # Table-based layouts
    "v2_redesign": (2009, 2014),  # First responsive design
    "v3_modern": (2014, 2018),    # React-based SPA
    "v4_current": (2018, 2024),   # Current design system
}
```

---

### 5. Cleaning Pipeline (`cleaner.py`)

**Purpose**: Normalize and clean extracted text content.

**Responsibilities**:
- Remove HTML artifacts and encoding issues
- Normalize whitespace and line breaks
- Strip navigation/footer boilerplate
- Detect and flag low-quality extractions
- Deduplicate content across snapshots

**Key Functions**:
```python
class TextCleaner:
    def clean(self, text: str) -> str
    def remove_boilerplate(self, text: str) -> str
    def normalize_whitespace(self, text: str) -> str
    def compute_quality_score(self, text: str) -> float

class Deduplicator:
    def compute_hash(self, content: str) -> str
    def is_duplicate(self, content: str) -> bool
```

**Quality Scoring Criteria**:
| Factor | Weight | Description |
|--------|--------|-------------|
| Length | 0.3 | Minimum 200 chars, optimal 500-3000 |
| Sentence structure | 0.2 | Contains proper sentences |
| NBA terms presence | 0.2 | Contains expected basketball vocabulary |
| Boilerplate ratio | 0.2 | Low percentage of navigation text |
| Encoding errors | 0.1 | No mojibake or broken characters |

---

### 6. Storage Layer (`storage.py`)

**Purpose**: Persist raw data, processed articles, and crawl metadata.

**Responsibilities**:
- Store raw HTML with content-addressable naming
- Manage SQLite database for structured metadata
- Export datasets to Parquet format
- Support querying by date, team, season

**Key Functions**:
```python
class StorageManager:
    def save_raw_html(self, snapshot_id: str, html: str) -> Path
    def save_article(self, article: Article) -> None
    def get_articles_by_season(self, season: str) -> List[Article]
    def export_to_parquet(self, output_path: Path) -> None

class Database:
    def init_schema(self) -> None
    def upsert_article(self, article: Article) -> None
    def query(self, sql: str, params: Dict) -> List[Row]
```

---

### 7. Orchestration (`orchestrator.py`)

**Purpose**: Coordinate end-to-end pipeline execution.

**Responsibilities**:
- Initialize and configure all modules
- Execute pipeline stages in sequence
- Handle errors and trigger retries
- Generate progress reports
- Support CLI interface

**Key Functions**:
```python
class PipelineOrchestrator:
    def run_full_pipeline(self, season: str) -> PipelineResult
    def run_stage(self, stage: Stage, inputs: List[Any]) -> StageResult
    def resume_from_checkpoint(self, job_id: str) -> PipelineResult

# CLI Interface
@click.command()
@click.option("--season", required=True)
@click.option("--resume/--no-resume", default=False)
def crawl(season: str, resume: bool) -> None:
    ...
```

---

## Data Flow

### Sequence Diagram: Full Pipeline Execution

```
┌─────────┐   ┌──────────┐   ┌─────────┐   ┌────────┐   ┌─────────┐   ┌─────────┐
│Orchestr.│   │ Wayback  │   │Scheduler│   │Crawler │   │ Parser  │   │ Storage │
└────┬────┘   └────┬─────┘   └────┬────┘   └───┬────┘   └────┬────┘   └────┬────┘
     │             │              │            │             │             │
     │ search_cdx()│              │            │             │             │
     │────────────>│              │            │             │             │
     │             │              │            │             │             │
     │ snapshots[] │              │            │             │             │
     │<────────────│              │            │             │             │
     │             │              │            │             │             │
     │ create_job(snapshots)      │            │             │             │
     │───────────────────────────>│            │             │             │
     │             │              │            │             │             │
     │             │   job_id     │            │             │             │
     │<───────────────────────────│            │             │             │
     │             │              │            │             │             │
     │ ╔═══════════╧══════════════╧════════════╧═════════════╧═════════════╗
     │ ║ LOOP: while pending snapshots                                     ║
     │ ╚═══════════╤══════════════╤════════════╤═════════════╤═════════════╝
     │             │              │            │             │             │
     │ get_pending_snapshots()    │            │             │             │
     │───────────────────────────>│            │             │             │
     │             │              │            │             │             │
     │             │  batch[]     │            │             │             │
     │<───────────────────────────│            │             │             │
     │             │              │            │             │             │
     │ fetch_batch(batch)         │            │             │             │
     │────────────────────────────────────────>│             │             │
     │             │              │            │             │             │
     │             │              │ html[]     │             │             │
     │<────────────────────────────────────────│             │             │
     │             │              │            │             │             │
     │             │              │            │             │             │
     │             │        save_raw_html(html)│             │             │
     │────────────────────────────────────────────────────────────────────>│
     │             │              │            │             │             │
     │ parse(html) │              │            │             │             │
     │───────────────────────────────────────────────────────>│             │
     │             │              │            │             │             │
     │             │              │            │  articles[] │             │
     │<───────────────────────────────────────────────────────│             │
     │             │              │            │             │             │
     │             │              │   save_article(article)  │             │
     │────────────────────────────────────────────────────────────────────>│
     │             │              │            │             │             │
     │ mark_completed()           │            │             │             │
     │───────────────────────────>│            │             │             │
     │             │              │            │             │             │
     │ ╚═══════════╧══════════════╧════════════╧═════════════╧═════════════╝
     │             │              │            │             │             │
```

### State Machine: Snapshot Processing

```
                    ┌───────────────┐
                    │   DISCOVERED  │
                    └───────┬───────┘
                            │
                            ▼
                    ┌───────────────┐
              ┌─────│    QUEUED     │─────┐
              │     └───────┬───────┘     │
              │             │             │
              │ (dedup)     │ (fetch)     │ (skip)
              ▼             ▼             ▼
      ┌───────────────┐ ┌───────────────┐ ┌───────────────┐
      │   DUPLICATE   │ │   FETCHING    │ │    SKIPPED    │
      └───────────────┘ └───────┬───────┘ └───────────────┘
                                │
                    ┌───────────┴───────────┐
                    │                       │
                    ▼ (success)             ▼ (failure)
            ┌───────────────┐       ┌───────────────┐
            │   FETCHED     │       │    RETRY      │──┐
            └───────┬───────┘       └───────────────┘  │
                    │                       ▲          │
                    │                       └──────────┘
                    ▼                       (max retries)
            ┌───────────────┐               │
            │    PARSED     │               ▼
            └───────┬───────┘       ┌───────────────┐
                    │               │    FAILED     │
                    ▼               └───────────────┘
            ┌───────────────┐
            │   COMPLETED   │
            └───────────────┘
```

---

## Data Schemas

### SQLite Schema

```sql
-- Crawl jobs table
CREATE TABLE crawl_jobs (
    id TEXT PRIMARY KEY,
    season TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status TEXT CHECK(status IN ('pending', 'running', 'completed', 'failed')),
    total_snapshots INTEGER,
    completed_snapshots INTEGER DEFAULT 0,
    failed_snapshots INTEGER DEFAULT 0
);

-- Snapshots table (CDX index entries)
CREATE TABLE snapshots (
    id TEXT PRIMARY KEY,
    job_id TEXT REFERENCES crawl_jobs(id),
    timestamp TEXT NOT NULL,
    original_url TEXT NOT NULL,
    wayback_url TEXT NOT NULL,
    digest TEXT,
    http_status INTEGER,
    mime_type TEXT,
    status TEXT DEFAULT 'queued',
    retry_count INTEGER DEFAULT 0,
    last_error TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Articles table (parsed content)
CREATE TABLE articles (
    id TEXT PRIMARY KEY,
    snapshot_id TEXT REFERENCES snapshots(id),
    game_id TEXT,
    article_type TEXT CHECK(article_type IN ('preview', 'recap', 'boxscore')),
    title TEXT,
    author TEXT,
    publish_date DATE,
    home_team TEXT,
    away_team TEXT,
    season TEXT,
    content_raw TEXT,
    content_clean TEXT,
    quality_score REAL,
    content_hash TEXT,
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for common queries
CREATE INDEX idx_articles_season ON articles(season);
CREATE INDEX idx_articles_game_id ON articles(game_id);
CREATE INDEX idx_articles_publish_date ON articles(publish_date);
CREATE INDEX idx_snapshots_status ON snapshots(status);
CREATE INDEX idx_snapshots_job_id ON snapshots(job_id);
```

### Parquet Export Schema

```python
PARQUET_SCHEMA = pa.schema([
    pa.field("article_id", pa.string()),
    pa.field("game_id", pa.string()),
    pa.field("article_type", pa.string()),
    pa.field("title", pa.string()),
    pa.field("author", pa.string()),
    pa.field("publish_date", pa.date32()),
    pa.field("home_team", pa.string()),
    pa.field("away_team", pa.string()),
    pa.field("season", pa.string()),
    pa.field("content", pa.string()),
    pa.field("quality_score", pa.float32()),
    pa.field("wayback_timestamp", pa.string()),
    pa.field("original_url", pa.string()),
])
```

### Data Models (Python)

```python
from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional
from enum import Enum

class ArticleType(Enum):
    PREVIEW = "preview"
    RECAP = "recap"
    BOXSCORE = "boxscore"

class SnapshotStatus(Enum):
    QUEUED = "queued"
    FETCHING = "fetching"
    FETCHED = "fetched"
    PARSED = "parsed"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    DUPLICATE = "duplicate"

@dataclass
class Snapshot:
    id: str
    timestamp: str
    original_url: str
    wayback_url: str
    digest: Optional[str]
    http_status: int
    mime_type: str
    status: SnapshotStatus

@dataclass
class Article:
    id: str
    snapshot_id: str
    game_id: Optional[str]
    article_type: ArticleType
    title: Optional[str]
    author: Optional[str]
    publish_date: Optional[date]
    home_team: Optional[str]
    away_team: Optional[str]
    season: str
    content_raw: str
    content_clean: str
    quality_score: float
    content_hash: str

@dataclass
class CrawlJob:
    id: str
    season: str
    created_at: datetime
    status: str
    total_snapshots: int
    completed_snapshots: int
    failed_snapshots: int
```

---

## Technology Stack

| Component | Technology | Rationale |
|-----------|------------|-----------|
| **Language** | Python 3.11+ | Rich ecosystem for web scraping, data processing |
| **HTTP Client** | `requests` + `urllib3` | Robust retry handling, connection pooling |
| **HTML Parsing** | `beautifulsoup4` + `lxml` | Fast parsing, CSS selector support |
| **Database** | SQLite | Zero-config, embedded, sufficient for single-machine |
| **Data Export** | `pyarrow` / Parquet | Columnar format, excellent compression |
| **CLI** | `click` | Declarative CLI framework |
| **Logging** | `structlog` | Structured JSON logging |
| **Configuration** | `pydantic-settings` | Typed configuration with validation |
| **Testing** | `pytest` + `responses` | Mocking HTTP requests |
| **Rate Limiting** | `ratelimit` / custom | Token bucket implementation |

### Dependency Graph

```
wayback-nba-archive/
├── pyproject.toml
├── src/
│   └── wayback_nba/
│       ├── __init__.py
│       ├── cli.py              # Click CLI entrypoint
│       ├── config.py           # Pydantic settings
│       ├── wayback_client.py   # CDX API client
│       ├── scheduler.py        # Job scheduling
│       ├── crawler.py          # HTTP fetching
│       ├── parser.py           # HTML parsing
│       ├── cleaner.py          # Text normalization
│       ├── storage.py          # SQLite + file storage
│       ├── orchestrator.py     # Pipeline coordination
│       └── models.py           # Data classes
├── tests/
├── data/
│   ├── raw/                    # Raw HTML files
│   ├── db/                     # SQLite database
│   └── export/                 # Parquet exports
└── logs/
```

---

## Operational Considerations

### Rate Limiting

The Wayback Machine imposes rate limits to ensure fair access. Our strategy:

```
┌─────────────────────────────────────────────────────────────────┐
│                    Rate Limiting Strategy                       │
├─────────────────────────────────────────────────────────────────┤
│  • Base rate: 15 requests/minute to web.archive.org            │
│  • CDX API: 5 requests/minute (more restrictive)               │
│  • Adaptive throttling: Back off on 429/503 responses          │
│  • Circuit breaker: Pause 5 min after 3 consecutive failures   │
└─────────────────────────────────────────────────────────────────┘
```

### Retry Policy

```python
RETRY_CONFIG = {
    "max_retries": 3,
    "base_delay": 1.0,        # seconds
    "max_delay": 60.0,        # seconds
    "exponential_base": 2,
    "jitter": True,
    "retry_on": [429, 500, 502, 503, 504],
}

# Example backoff sequence: 1s, 2s, 4s (with jitter)
```

### Logging Strategy

All modules emit structured logs in JSON format:

```json
{
  "timestamp": "2024-01-15T10:30:45.123Z",
  "level": "info",
  "module": "crawler",
  "event": "snapshot_fetched",
  "snapshot_id": "abc123",
  "original_url": "espn.com/nba/preview?gameId=400489123",
  "status_code": 200,
  "duration_ms": 1523,
  "retry_count": 0
}
```

Log levels:
- `DEBUG`: Detailed trace information
- `INFO`: Normal operation events
- `WARNING`: Recoverable issues (retries, missing fields)
- `ERROR`: Failures requiring attention

### Monitoring & Metrics

Key metrics to track:
| Metric | Description | Alert Threshold |
|--------|-------------|-----------------|
| `crawl_requests_total` | Total HTTP requests | - |
| `crawl_errors_total` | Failed requests by type | >10% error rate |
| `crawl_latency_seconds` | Request duration histogram | p99 > 30s |
| `parse_quality_score` | Article quality distribution | mean < 0.5 |
| `job_progress_percent` | Completion percentage | stalled > 1hr |

### Error Handling

```
┌─────────────────────────────────────────────────────────────────┐
│                    Error Classification                         │
├────────────────────┬────────────────────────────────────────────┤
│ Transient          │ • Network timeouts                         │
│ (Retry)            │ • 429 Too Many Requests                    │
│                    │ • 5xx Server Errors                        │
├────────────────────┼────────────────────────────────────────────┤
│ Permanent          │ • 404 Not Found (snapshot missing)         │
│ (Skip)             │ • 403 Forbidden (blocked content)          │
│                    │ • Malformed HTML (unparseable)             │
├────────────────────┼────────────────────────────────────────────┤
│ Critical           │ • Database connection lost                 │
│ (Halt)             │ • Disk space exhausted                     │
│                    │ • Configuration error                      │
└────────────────────┴────────────────────────────────────────────┘
```

### Storage Estimates

| Season | Games | Articles (est.) | Raw HTML | Cleaned Text | SQLite DB |
|--------|-------|-----------------|----------|--------------|-----------|
| 1 season | 1,230 | 2,460 | ~500 MB | ~50 MB | ~20 MB |
| 10 seasons | 12,300 | 24,600 | ~5 GB | ~500 MB | ~200 MB |
| 20 seasons | 24,600 | 49,200 | ~10 GB | ~1 GB | ~400 MB |

---

## Extensibility

### Adding New Seasons

The system supports easy extension to additional NBA seasons:

```python
# config.py
NBA_SEASONS = {
    # Add new season entry
    "2024-25": SeasonConfig(
        start_date="2024-10-22",
        end_date="2025-06-22",  # Estimated Finals end
        url_patterns=[
            "espn.com/nba/preview/_/gameId/*",
            "espn.com/nba/recap/_/gameId/*",
        ],
    ),
}
```

### Adding New Sources

The parser module uses a plugin architecture for different sources:

```python
# parser.py
class SourceParser(Protocol):
    def can_parse(self, url: str) -> bool: ...
    def parse(self, html: str, url: str) -> ParsedArticle: ...

# Extend for new sources
class YahooSportsParser(SourceParser):
    def can_parse(self, url: str) -> bool:
        return "sports.yahoo.com" in url
    
    def parse(self, html: str, url: str) -> ParsedArticle:
        # Yahoo-specific parsing logic
        ...

# Register in orchestrator
parsers = [ESPNParser(), YahooSportsParser()]
```

### Adding New Article Types

```python
# Extend ArticleType enum
class ArticleType(Enum):
    PREVIEW = "preview"
    RECAP = "recap"
    BOXSCORE = "boxscore"
    INJURY_REPORT = "injury_report"  # New type
    TRADE_ANALYSIS = "trade_analysis"  # New type
```

---

## Future Work

### Phase 2 Enhancements

| Feature | Description | Priority |
|---------|-------------|----------|
| **Parallel Crawling** | Multi-threaded fetching with shared rate limiter | High |
| **Distributed Mode** | Support for running across multiple machines | Medium |
| **Web Dashboard** | Real-time crawl progress visualization | Low |
| **Data Validation** | Cross-reference with NBA schedule API | Medium |

### Phase 3: ML Integration

| Feature | Description |
|---------|-------------|
| **Entity Extraction** | Extract player names, statistics mentions |
| **Sentiment Analysis** | Classify article tone (positive/negative coverage) |
| **Summarization** | Generate article summaries for quick browsing |
| **Embeddings** | Vector embeddings for semantic search |

### Backlog

- [ ] Support for other sports (NFL, MLB, NHL)
- [ ] Historical team name mapping (e.g., Seattle SuperSonics → OKC Thunder)
- [ ] Image archival from articles
- [ ] Social media link extraction
- [ ] API endpoint for querying archived data
- [ ] Automated quality reports per season

---

## Appendix A: ESPN URL Pattern Reference

```
# Historical URL formats observed in Wayback Machine

# 2003-2008 era
http://sports.espn.go.com/nba/preview?gameId=XXXXXXXXX
http://sports.espn.go.com/nba/recap?gameId=XXXXXXXXX
http://sports.espn.go.com/nba/boxscore?gameId=XXXXXXXXX

# 2008-2014 era  
http://espn.go.com/nba/preview?gameId=XXXXXXXXX
http://espn.go.com/nba/recap?gameId=XXXXXXXXX

# 2014-present
http://www.espn.com/nba/preview?gameId=XXXXXXXXX
http://www.espn.com/nba/preview/_/gameId/XXXXXXXXX
https://www.espn.com/nba/story/_/id/XXXXXXXXX

# Game ID format: typically 9-10 digit numeric identifier
```

## Appendix B: CDX API Reference

```bash
# CDX API endpoint
https://web.archive.org/cdx/search/cdx

# Key parameters
?url=espn.com/nba/preview*     # URL pattern (supports wildcards)
&matchType=prefix              # Match type: exact, prefix, host, domain
&from=20030101                 # Start date (YYYYMMDD)
&to=20240101                   # End date (YYYYMMDD)
&output=json                   # Response format: cdx, json
&fl=timestamp,original,digest,statuscode,mimetype  # Fields to return
&filter=statuscode:200         # Filter by field values
&collapse=digest               # Deduplicate by field
&limit=10000                   # Max results per request

# Example request
curl "https://web.archive.org/cdx/search/cdx?url=espn.com/nba/preview*&from=20031001&to=20040701&output=json&fl=timestamp,original,statuscode"
```

## Appendix C: Configuration Reference

```yaml
# config.yaml
wayback:
  cdx_api_url: "https://web.archive.org/cdx/search/cdx"
  web_archive_url: "https://web.archive.org/web"
  rate_limit_per_minute: 15
  cdx_rate_limit_per_minute: 5
  request_timeout_seconds: 30

crawler:
  max_retries: 3
  base_delay_seconds: 1.0
  max_delay_seconds: 60.0
  user_agent: "WaybackNBAArchive/1.0 (research project; contact@example.com)"

storage:
  database_path: "./data/db/wayback_nba.db"
  raw_html_dir: "./data/raw"
  export_dir: "./data/export"

logging:
  level: "INFO"
  format: "json"
  file: "./logs/wayback_nba.log"
```

---

*Document Version: 1.0*  
*Last Updated: 2024*  
*Authors: System Design Team*
