"""
Personalized News Anchor — Streamlit App
Amazon Nova AI Hackathon submission

Run:  streamlit run app.py
"""

import streamlit as st
import base64
import time
from io import BytesIO
from graph.agent import news_anchor_graph
from graph.state import NewsAnchorState, UserProfile

# logging
from log import logger

logger.info("Streamlit app starting")

# ─── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Nova Anchor — Personalized AI News",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown(
    """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,700;1,400&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@300;400;500&display=swap');

  /* Global */
  html, body, [class*="css"] {
    background-color: #0a0a0f !important;
    color: #e8e3d5 !important;
    font-family: 'IBM Plex Sans', sans-serif !important;
  }
  .stApp { background-color: #0a0a0f !important; }

  /* Sidebar */
  section[data-testid="stSidebar"] {
    background: #0f0f18 !important;
    border-right: 1px solid #1e1e30 !important;
  }
  section[data-testid="stSidebar"] * { color: #e8e3d5 !important; }

  /* Masthead */
  .masthead {
    display: flex; align-items: center; justify-content: space-between;
    padding: 18px 0 12px;
    border-bottom: 2px solid #c8a96e;
    margin-bottom: 24px;
  }
  .masthead-title {
    font-family: 'Playfair Display', serif;
    font-size: 2.4rem; font-weight: 700;
    color: #f0e9d6; letter-spacing: -0.5px;
  }
  .masthead-ticker {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.7rem; color: #c8a96e;
    text-transform: uppercase; letter-spacing: 2px;
  }
  .breaking-bar {
    background: #c8a96e;
    padding: 6px 16px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.75rem; font-weight: 500;
    color: #0a0a0f; letter-spacing: 1px;
    border-radius: 2px; margin-bottom: 20px;
    display: inline-block;
  }

  /* Anchor card */
  .anchor-card {
    background: linear-gradient(135deg, #12121e 0%, #1a1a2e 100%);
    border: 1px solid #2a2a40;
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 20px;
    box-shadow: 0 8px 32px rgba(0,0,0,0.4);
  }
  .anchor-name {
    font-family: 'Playfair Display', serif;
    font-size: 1.5rem; color: #c8a96e;
    margin: 8px 0 4px;
  }
  .anchor-status {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.7rem; color: #6a6a8a;
    text-transform: uppercase; letter-spacing: 1.5px;
  }
  .on-air { color: #e05252 !important; }

  /* Script viewer */
  .script-box {
    background: #0f0f18;
    border: 1px solid #1e1e30;
    border-left: 3px solid #c8a96e;
    border-radius: 6px;
    padding: 24px;
    font-size: 1.05rem;
    line-height: 1.8;
    white-space: pre-wrap;
    color: #e8e3d5;
    font-family: 'IBM Plex Sans', sans-serif;
    max-height: 420px; overflow-y: auto;
  }

  /* Story cards */
  .story-card {
    background: #10101c;
    border: 1px solid #1e1e2e;
    border-radius: 8px;
    padding: 14px 18px;
    margin-bottom: 10px;
    transition: border-color 0.2s;
  }
  .story-card:hover { border-color: #c8a96e; }
  .story-topic {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.65rem; color: #c8a96e;
    text-transform: uppercase; letter-spacing: 2px;
    margin-bottom: 4px;
  }
  .story-title {
    font-family: 'Playfair Display', serif;
    font-size: 1.05rem; color: #f0e9d6;
    line-height: 1.3; margin-bottom: 6px;
  }
  .story-summary {
    font-size: 0.85rem; color: #8888aa; line-height: 1.5;
  }
  .relevance-bar {
    height: 3px; background: #1e1e30;
    border-radius: 2px; margin-top: 10px;
  }
  .relevance-fill {
    height: 3px; background: linear-gradient(90deg, #c8a96e, #e8c98e);
    border-radius: 2px;
  }

  /* Status log */
  .status-log {
    background: #080810;
    border: 1px solid #141420;
    border-radius: 6px;
    padding: 12px 16px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    color: #5a5a7a;
    max-height: 200px; overflow-y: auto;
  }
  .status-item { padding: 2px 0; }
  .status-item.done { color: #6a9a6e; }

  /* Chat bubbles */
  .chat-user {
    background: #1a1a30; border-radius: 12px 12px 4px 12px;
    padding: 12px 16px; margin: 8px 0;
    font-size: 0.95rem; color: #e8e3d5;
    max-width: 80%; margin-left: auto;
  }
  .chat-anchor {
    background: #12121e; border-left: 2px solid #c8a96e;
    border-radius: 4px 12px 12px 12px;
    padding: 12px 16px; margin: 8px 0;
    font-size: 0.9rem; color: #b8b0a0;
    max-width: 90%;
  }

  /* Inputs & buttons */
  .stTextInput > div > div > input,
  .stTextArea > div > div > textarea,
  .stSelectbox > div > div > div {
    background: #0f0f1a !important;
    border: 1px solid #2a2a40 !important;
    color: #e8e3d5 !important;
    border-radius: 6px !important;
  }
  .stButton > button {
    background: #c8a96e !important;
    color: #0a0a0f !important;
    border: none !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-weight: 500 !important;
    letter-spacing: 1px !important;
    border-radius: 4px !important;
    padding: 10px 24px !important;
    transition: opacity 0.2s !important;
  }
  .stButton > button:hover { opacity: 0.85 !important; }
  .stButton > button:disabled {
    background: #2a2a40 !important;
    color: #4a4a6a !important;
  }

  /* Metrics */
  .metric-box {
    background: #0f0f1a;
    border: 1px solid #1e1e2e;
    border-radius: 8px;
    padding: 14px;
    text-align: center;
  }
  .metric-val {
    font-family: 'Playfair Display', serif;
    font-size: 2rem; color: #c8a96e;
  }
  .metric-lbl {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.65rem; color: #5a5a7a;
    text-transform: uppercase; letter-spacing: 1.5px;
  }

  /* Hide Streamlit default elements */
  #MainMenu, footer, header { visibility: hidden; }
  .stDeployButton { display: none; }
  div[data-testid="stToolbar"] { visibility: hidden; }

  /* Scrollbar */
  ::-webkit-scrollbar { width: 4px; }
  ::-webkit-scrollbar-track { background: #0a0a0f; }
  ::-webkit-scrollbar-thumb { background: #2a2a40; border-radius: 2px; }
</style>
""",
    unsafe_allow_html=True,
)

