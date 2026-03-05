# 📡 Nova Anchor — Personalized AI News

> **Amazon Nova AI Hackathon Submission** · Agentic AI + Multimodal Understanding + Voice AI

An AI-powered personalized news anchor that delivers your daily briefing as a natural, conversational
video/audio experience — tailored to exactly what you care about.

---

## 🏗️ Architecture

```
User Message (Streamlit)
        │
        ▼
┌──────────────────────────────────────────────────┐
│               LangGraph Workflow                  │
│                                                   │
│  parse_intent ──► fetch_news ──► personalize_news │
│                                        │          │
│                               generate_script     │
│                               /               \   │
│                    generate_image        generate_audio
│                               \               /   │
│                               finalize_brief      │
└──────────────────────────────────────────────────┘
        │
        ▼
Streamlit UI (script + image + audio + story cards)
```

### Amazon Nova Models Used

| Model | Role | LangGraph Node |
|---|---|---|
| **Nova Lite** | Script generation, intent parsing | `parse_intent`, `generate_script` |
| **Nova Multimodal Embeddings** | Article personalization ranking | `personalize_news` |
| **Nova Canvas** | Photorealistic anchor imagery | `generate_image` |
| **Amazon Polly** | Neural TTS audio briefing | `generate_audio` |

> **Note**: Nova Sonic's full speech-to-speech requires WebRTC (LiveKit). In this demo,
> Amazon Polly Neural provides the TTS layer. Replace `generate_speech()` in `nova/client.py`
> with the Nova Sonic LiveKit integration for the full hackathon build.

---

## 🚀 Quick Start

### 1. Clone & install
```bash
git clone <your-repo>
cd news-anchor
pip install -r requirements.txt
```

### 2. Configure AWS credentials
```bash
cp .env.example .env
# Edit .env with your AWS credentials
```

### 3. Enable Bedrock model access
In the AWS Console → Bedrock → Model Access, enable:
- `amazon.nova-lite-v1:0`
- `amazon.nova-canvas-v1:0`
- `amazon.nova-embed-v1:0`
- `amazon.titan-embed-text-v2:0` (fallback)

### 4. Run
```bash
streamlit run app.py
```

---

## 📁 Project Structure

```
news-anchor/
├── app.py                  # Streamlit UI (dark newsroom theme)
├── graph/
│   ├── state.py            # TypedDict state for LangGraph
│   └── agent.py            # All LangGraph nodes + compiled graph
├── tools/
│   ├── news_tools.py       # RSS feed fetcher (11 topic categories)
│   └── personalizer.py     # Embedding-based article ranking
├── nova/
│   └── client.py           # Bedrock clients (Lite, Canvas, Embeddings, Polly)
├── requirements.txt
└── .env.example
```

---

## 💡 How It Works

1. **You speak/type** — "Good morning! What's in tech and climate today?"
2. **Nova Lite parses** your intent, extracts topics: `["technology", "climate"]`
3. **RSS feeds** are fetched from Wired, Ars Technica, The Guardian (30+ articles)
4. **Nova Embeddings** semantically rank articles by your stored interests + history
5. **Nova Lite writes** a natural 300-word anchor script just for you
6. **Nova Canvas** generates your anchor's photorealistic image (seed-locked for consistency)
7. **Amazon Polly** converts the script to broadcast-quality audio
8. Everything renders in the **Streamlit newsroom UI** with audio player + story cards

---

## 🏆 Hackathon Category

**Agentic AI** + **Multimodal Understanding** + **Voice AI**

The LangGraph agent orchestrates the full pipeline end-to-end, combining three Nova capabilities
(text, vision, embeddings) into one seamless user experience.

---

## 📹 Demo Video Outline

| Time | What to show |
|---|---|
| 0:00 | App launches, user profile visible in sidebar |
| 0:20 | Type "Good morning! What's in AI and space today?" |
| 0:35 | LangGraph pipeline log running (parse → fetch → personalize) |
| 1:00 | Anchor image appears (Nova Canvas), script fills in |
| 1:30 | Press play on audio — hear the personalized briefing |
| 2:00 | Scroll through ranked story cards with relevance scores |
| 2:30 | Change interests → new briefing with different stories |
| 3:00 | Close with architecture diagram + hashtag #AmazonNova |
