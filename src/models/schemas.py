"""Data models and schemas for sports content processing."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class ContentType(Enum):
    """Types of content we process."""
    PREVIEW = "preview"
    RECAP = "recap"
    ANALYSIS = "analysis"


class GameType(Enum):
    """Types of games."""
    REGULAR = "regular"
    PLAYOFF = "playoff"
    PRESEASON = "preseason"
    ALL_STAR = "all_star"


@dataclass
class Team:
    """Team information."""
    id: str
    name: str
    abbreviation: Optional[str] = None
    conference: Optional[str] = None
    division: Optional[str] = None


@dataclass
class Player:
    """Player information."""
    id: str
    name: str
    position: Optional[str] = None
    team_id: Optional[str] = None
    stats: Optional[Dict[str, Any]] = None


@dataclass
class GameMetadata:
    """Game metadata."""
    game_id: str
    date: datetime
    home_team: Team
    away_team: Team
    home_score: Optional[int] = None
    away_score: Optional[int] = None
    game_type: GameType = GameType.REGULAR
    season: Optional[str] = None
    venue: Optional[str] = None
    attendance: Optional[int] = None


@dataclass
class GameContent:
    """Main content model for processed game content."""
    id: str
    content_type: ContentType
    metadata: GameMetadata
    title: str
    content: str
    cleaned_content: Optional[str] = None
    summary: Optional[str] = None
    key_players: List[Player] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    source_url: Optional[str] = None
    scraped_at: datetime = field(default_factory=datetime.now)
    processed_at: Optional[datetime] = None
    word_count: Optional[int] = None
    sentiment_score: Optional[float] = None


def serialize_game_content(game_content: GameContent) -> Dict[str, Any]:
    """Serialize GameContent to dictionary for storage."""
    return {
        'id': game_content.id,
        'content_type': game_content.content_type.value,
        'game_id': game_content.metadata.game_id,
        'date': game_content.metadata.date.isoformat(),
        'home_team_id': game_content.metadata.home_team.id,
        'away_team_id': game_content.metadata.away_team.id,
        'home_score': game_content.metadata.home_score,
        'away_score': game_content.metadata.away_score,
        'game_type': game_content.metadata.game_type.value,
        'season': game_content.metadata.season,
        'venue': game_content.metadata.venue,
        'attendance': game_content.metadata.attendance,
        'title': game_content.title,
        'content': game_content.content,
        'cleaned_content': game_content.cleaned_content,
        'summary': game_content.summary,
        'key_players': [
            {'id': p.id, 'name': p.name, 'position': p.position, 'team_id': p.team_id}
            for p in game_content.key_players
        ],
        'tags': game_content.tags,
        'source_url': game_content.source_url,
        'scraped_at': game_content.scraped_at.isoformat(),
        'processed_at': game_content.processed_at.isoformat() if game_content.processed_at else None,
        'word_count': game_content.word_count,
        'sentiment_score': game_content.sentiment_score
    }


def deserialize_game_content(data: Dict[str, Any]) -> GameContent:
    """Deserialize dictionary to GameContent."""
    home_team = Team(
        id=data['home_team_id'],
        name="Will need to be populated from database",
        abbreviation=None,
        conference=None,
        division=None
    )
    
    away_team = Team(
        id=data['away_team_id'],
        name="Will need to be populated from database",
        abbreviation=None,
        conference=None,
        division=None
    )
    
    metadata = GameMetadata(
        game_id=data['game_id'],
        date=datetime.fromisoformat(data['date']),
        home_team=home_team,
        away_team=away_team,
        home_score=data.get('home_score'),
        away_score=data.get('away_score'),
        game_type=GameType(data.get('game_type', 'regular')),
        season=data.get('season'),
        venue=data.get('venue'),
        attendance=data.get('attendance')
    )
    
    key_players = [
        Player(
            id=p['id'],
            name=p['name'],
            position=p.get('position'),
            team_id=p.get('team_id')
        )
        for p in data.get('key_players', [])
    ]
    
    return GameContent(
        id=data['id'],
        content_type=ContentType(data['content_type']),
        metadata=metadata,
        title=data['title'],
        content=data['content'],
        cleaned_content=data.get('cleaned_content'),
        summary=data.get('summary'),
        key_players=key_players,
        tags=data.get('tags', []),
        source_url=data.get('source_url'),
        scraped_at=datetime.fromisoformat(data['scraped_at']),
        processed_at=datetime.fromisoformat(data['processed_at']) if data.get('processed_at') else None,
        word_count=data.get('word_count'),
        sentiment_score=data.get('sentiment_score')
    )