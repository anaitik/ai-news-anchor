"""
LangGraph state for the Personalized News Anchor agent.
"""
from typing import Optional, Annotated
from typing_extensions import TypedDict
import operator


class UserProfile(TypedDict):
    name: str
    interests: list[str]
    anchor_name: str
    anchor_persona: str          # e.g. "friendly and professional"
    anchor_voice: str            # Polly voice ID
    liked_titles: list[str]
    disliked_titles: list[str]
    preferred_num_stories: int


class Article(TypedDict):
    title: str
    summary: str
    link: str
    topic: str
    date: Optional[str]
    source: str
    relevance_score: float


class NewsAnchorState(TypedDict):
    # User context
    user_profile: UserProfile
    user_message: str

    # Intermediate pipeline data
    detected_topics: list[str]
    raw_articles: list[Article]
    ranked_articles: list[Article]

    # Generated outputs
    anchor_script: str
    anchor_image_bytes: Optional[bytes]
    audio_bytes: Optional[bytes]

    # Conversation & status
    conversation_history: Annotated[list[dict], operator.add]
    status_log: Annotated[list[str], operator.add]
    error: Optional[str]
    pipeline_complete: bool