# ─── Session state init ───────────────────────────────────────────────────────

def init_session():
    logger.debug("Initializing session state")
    if "user_profile" not in st.session_state:
        st.session_state.user_profile: UserProfile = {
            "name": "Viewer",
            "interests": ["technology", "world"],
            "anchor_name": "Alex",
            "anchor_persona": "friendly and professional",
            "anchor_voice": "Joanna",
            "liked_titles": [],
            "disliked_titles": [],
            "preferred_num_stories": 5,
        }
    if "briefing_result" not in st.session_state:
        st.session_state.briefing_result = None
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "is_running" not in st.session_state:
        st.session_state.is_running = False
    if "last_status_log" not in st.session_state:
        st.session_state.last_status_log = []


init_session()

# ─── Sidebar: User Profile ────────────────────────────────────────────────────

with st.sidebar:
    st.markdown(
        "<div style='font-family:Playfair Display,serif;font-size:1.4rem;"
        "color:#c8a96e;margin-bottom:4px'>⚙️ Your Profile</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div style='font-family:IBM Plex Mono,monospace;font-size:0.65rem;"
        "color:#4a4a6a;text-transform:uppercase;letter-spacing:1.5px;"
        "margin-bottom:16px'>Powered by Amazon Nova</div>",
        unsafe_allow_html=True,
    )

    profile = st.session_state.user_profile

    viewer_name = st.text_input("Your name", value=profile["name"], key="inp_name")

    all_topics = [
        "technology", "ai", "space", "climate", "business",
        "science", "health", "world", "sports", "entertainment", "finance",
    ]
    interests = st.multiselect(
        "Topics you follow",
        options=all_topics,
        default=profile["interests"],
        key="inp_interests",
    )

    st.markdown("---")
    st.markdown(
        "<div style='font-family:IBM Plex Mono,monospace;font-size:0.7rem;"
        "color:#c8a96e;text-transform:uppercase;letter-spacing:1.5px;"
        "margin-bottom:10px'>🎤 Anchor Settings</div>",
        unsafe_allow_html=True,
    )
    anchor_name = st.text_input("Anchor name", value=profile["anchor_name"], key="inp_anchor")
    anchor_persona = st.selectbox(
        "Anchor style",
        ["friendly and professional", "authoritative and serious", "warm and conversational",
         "witty and engaging", "calm and reassuring"],
        index=["friendly and professional", "authoritative and serious",
               "warm and conversational", "witty and engaging", "calm and reassuring"]
        .index(profile.get("anchor_persona", "friendly and professional")),
    )
    anchor_voice = st.selectbox(
        "Voice (Amazon Polly Neural)",
        ["Joanna", "Matthew", "Salli", "Kendra", "Kevin", "Ivy"],
        index=["Joanna", "Matthew", "Salli", "Kendra", "Kevin", "Ivy"]
        .index(profile.get("anchor_voice", "Joanna")),
    )
    num_stories = st.slider("Stories per briefing", 3, 8, profile["preferred_num_stories"])

    if st.button("💾 Save Profile", use_container_width=True):
        st.session_state.user_profile.update(
            {
                "name": viewer_name,
                "interests": interests if interests else ["general"],
                "anchor_name": anchor_name,
                "anchor_persona": anchor_persona,
                "anchor_voice": anchor_voice,
                "preferred_num_stories": num_stories,
            }
        )
        logger.info(f"User profile updated: {st.session_state.user_profile}")
        st.success("Profile saved!")

    st.markdown("---")
    st.markdown(
        "<div style='font-family:IBM Plex Mono,monospace;font-size:0.65rem;"
        "color:#3a3a5a;text-transform:uppercase;letter-spacing:1px;margin-top:8px'>"
        "Nova Lite · Nova Embeddings<br>Nova Canvas · Amazon Polly<br>"
        "LangGraph · LangChain · Streamlit</div>",
        unsafe_allow_html=True,
    )

