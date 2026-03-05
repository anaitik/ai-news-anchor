"""
LangGraph agent for the Personalized News Anchor pipeline.

Graph flow:
    parse_intent
        │
        ▼
    fetch_news
        │
        ▼
    personalize_news
        │
        ▼
    generate_script ──────┐
        │                 │
        ▼                 ▼
    generate_image    generate_audio
        │                 │
        └────────┬─────────┘
                 ▼
           finalize_brief
"""

import json
from typing import Literal
from langgraph.graph import StateGraph, END
from graph.state import NewsAnchorState
from nova.client import nova_lite_generate, nova_canvas_generate, generate_speech
from tools.news_tools import fetch_articles_for_topics
from tools.personalizer import rank_articles_by_relevance

# logging
from log import logger


# ─── Node: parse_intent ────────────────────────────────────────────────────────

def parse_intent(state: NewsAnchorState) -> dict:
    """Use Nova Lite to extract requested topics from the user's message."""
    profile = state["user_profile"]
    user_msg = state["user_message"]
    logger.debug(f"parse_intent called with message: {user_msg}")

    prompt = f"""You are a news topic extractor. The user said: "{user_msg}"

Their stored interests are: {", ".join(profile.get("interests", []))}.

Extract the specific topics the user wants news about right now.
If they say "good morning" or "what's in the news" with no specific topic, return their stored interests.

Return ONLY a JSON array of lowercase topic strings from this list:
[technology, ai, space, climate, business, science, health, world, sports, entertainment, finance, general]

Example output: ["technology", "space"]

Output:"""

    try:
        raw = nova_lite_generate(prompt, max_tokens=100, temperature=0.1)
        # Extract JSON array
        start = raw.find("[")
        end = raw.rfind("]") + 1
        if start >= 0 and end > start:
            topics = json.loads(raw[start:end])
        else:
            topics = profile.get("interests", ["general"])
        logger.info(f"Detected topics: {topics}")
    except Exception as e:
        logger.warning(f"parse_intent fallback: {e}")
        topics = profile.get("interests", ["general"])

    return {
        "detected_topics": topics,
        "status_log": [f"🔍 Detected topics: {', '.join(topics)}"],
    }


# ─── Node: fetch_news ─────────────────────────────────────────────────────────

def fetch_news(state: NewsAnchorState) -> dict:
    """Fetch raw articles from RSS feeds for detected topics."""
    topics = state.get("detected_topics") or state["user_profile"].get("interests", ["general"])
    logger.debug(f"fetch_news running for topics: {topics}")

    try:
        articles = fetch_articles_for_topics(topics, max_per_topic=10, max_total=40)
        return {
            "raw_articles": articles,
            "status_log": [f"📰 Fetched {len(articles)} articles from RSS feeds"],
        }
    except Exception as e:
        logger.error(f"fetch_news error: {e}")
        return {
            "raw_articles": [],
            "status_log": [f"⚠️ News fetch error: {str(e)}"],
            "error": str(e),
        }


# ─── Node: personalize_news ───────────────────────────────────────────────────

def personalize_news(state: NewsAnchorState) -> dict:
    """Rank articles by relevance using Nova embeddings."""
    profile = state["user_profile"]
    articles = state.get("raw_articles", [])
    n_stories = profile.get("preferred_num_stories", 5)
    logger.debug(f"personalize_news with {len(articles)} articles, n_stories={n_stories}")

    if not articles:
        return {
            "ranked_articles": [],
            "status_log": ["⚠️ No articles to personalize"],
        }

    try:
        ranked = rank_articles_by_relevance(
            articles=articles,
            user_interests=profile.get("interests", ["general"]),
            liked_titles=profile.get("liked_titles", []),
            disliked_titles=profile.get("disliked_titles", []),
            top_k=n_stories,
        )
        return {
            "ranked_articles": ranked,
            "status_log": [
                f"🎯 Personalized to top {len(ranked)} stories using Nova Embeddings"
            ],
        }
    except Exception as e:
        logger.warning(f"personalize_news fallback: {e}")
        # Fallback: just take the first n articles
        return {
            "ranked_articles": articles[:n_stories],
            "status_log": [f"⚠️ Personalization fallback (no embeddings): {str(e)}"],
        }


# ─── Node: generate_script ────────────────────────────────────────────────────

