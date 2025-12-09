import re
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from bs4 import BeautifulSoup, Tag
from urllib.parse import urljoin, urlparse

logger = logging.getLogger(__name__)

class ESPNParser:
    def __init__(self, base_url: str = None):
        self.base_url = base_url
        
        # Primary selectors for current ESPN layout
        self.primary_selectors = {
            'title': [
                'h1.headline',
                'h1.article-header__headline',
                'h1',
                '.headline'
            ],
            'date': [
                '.date-meta',
                '.timestamp',
                '.article-meta time',
                'time[datetime]',
                '.published-date'
            ],
            'teams': [
                '.team-names',
                '.teams',
                '.game-info .team',
                '.competitor'
            ],
            'content': [
                '.article-body',
                '.article-content',
                '.story-body',
                '.content',
                'article p'
            ]
        }
        
        # Fallback selectors for older ESPN layouts
        self.fallback_selectors = {
            'title': [
                'title',
                'h1',
                '.headline',
                '[data-behavior="article_headline"]'
            ],
            'date': [
                '.timestamp',
                '.date',
                'span.date',
                '[data-behavior="article_date"]'
            ],
            'teams': [
                '.team',
                '.club',
                '.school',
                'span[class*="team"]'
            ],
            'content': [
                'p',
                '.text',
                '.story',
                'div[class*="content"]'
            ]
        }

    def parse_html(self, html: str, url: str = None) -> Dict[str, Any]:
        """
        Parse HTML content and extract structured information.
        
        Args:
            html: HTML content to parse
            url: Source URL for context
            
        Returns:
            Dictionary containing extracted information
        """
        if not html or not html.strip():
            logger.warning("Empty HTML content provided")
            return {'error': 'Empty HTML content'}
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            result = {
                'url': url,
                'parsed_at': datetime.now().isoformat(),
                'title': self._extract_title(soup),
                'date': self._extract_date(soup),
                'teams': self._extract_teams(soup),
                'content': self._extract_content(soup),
                'key_paragraphs': self._extract_key_paragraphs(soup),
                'metadata': self._extract_metadata(soup)
            }
            
            # Clean up the result
            result = {k: v for k, v in result.items() if v is not None}
            
            return result
            
        except Exception as e:
            logger.error(f"Error parsing HTML: {e}")
            return {'error': str(e), 'url': url}

    def _extract_title(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract article title using multiple selectors."""
        for selector in self.primary_selectors['title']:
            element = soup.select_one(selector)
            if element:
                title = element.get_text(strip=True)
                if title and len(title) > 5:  # Reasonable title length
                    return title
        
        # Try fallback selectors
        for selector in self.fallback_selectors['title']:
            element = soup.select_one(selector)
            if element:
                title = element.get_text(strip=True)
                if title and len(title) > 5:
                    return title
        
        return None

    def _extract_date(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract publication date using multiple approaches."""
        # Try datetime attribute first
        time_element = soup.find('time')
        if time_element:
            datetime_attr = time_element.get('datetime')
            if datetime_attr:
                return self._normalize_date(datetime_attr)
        
        # Try selectors
        for selector in self.primary_selectors['date']:
            element = soup.select_one(selector)
            if element:
                date_text = element.get_text(strip=True)
                if date_text:
                    return self._normalize_date(date_text)
        
        # Try fallback selectors
        for selector in self.fallback_selectors['date']:
            element = soup.select_one(selector)
            if element:
                date_text = element.get_text(strip=True)
                if date_text:
                    return self._normalize_date(date_text)
        
        return None

    def _extract_teams(self, soup: BeautifulSoup) -> List[str]:
        """Extract team names using multiple approaches."""
        teams = set()
        
        # Try primary selectors
        for selector in self.primary_selectors['teams']:
            elements = soup.select(selector)
            for element in elements:
                team_text = element.get_text(strip=True)
                if team_text:
                    # Clean team name
                    team_name = self._clean_team_name(team_text)
                    if team_name:
                        teams.add(team_name)
        
        # Try fallback selectors
        for selector in self.fallback_selectors['teams']:
            elements = soup.select(selector)
            for element in elements:
                team_text = element.get_text(strip=True)
                if team_text:
                    team_name = self._clean_team_name(team_text)
                    if team_name:
                        teams.add(team_name)
        
        # Try to extract teams from title and content as fallback
        if not teams:
            teams.update(self._extract_teams_from_text(soup.get_text()))
        
        return sorted(list(teams))

    def _extract_content(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract main article content."""
        # Try primary selectors
        for selector in self.primary_selectors['content']:
            element = soup.select_one(selector)
            if element:
                content = element.get_text(strip=True)
                if content and len(content) > 100:  # Reasonable content length
                    return content
        
        # Try fallback selectors
        for selector in self.fallback_selectors['content']:
            elements = soup.select(selector)
            if elements:
                content_parts = []
                for element in elements:
                    text = element.get_text(strip=True)
                    if text:
                        content_parts.append(text)
                
                content = ' '.join(content_parts)
                if len(content) > 100:
                    return content
        
        return None

    def _extract_key_paragraphs(self, soup: BeautifulSoup) -> List[str]:
        """Extract key paragraphs from the article."""
        paragraphs = []
        
        # Find all paragraph tags
        p_tags = soup.find_all('p')
        
        for p in p_tags:
            text = p.get_text(strip=True)
            if text and len(text) > 50:  # Filter out very short paragraphs
                paragraphs.append(text)
        
        # Return top paragraphs by length (likely to be most important)
        paragraphs.sort(key=len, reverse=True)
        return paragraphs[:5]  # Return top 5 paragraphs

    def _extract_metadata(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract additional metadata from the page."""
        metadata = {}
        
        # Extract meta tags
        for meta in soup.find_all('meta'):
            name = meta.get('name') or meta.get('property')
            content = meta.get('content')
            if name and content:
                metadata[name] = content
        
        # Extract author information
        author_selectors = ['.author', '.byline', '[rel="author"]']
        for selector in author_selectors:
            element = soup.select_one(selector)
            if element:
                metadata['author'] = element.get_text(strip=True)
                break
        
        # Extract category/section
        category_selectors = ['.category', '.section', '.breadcrumb']
        for selector in category_selectors:
            element = soup.select_one(selector)
            if element:
                metadata['category'] = element.get_text(strip=True)
                break
        
        return metadata

    def _clean_team_name(self, text: str) -> Optional[str]:
        """Clean and normalize team name."""
        if not text:
            return None
        
        # Remove common non-team words
        stop_words = {'vs', 'at', 'beat', 'defeat', 'win', 'lose', 'game', 'match'}
        words = [w for w in text.split() if w.lower() not in stop_words]
        
        if len(words) == 0:
            return None
        
        cleaned = ' '.join(words)
        
        # Filter out likely non-team names
        if len(cleaned) < 2 or len(cleaned) > 50:
            return None
        
        return cleaned

    def _extract_teams_from_text(self, text: str) -> List[str]:
        """Extract team names from text using patterns."""
        teams = []
        
        # Common team name patterns (this would be expanded in real usage)
        team_patterns = [
            r'\b([A-Z][a-z]+ [A-Z][a-z]+(?:\s[A-Z][a-z]+)?)\b',  # Capitalized team names
            r'\b([A-Z]{2,})\b'  # All-caps abbreviations
        ]
        
        for pattern in team_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0]
                if len(match) > 2:  # Filter short matches
                    teams.append(match)
        
        return teams

    def _normalize_date(self, date_str: str) -> Optional[str]:
        """Normalize date string to ISO format."""
        if not date_str:
            return None
        
        # Common date formats
        date_formats = [
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%d',
            '%m/%d/%Y',
            '%d/%m/%Y',
            '%B %d, %Y',
            '%b %d, %Y'
        ]
        
        for fmt in date_formats:
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.isoformat()
            except ValueError:
                continue
        
        # Try to extract date from string using regex
        date_pattern = r'(\d{4}-\d{2}-\d{2})'
        match = re.search(date_pattern, date_str)
        if match:
            return match.group(1)
        
        return date_str  # Return original if can't normalize

    def parse_multiple(self, html_contents: Dict[str, str]) -> List[Dict[str, Any]]:
        """
        Parse multiple HTML contents.
        
        Args:
            html_contents: Dictionary mapping URLs to HTML content
            
        Returns:
            List of parsed results
        """
        results = []
        
        for url, html in html_contents.items():
            if html:  # Only parse if HTML content exists
                result = self.parse_html(html, url)
                results.append(result)
            else:
                results.append({
                    'url': url,
                    'error': 'No HTML content available'
                })
        
        return results

    def save_results(self, results: List[Dict[str, Any]], output_file: str):
        """Save parsed results to JSON file."""
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved {len(results)} results to {output_file}")
        except IOError as e:
            logger.error(f"Error saving results: {e}")