# ─── Main layout ──────────────────────────────────────────────────────────────

# Masthead
profile = st.session_state.user_profile
now_str = time.strftime("%A, %B %d, %Y  •  %I:%M %p")
st.markdown(
    f"""
<div class="masthead">
  <div>
    <div class="masthead-title">📡 NOVA ANCHOR</div>
    <div class="masthead-ticker">Your AI-Powered Personal News Network</div>
  </div>
  <div style="text-align:right">
    <div style="font-family:'IBM Plex Mono',monospace;font-size:0.75rem;color:#4a4a6a">{now_str}</div>
    <div style="font-family:'IBM Plex Sans',sans-serif;font-size:0.85rem;color:#c8a96e;margin-top:4px">
      Welcome, {profile.get('name', 'Viewer')}
    </div>
  </div>
</div>
""",
    unsafe_allow_html=True,
)

# Two-column layout: anchor visual | chat
col_anchor, col_chat = st.columns([1, 2], gap="large")

with col_anchor:
    result = st.session_state.briefing_result

    # Anchor image
    if result and result.get("anchor_image_bytes"):
        img_data = result["anchor_image_bytes"]
        st.markdown(
            f'<div class="anchor-card"><img src="data:image/png;base64,'
            f'{base64.b64encode(img_data).decode()}" style="width:100%;border-radius:8px;'
            f'margin-bottom:12px"/>'
            f'<div class="anchor-name">{profile["anchor_name"]}</div>'
            f'<div class="anchor-status on-air">● ON AIR</div></div>',
            unsafe_allow_html=True,
        )
    else:
        # Placeholder anchor graphic
        st.markdown(
            f"""
<div class="anchor-card" style="text-align:center;padding:40px 20px">
  <div style="font-size:5rem;margin-bottom:12px">🎙️</div>
  <div class="anchor-name">{profile["anchor_name"]}</div>
  <div class="anchor-status">
    {"● ON AIR" if st.session_state.is_running else "○ STANDBY"}
  </div>
  <div style="font-size:0.75rem;color:#3a3a5a;margin-top:8px;font-family:'IBM Plex Mono',monospace">
    Anchor image generated by<br>Amazon Nova Canvas
  </div>
</div>
""",
            unsafe_allow_html=True,
        )

    # Audio player
    if result and result.get("audio_bytes"):
        st.markdown(
            "<div style='font-family:IBM Plex Mono,monospace;font-size:0.65rem;"
            "color:#c8a96e;text-transform:uppercase;letter-spacing:1.5px;"
            "margin-bottom:6px'>🔊 Audio Briefing</div>",
            unsafe_allow_html=True,
        )
        st.audio(BytesIO(result["audio_bytes"]), format="audio/mp3")

    # Metrics
    if result and result.get("ranked_articles"):
        arts = result["ranked_articles"]
        topics_covered = list({a.get("topic", "?") for a in arts})
        m1, m2 = st.columns(2)
        with m1:
            st.markdown(
                f'<div class="metric-box"><div class="metric-val">{len(arts)}</div>'
                f'<div class="metric-lbl">Stories</div></div>',
                unsafe_allow_html=True,
            )
        with m2:
            st.markdown(
                f'<div class="metric-box"><div class="metric-val">{len(topics_covered)}</div>'
                f'<div class="metric-lbl">Topics</div></div>',
                unsafe_allow_html=True,
            )

    # Pipeline log
    if st.session_state.last_status_log:
        st.markdown(
            "<div style='font-family:IBM Plex Mono,monospace;font-size:0.65rem;"
            "color:#4a4a6a;text-transform:uppercase;letter-spacing:1.5px;"
            "margin:14px 0 6px'>Pipeline Log</div>",
            unsafe_allow_html=True,
        )
        log_html = "<div class='status-log'>"
        for item in st.session_state.last_status_log:
            cls = "done" if item.startswith("✅") else "status-item"
            log_html += f"<div class='status-item {cls}'>{item}</div>"
        log_html += "</div>"
        st.markdown(log_html, unsafe_allow_html=True)


