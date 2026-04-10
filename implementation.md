# Claude Advisory Demo — Implementation Plan

## Overview

**Claude Advisory** is an interactive web demo showcasing a multi-model AI advisory platform powered by Anthropic's Claude API. It mirrors enterprise use cases where different Claude models handle different advisory tiers — from rapid insights to deep strategic analysis.

The demo is inspired by real-world AI assistant deployments, featuring live model routing, streaming responses, token/cost tracking, and a professional advisory UX.

---

## Architecture

```
ClaudeAdvisoryDemo/
├── app.py                    # Flask backend — API proxy, routing, streaming
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── implementation.md         # This document
├── templates/
│   └── index.html            # Single-page frontend
└── static/
    ├── css/
    │   └── styles.css        # Professional light-theme styles
    └── js/
        └── app.js            # Frontend logic — chat, SSE, cost tracking
```

### Request Flow

```
Browser                   Flask (app.py)               Anthropic API
  │                            │                              │
  │── POST /chat ─────────────►│                              │
  │   {message, mode, history} │                              │
  │                            │── (dual mode) classify ─────►│
  │                            │◄── classification ───────────│
  │                            │                              │
  │                            │── stream completion ────────►│
  │◄── SSE stream ─────────────│◄── streamed tokens ──────────│
  │   (text deltas + metadata) │                              │
  │                            │                              │
  │── POST /reset ────────────►│                              │
  │   clear session history    │                              │
```

---

## Advisory Modes (Model Tiers)

| Mode | Models Used | Best For | Approx Cost |
|---|---|---|---|
| **Quick Insight** | `claude-haiku-4-5` | Rapid factual questions, short summaries | Lowest |
| **Strategic Brief** | `claude-sonnet-4-6` | Balanced depth, reports, analysis | Medium |
| **Expert Analysis** | `claude-opus-4-6` | Deep strategy, complex frameworks | Higher |
| **Dual-Model** | Haiku → routes → Opus | Smart routing — fast triage + deep response | Variable |

### Dual-Model Routing Logic

1. Haiku classifies the query type: `simple` or `complex`
2. Simple queries → answered directly by Haiku (fast, cheap)
3. Complex queries → routed to Opus for deep analysis
4. Both model activations are shown in the **Model Activity** panel

---

## Key Features

- **Streaming responses** via Server-Sent Events (SSE)
- **Multi-model selection** — switch advisory tier per session
- **Model Activity panel** — live display of which model(s) are active
- **Cost tracker** — cumulative session cost based on real token counts
- **Session memory** — multi-turn conversation history per session
- **Sample prompts** — pre-loaded advisory scenarios to demonstrate depth
- **Typing indicator** — animated dots while response streams
- **Markdown rendering** — bold, lists, and code blocks in responses
- **Reset session** — clear conversation and cost counter

---

## Setup & Running

### 1. Install dependencies

```bash
cd ClaudeAdvisoryDemo
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and add your Anthropic API key
```

### 3. Run the server

```bash
python app.py
```

Open [http://localhost:5000](http://localhost:5000) in your browser.

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | Your Anthropic API key |
| `FLASK_SECRET_KEY` | No | Flask session secret (defaults to random) |
| `PORT` | No | Server port (defaults to 5000) |
| `DEBUG` | No | Enable Flask debug mode (`true`/`false`) |

---

## Token Pricing Reference (as of 2025)

| Model | Input ($/1M tokens) | Output ($/1M tokens) |
|---|---|---|
| claude-haiku-4-5 | $0.80 | $4.00 |
| claude-sonnet-4-6 | $3.00 | $15.00 |
| claude-opus-4-6 | $15.00 | $75.00 |

Cost is calculated client-side from usage metadata returned in the SSE stream.

---

## Sample Advisory Prompts

These are pre-loaded in the UI to guide demo viewers:

1. *"What's our go-to-market strategy for a vertical SaaS product targeting mid-market?"*
2. *"Help me evaluate this acquisition — target is a $40M ARR logistics tech company"*
3. *"Structure an executive briefing on AI transformation for our board of directors"*
4. *"Which financial KPIs should we prioritize heading into a Series B raise?"*
5. *"Analyze the competitive moats we need to defend in a commoditizing market"*
6. *"I need to restructure my team after a 20% headcount reduction — where do I start?"*

---

## Design Decisions

- **Light theme** — professional slate/indigo palette, not dark — approachable for boardroom demos
- **No build tools** — pure HTML/CSS/JS frontend so there's nothing to compile; just run Flask
- **SSE over WebSockets** — simpler to implement for one-way streaming from server to client
- **Server-side history** — conversation history stored in Flask sessions to avoid exposing API keys
- **System prompt** — positions Claude as a senior strategy advisor, giving responses a consulting tone