def generate_script(state: NewsAnchorState) -> dict:
    """Use Nova Lite to write a natural news anchor script."""
    profile = state["user_profile"]
    articles = state.get("ranked_articles") or state.get("raw_articles", [])
    logger.debug(f"generate_script with {len(articles)} articles")

    if not articles:
        return {
            "anchor_script": f"Good morning, {profile.get('name', 'there')}! I wasn't able to fetch any news right now. Please try again shortly.",
            "status_log": ["⚠️ No articles — generating fallback script"],
        }

    # Format articles for the prompt
    articles_block = ""
    for i, a in enumerate(articles, 1):
        articles_block += f"\n{i}. [{a.get('topic', '').upper()}] {a['title']}\n   {a.get('summary', '')}\n   Source: {a.get('source', 'Unknown')}\n"

    anchor_name = profile.get("anchor_name", "Alex")
    anchor_persona = profile.get("anchor_persona", "friendly and professional")
    user_name = profile.get("name", "there")

    system = f"""You are {anchor_name}, a {anchor_persona} AI news anchor writing your own broadcast script.
Write in a warm, conversational style — not stiff or robotic. Use natural transitions.
Keep each story to 2-3 engaging sentences that capture the essence without overwhelming detail."""

    prompt = f"""Write a complete personalized news briefing script for {user_name}.

TOP STORIES:
{articles_block}

Script requirements:
- Warm, personalized opening greeting using "{user_name}"'s name
- Deliver each story conversationally (2-3 sentences each)
- Natural transitions: "Next up...", "In other news...", "Turning to...", "And finally..."
- Brief closing with an upbeat sign-off
- Total length: 250-350 words (about 2-3 minutes when spoken)

Write ONLY the script. No stage directions, no [brackets], no asterisks."""

    try:
        script = nova_lite_generate(prompt, system_prompt=system, max_tokens=600, temperature=0.75)
        return {
            "anchor_script": script,
            "status_log": [f"✍️ Script generated ({len(script.split())} words)"],
        }
    except Exception as e:
        logger.error(f"generate_script error: {e}")
        fallback = f"Good morning, {user_name}! I'm {anchor_name}. Here's your news briefing.\n\n"
        for a in articles[:3]:
            fallback += f"In {a.get('topic', 'news')} today: {a['title']}. {a.get('summary', '')}\n\n"
        fallback += f"That's your briefing. Have a great day, {user_name}!"
        return {
            "anchor_script": fallback,
            "status_log": [f"⚠️ Script fallback used: {str(e)}"],
        }


# ─── Node: generate_image ─────────────────────────────────────────────────────

def generate_image(state: NewsAnchorState) -> dict:
    """Generate the anchor's image using Nova Canvas."""
    profile = state["user_profile"]
    anchor_name = profile.get("anchor_name", "Alex")
    anchor_persona = profile.get("anchor_persona", "friendly and professional")
    logger.debug(f"generate_image for {anchor_name} persona={anchor_persona}")

    # Use a deterministic seed per anchor name for consistency
    seed = sum(ord(c) for c in anchor_name) % 2147483647

    prompt = (
        f"A photorealistic {anchor_persona} TV news anchor named {anchor_name} "
        "seated at a sleek modern news desk, looking directly at camera with a confident smile, "
        "professional business attire, soft studio lighting, blurred newsroom background with "
        "screens showing world maps, cinematic composition, 4K broadcast quality"
    )

    image_bytes = nova_canvas_generate(
        prompt=prompt,
        negative_prompt="cartoon, anime, distorted, blurry, low quality, ugly, text overlay",
        width=1024,
        height=576,
        seed=seed,
    )

    return {
        "anchor_image_bytes": image_bytes,
        "status_log": [
            "🎨 Anchor image generated via Nova Canvas"
            if image_bytes
            else "⚠️ Image generation skipped (Nova Canvas unavailable)"
        ],
    }


# ─── Node: generate_audio ─────────────────────────────────────────────────────

def generate_audio(state: NewsAnchorState) -> dict:
    """Convert the anchor script to speech."""
    script = state.get("anchor_script", "")
    voice = state["user_profile"].get("anchor_voice", "Joanna")
    logger.debug(f"generate_audio voice={voice} script_len={len(script)}")

    if not script:
        return {"audio_bytes": None, "status_log": ["⚠️ No script — skipping audio"]}

    # Keep TTS under ~3000 chars for Polly limits
    tts_text = script[:2800]
    audio = generate_speech(tts_text, voice_id=voice)

    return {
        "audio_bytes": audio,
        "status_log": [
            "🔊 Audio generated via Amazon Polly Neural TTS"
            if audio
            else "⚠️ TTS unavailable — text-only mode"
        ],
    }


# ─── Node: finalize_brief ─────────────────────────────────────────────────────

def finalize_brief(state: NewsAnchorState) -> dict:
    """Mark pipeline as complete and add assistant message to history."""
    script = state.get("anchor_script", "")
    logger.info("Pipeline completed successfully")
    return {
        "pipeline_complete": True,
        "conversation_history": [{"role": "assistant", "content": script}],
        "status_log": ["✅ Briefing ready!"],
    }


# ─── Conditional edge helper ──────────────────────────────────────────────────

def has_articles(state: NewsAnchorState) -> Literal["personalize_news", "generate_script"]:
    if state.get("raw_articles"):
        return "personalize_news"
    return "generate_script"


# ─── Build the graph ──────────────────────────────────────────────────────────

def build_news_anchor_graph():
    """Construct and compile the LangGraph news anchor workflow."""
    logger.debug("Building news anchor graph")
    builder = StateGraph(NewsAnchorState)
    # Add nodes
    builder.add_node("parse_intent", parse_intent)
    builder.add_node("fetch_news", fetch_news)
    builder.add_node("personalize_news", personalize_news)
    builder.add_node("generate_script", generate_script)
    builder.add_node("generate_image", generate_image)
    builder.add_node("generate_audio", generate_audio)
    builder.add_node("finalize_brief", finalize_brief)

    # Entry point
    builder.set_entry_point("parse_intent")

    # Edges
    builder.add_edge("parse_intent", "fetch_news")
    builder.add_conditional_edges(
        "fetch_news",
        has_articles,
        {
            "personalize_news": "personalize_news",
            "generate_script": "generate_script",
        },
    )
    builder.add_edge("personalize_news", "generate_script")
    builder.add_edge("generate_script", "generate_image")
    builder.add_edge("generate_image", "generate_audio")
    builder.add_edge("generate_audio", "finalize_brief")
    builder.add_edge("finalize_brief", END)

    return builder.compile()


# Singleton compiled graph
news_anchor_graph = build_news_anchor_graph()