with col_chat:
    # Chat section header
    st.markdown(
        "<div style='font-family:IBM Plex Mono,monospace;font-size:0.7rem;"
        "color:#c8a96e;text-transform:uppercase;letter-spacing:2px;"
        "margin-bottom:12px'>💬 Talk to Your Anchor</div>",
        unsafe_allow_html=True,
    )

    # Chat history
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.chat_history[-6:]:  # show last 6 messages
            if msg["role"] == "user":
                st.markdown(
                    f'<div class="chat-user">{msg["content"]}</div>',
                    unsafe_allow_html=True,
                )
            else:
                # Show truncated script in chat
                content = msg["content"]
                preview = content[:300] + "..." if len(content) > 300 else content
                st.markdown(
                    f'<div class="chat-anchor"><strong style="color:#c8a96e">'
                    f'{profile["anchor_name"]}:</strong> {preview}</div>',
                    unsafe_allow_html=True,
                )

    # Quick prompts
    st.markdown(
        "<div style='font-family:IBM Plex Mono,monospace;font-size:0.6rem;"
        "color:#3a3a5a;text-transform:uppercase;letter-spacing:1.5px;"
        "margin:10px 0 6px'>Quick prompts</div>",
        unsafe_allow_html=True,
    )
    quick_cols = st.columns(4)
    quick_prompts = [
        "☀️ Good morning!",
        "🤖 AI news update",
        "🌍 World headlines",
        "💼 Business briefing",
    ]
    for i, qp in enumerate(quick_prompts):
        if quick_cols[i].button(qp, key=f"qp_{i}", use_container_width=True,
                                 disabled=st.session_state.is_running):
            st.session_state.pending_message = qp.split(" ", 1)[1].strip()
            st.rerun()

    # User input
    user_input = st.text_input(
        "Message your anchor",
        placeholder=f"e.g. 'Good morning! What's happening in tech today?'",
        key="user_input_field",
        label_visibility="collapsed",
        disabled=st.session_state.is_running,
    )

    btn_col, clear_col = st.columns([3, 1])
    send_clicked = btn_col.button(
        "📡  BROADCAST" if not st.session_state.is_running else "⏳  Preparing...",
        use_container_width=True,
        disabled=st.session_state.is_running,
        key="send_btn",
    )
    if clear_col.button("🗑️ Clear", use_container_width=True):
        logger.info("Chat history cleared by user")
        st.session_state.chat_history = []
        st.session_state.briefing_result = None
        st.session_state.last_status_log = []
        st.rerun()

    # Handle pending quick prompt
    message_to_send = None
    if send_clicked and user_input.strip():
        message_to_send = user_input.strip()
    elif "pending_message" in st.session_state:
        message_to_send = st.session_state.pop("pending_message")

    # Run the LangGraph pipeline
    if message_to_send and not st.session_state.is_running:
        logger.info(f"Pipeline triggered with message: {message_to_send}")
        st.session_state.is_running = True
        st.session_state.chat_history.append(
            {"role": "user", "content": message_to_send}
        )

        with st.spinner(f"🎬 {profile['anchor_name']} is preparing your briefing..."):
            try:
                initial_state: NewsAnchorState = {
                    "user_profile": st.session_state.user_profile,
                    "user_message": message_to_send,
                    "detected_topics": [],
                    "raw_articles": [],
                    "ranked_articles": [],
                    "anchor_script": "",
                    "anchor_image_bytes": None,
                    "audio_bytes": None,
                    "conversation_history": [{"role": "user", "content": message_to_send}],
                    "status_log": [],
                    "error": None,
                    "pipeline_complete": False,
                }

                final_state = news_anchor_graph.invoke(initial_state)
                logger.debug(f"Pipeline final state: {final_state}")

                st.session_state.briefing_result = {
                    "anchor_script": final_state.get("anchor_script", ""),
                    "anchor_image_bytes": final_state.get("anchor_image_bytes"),
                    "audio_bytes": final_state.get("audio_bytes"),
                    "ranked_articles": final_state.get("ranked_articles", []),
                }
                st.session_state.last_status_log = final_state.get("status_log", [])
                st.session_state.chat_history.append(
                    {
                        "role": "assistant",
                        "content": final_state.get("anchor_script", ""),
                    }
                )

            except Exception as e:
                logger.error(f"Pipeline error: {e}")
                st.error(f"Pipeline error: {str(e)}")
                st.session_state.last_status_log = [f"❌ Error: {str(e)}"]
            finally:
                st.session_state.is_running = False

        st.rerun()

    # ── Full script + story cards ─────────────────────────────────────────────
    result = st.session_state.briefing_result
    if result:
        st.markdown(
            "<div style='font-family:IBM Plex Mono,monospace;font-size:0.65rem;"
            "color:#c8a96e;text-transform:uppercase;letter-spacing:2px;"
            "margin:24px 0 10px'>📜 Anchor Script</div>",
            unsafe_allow_html=True,
        )
        if result.get("anchor_script"):
            st.markdown(
                f'<div class="script-box">{result["anchor_script"]}</div>',
                unsafe_allow_html=True,
            )

        if result.get("ranked_articles"):
            st.markdown(
                "<div style='font-family:IBM Plex Mono,monospace;font-size:0.65rem;"
                "color:#c8a96e;text-transform:uppercase;letter-spacing:2px;"
                "margin:24px 0 10px'>📰 Personalized Stories (ranked by Nova Embeddings)</div>",
                unsafe_allow_html=True,
            )
            for article in result["ranked_articles"]:
                score = article.get("relevance_score", 0)
                bar_width = min(int(score * 400), 100)  # scale to 0-100%
                link_html = (
                    f'<a href="{article["link"]}" target="_blank" '
                    f'style="color:#c8a96e;font-size:0.75rem;text-decoration:none">'
                    f'↗ Read more</a>'
                    if article.get("link")
                    else ""
                )
                date_html = (
                    f'<span style="font-family:IBM Plex Mono,monospace;font-size:0.65rem;'
                    f'color:#3a3a5a"> · {article["date"]}</span>'
                    if article.get("date")
                    else ""
                )
                st.markdown(
                    f"""
<div class="story-card">
  <div class="story-topic">{article.get('topic', 'news')} · {article.get('source', '')}</div>
  <div class="story-title">{article['title']}</div>
  <div class="story-summary">{article.get('summary', '')}</div>
  <div style="margin-top:8px;display:flex;justify-content:space-between;align-items:center">
    <div style="flex:1">
      <div class="relevance-bar"><div class="relevance-fill" style="width:{bar_width}%"></div></div>
      <div style="font-family:'IBM Plex Mono',monospace;font-size:0.6rem;color:#3a3a5a;margin-top:2px">
        relevance: {score:.3f}
      </div>
    </div>
    <div style="margin-left:16px">{link_html}</div>
  </div>
  {date_html}
</div>
""",
                    unsafe_allow_html=True,
                )
