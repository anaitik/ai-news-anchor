"""
Personalization engine: ranks articles by semantic similarity to user interests
using Amazon Nova Multimodal Embeddings.
"""
import math
from typing import Optional
from nova.client import nova_multimodal_embed

from log import logger


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    mag_a = math.sqrt(sum(a * a for a in vec_a))
    mag_b = math.sqrt(sum(b * b for b in vec_b))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


def build_user_profile_text(
    interests: list[str],
    liked_titles: Optional[list[str]] = None,
    disliked_titles: Optional[list[str]] = None,
) -> str:
    """Build a rich text representation of user preferences for embedding."""
    parts = [f"User is deeply interested in: {', '.join(interests)}."]
    if liked_titles:
        parts.append(f"They enjoyed articles like: {'; '.join(liked_titles[:5])}.")
    if disliked_titles:
        parts.append(f"They disliked stories about: {'; '.join(disliked_titles[:3])}.")
    return " ".join(parts)


def rank_articles_by_relevance(
    articles: list[dict],
    user_interests: list[str],
    liked_titles: Optional[list[str]] = None,
    disliked_titles: Optional[list[str]] = None,
    top_k: int = 7,
) -> list[dict]:
    """
    Rank articles by semantic relevance to the user profile.
    Uses Nova Multimodal Embeddings for both profile and article texts.
    Returns top_k most relevant articles with relevance scores.
    """
    if not articles:
        return []

    # Build and embed user profile
    profile_text = build_user_profile_text(
        user_interests, liked_titles, disliked_titles
    )
    try:
        profile_embedding = nova_multimodal_embed(text=profile_text)
    except Exception as e:
        logger.warning(f"[Personalize] Embedding error: {e}. Falling back to topic match.")
        profile_embedding = []

    # Score each article
    scored: list[dict] = []
    for article in articles:
        article_text = f"{article.get('title', '')}. {article.get('summary', '')}"
        logger.debug(f"Scoring article '{article.get('title','')}'")
        # Semantic similarity via embedding
        semantic_score = 0.0
        if profile_embedding:
            try:
                article_embedding = nova_multimodal_embed(text=article_text)
                semantic_score = cosine_similarity(profile_embedding, article_embedding)
            except Exception:
                semantic_score = 0.0

        # Keyword overlap bonus (topic match)
        keyword_score = 0.0
        article_lower = article_text.lower()
        for interest in user_interests:
            if interest.lower() in article_lower:
                keyword_score += 0.15

        # Recency bonus (article with date gets a small boost)
        recency_score = 0.05 if article.get("date") else 0.0

        final_score = semantic_score + keyword_score + recency_score
        scored.append({**article, "relevance_score": round(final_score, 4)})

    # Sort descending and return top_k
    scored.sort(key=lambda x: x["relevance_score"], reverse=True)
    return scored[:top_k]
