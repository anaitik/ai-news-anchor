"""
News fetching tools: pulls articles from RSS feeds based on user topics.
"""
import feedparser
import re
from datetime import datetime, timezone
from typing import Optional
from langchain.tools import tool

from log import logger

# Topic → RSS feed mapping
TOPIC_FEEDS: dict[str, list[str]] = {
    "technology": [
        "https://feeds.feedburner.com/TechCrunch",
        "https://www.wired.com/feed/rss",
        "https://feeds.arstechnica.com/arstechnica/index",
    ],
    "ai": [
        "https://feeds.feedburner.com/TechCrunch",
        "https://www.wired.com/feed/category/artificial-intelligence/latest/rss.xml",
    ],
    "space": [
        "https://www.nasa.gov/rss/dyn/breaking_news.rss",
        "https://spacenews.com/feed/",
    ],
    "climate": [
        "https://www.theguardian.com/environment/climate-crisis/rss",
        "https://grist.org/feed/",
    ],
    "business": [
        "https://feeds.bloomberg.com/markets/news.rss",
        "https://www.cnbc.com/id/10001147/device/rss/rss.html",
    ],
    "science": [
        "https://www.sciencedaily.com/rss/top.xml",
        "https://www.nature.com/nature.rss",
    ],
    "health": [
        "https://www.medicalnewstoday.com/rss",
        "https://www.healthline.com/rss/health-news",
    ],
    "world": [
        "https://feeds.bbci.co.uk/news/world/rss.xml",
        "https://www.theguardian.com/world/rss",
    ],
    "sports": [
        "https://www.espn.com/espn/rss/news",
        "https://www.skysports.com/rss/12040",
    ],
    "entertainment": [
        "https://variety.com/feed/",
        "https://deadline.com/feed/",
    ],
    "finance": [
        "https://feeds.reuters.com/reuters/businessNews",
        "https://feeds.wsj.com/xml/rss/3_7455.xml",
    ],
    "general": [
        "https://feeds.bbci.co.uk/news/rss.xml",
        "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml",
        "https://feeds.reuters.com/reuters/topNews",
    ],
}


def _clean_html(text: str) -> str:
    """Strip HTML tags from text."""
    clean = re.compile("<.*?>")
    return re.sub(clean, "", text or "").strip()


def _parse_date(entry) -> Optional[str]:
    """Extract readable publish date from feed entry."""
    try:
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            dt = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
            return dt.strftime("%B %d, %Y at %I:%M %p UTC")
    except Exception:
        pass
    return None


def fetch_articles_for_topics(
    topics: list[str],
    max_per_topic: int = 8,
    max_total: int = 30,
) -> list[dict]:
    """
    Fetch news articles from RSS feeds for the given topics.
    Returns a list of article dicts with title, summary, link, topic, date.
    """
    articles: list[dict] = []
    seen_titles: set[str] = set()

    for topic in topics:
        topic_lower = topic.lower()
        logger.debug(f"Fetching feeds for topic: {topic_lower}")
        feeds = TOPIC_FEEDS.get(topic_lower, TOPIC_FEEDS["general"])
        count = 0

        for feed_url in feeds:
            if count >= max_per_topic:
                break
            try:
                parsed = feedparser.parse(feed_url)
                for entry in parsed.entries:
                    if count >= max_per_topic:
                        break
                    title = _clean_html(entry.get("title", ""))
                    if not title or title in seen_titles:
                        continue

                    summary = _clean_html(
                        entry.get("summary", entry.get("description", ""))
                    )[:400]

                    articles.append(
                        {
                            "title": title,
                            "summary": summary,
                            "link": entry.get("link", ""),
                            "topic": topic,
                            "date": _parse_date(entry),
                            "source": parsed.feed.get("title", feed_url),
                        }
                    )
                    seen_titles.add(title)
                    count += 1
            except Exception as e:
                logger.warning(f"[Feed] Error fetching {feed_url}: {e}")

        if len(articles) >= max_total:
            break

    return articles[:max_total]


@tool
def fetch_news_tool(topics_csv: str) -> str:
    """
    Fetch news articles for a comma-separated list of topics.
    Example input: 'technology,climate,space'
    Returns a JSON string of article list.
    """
    import json

    topics = [t.strip().lower() for t in topics_csv.split(",") if t.strip()]
    if not topics:
        topics = ["general"]
    logger.info(f"fetch_news_tool called with topics: {topics}")
    articles = fetch_articles_for_topics(topics)
    return json.dumps(articles, indent=2)
