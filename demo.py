#!/usr/bin/env python3
"""
Demo script for the content pipeline crawler and parser.
Demonstrates functionality with mocked ESPN HTML content.
"""

import json
import logging
from pathlib import Path

from src.content_pipeline.crawler import WebCrawler
from src.content_pipeline.parser import ESPNParser
from src.content_pipeline.orchestrator import ContentPipelineOrchestrator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def create_mock_espn_html():
    """Create a mock ESPN HTML page for demonstration."""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <title>Lakers vs Celtics Game Recap - ESPN</title>
        <meta name="description" content="Game recap and highlights">
        <meta name="author" content="ESPN Staff">
        <meta name="keywords" content="NBA, Lakers, Celtics, basketball">
    </head>
    <body>
        <div class="article-container">
            <header class="article-header">
                <h1 class="headline">Lakers Defeat Celtics 120-115 in Thrilling Overtime Battle</h1>
                <div class="article-meta">
                    <time datetime="2023-12-15T23:30:00Z">December 15, 2023</time>
                    <span class="author">By ESPN Staff</span>
                    <span class="category">NBA</span>
                </div>
            </header>
            
            <div class="game-info">
                <div class="team-names">
                    <span class="team">Los Angeles Lakers</span>
                    <span class="team">Boston Celtics</span>
                </div>
                <div class="score">
                    Lakers 120 - Celtics 115 (OT)
                </div>
            </div>
            
            <article class="article-body">
                <p>The Los Angeles Lakers secured a dramatic 120-115 overtime victory against the Boston Celtics on Thursday night at Staples Center. LeBron James led the way with 35 points, 10 rebounds, and 8 assists in a performance that will be remembered as one of his finest this season.</p>
                
                <p>The game was a back-and-forth affair from start to finish. The Celtics built an early 12-point lead in the first quarter behind hot shooting from Jayson Tatum, who finished with 28 points. However, the Lakers clawed back in the second quarter, outscoring Boston 32-18 to take a narrow halftime lead.</p>
                
                <p>Key moments in the fourth quarter included a game-tying three-pointer from Lakers guard Austin Reaves with 12 seconds remaining in regulation, sending the game to overtime tied at 108-108. In the extra period, Anthony Davis dominated inside, scoring 8 of his 24 points in the final five minutes.</p>
                
                <p>"That was a playoff-level game," Lakers coach Darvin Ham said in the post-game press conference. "Both teams played with incredible intensity. I'm proud of how our guys responded when we were down."</p>
                
                <p>The victory improves the Lakers to 16-10 on the season, while the Celtics fall to 18-8. Both teams are expected to be major players in the Eastern and Western Conference playoffs respectively.</p>
                
                <p>Player statistics were impressive across the board. For the Lakers, James (35/10/8), Davis (24/12/3), and Reaves (18/5/6) all contributed significantly. The Celtics were led by Tatum's 28 points, while Jaylen Brown added 22 points and 9 rebounds.</p>
            </article>
        </div>
    </body>
    </html>
    """

def demo_parser():
    """Demonstrate the parser with mock HTML."""
    print("=== ESPN Parser Demo ===")
    
    parser = ESPNParser()
    mock_html = create_mock_espn_html()
    mock_url = "https://www.espn.com/nba/story/_/id/123456/lakers-celtics-recap"
    
    result = parser.parse_html(mock_html, mock_url)
    
    print("\nParsed Result:")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    
    return result

def demo_crawler():
    """Demonstrate the crawler with cache functionality."""
    print("\n=== Web Crawler Demo ===")
    
    # Create a temporary cache directory
    cache_dir = "demo_cache"
    crawler = WebCrawler(cache_dir=cache_dir, delay_seconds=0.5)
    
    # Test caching functionality
    test_url = "https://example.com/test-page"
    test_content = "<html><body><h1>Test Content</h1></body></html>"
    
    # Manually cache some content for demo
    crawler._save_to_cache(test_url, test_content)
    
    # Test loading from cache
    loaded_content = crawler._load_from_cache(test_url)
    print(f"Original content: {test_content[:50]}...")
    print(f"Loaded from cache: {loaded_content[:50] if loaded_content else 'None'}...")
    
    # Show cache stats
    stats = crawler.get_cache_stats()
    print(f"\nCache Statistics: {json.dumps(stats, indent=2)}")
    
    return crawler

def demo_orchestrator():
    """Demonstrate the orchestrator with sample metadata."""
    print("\n=== Orchestrator Demo ===")
    
    # Create sample metadata
    orchestrator = ContentPipelineOrchestrator(
        cache_dir="demo_cache",
        output_file="demo_results.json"
    )
    
    # Create sample metadata file
    sample_file = "demo_metadata.json"
    orchestrator.create_sample_metadata(sample_file)
    
    print(f"Created sample metadata file: {sample_file}")
    
    # Show sample metadata
    with open(sample_file, 'r') as f:
        metadata = json.load(f)
    
    print(f"Sample metadata: {json.dumps(metadata, indent=2)}")
    
    return orchestrator

def demo_full_pipeline():
    """Demonstrate the full pipeline with mocked data."""
    print("\n=== Full Pipeline Demo ===")
    
    # Create mock data
    mock_metadata = [
        {
            "url": "https://www.espn.com/nba/game/_/id/123456/lakers-celtics",
            "timestamp": "2023-12-15T23:30:00Z",
            "title": "Lakers vs Celtics Game"
        }
    ]
    
    # Save mock metadata
    with open("demo_input.json", 'w') as f:
        json.dump(mock_metadata, f, indent=2)
    
    # Create orchestrator
    orchestrator = ContentPipelineOrchestrator(
        cache_dir="demo_cache",
        output_file="demo_output.json"
    )
    
    # Mock the HTML content (simulate download)
    mock_html = create_mock_espn_html()
    html_contents = {mock_metadata[0]["url"]: mock_html}
    
    # Parse the content
    parser = ESPNParser()
    results = parser.parse_multiple(html_contents)
    
    # Save results
    parser.save_results(results, "demo_output.json")
    
    print(f"Processed {len(results)} pages")
    
    # Show final results
    with open("demo_output.json", 'r') as f:
        final_results = json.load(f)
    
    print(f"\nFinal Results: {json.dumps(final_results, indent=2, ensure_ascii=False)}")
    
    return final_results

def cleanup_demo_files():
    """Clean up demo files."""
    demo_files = [
        "demo_cache",
        "demo_metadata.json", 
        "demo_input.json",
        "demo_output.json"
    ]
    
    for file_path in demo_files:
        path = Path(file_path)
        if path.exists():
            if path.is_dir():
                import shutil
                shutil.rmtree(path)
            else:
                path.unlink()
            print(f"Cleaned up: {file_path}")

def main():
    """Run all demos."""
    print("Content Pipeline Demo")
    print("=" * 50)
    
    try:
        # Run individual component demos
        demo_parser()
        demo_crawler()
        demo_orchestrator()
        
        # Run full pipeline demo
        demo_full_pipeline()
        
        print("\n" + "=" * 50)
        print("Demo completed successfully!")
        print("\nFiles created:")
        print("- demo_cache/ (cache directory)")
        print("- demo_metadata.json (sample metadata)")
        print("- demo_output.json (parsed results)")
        
        # Ask if user wants to clean up
        response = input("\nClean up demo files? (y/n): ").lower().strip()
        if response in ['y', 'yes']:
            cleanup_demo_files()
            print("Demo files cleaned up.")
        
    except Exception as e:
        print(f"Demo failed with error: {e}")
        logging.exception("Demo error")

if __name__ == '__main__':
    main()
