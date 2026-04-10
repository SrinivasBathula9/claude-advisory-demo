# Claude Advisory — AI Strategy Platform Demo

An interactive web demo showcasing a multi-model AI advisory platform built on the [Anthropic Claude API](https://docs.anthropic.com). Features live streaming, smart model routing, real-time cost tracking, and a professional advisory UX.

![Claude Advisory Demo](https://img.shields.io/badge/Powered%20by-Claude%20API-6366F1?style=flat-square&logo=anthropic)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-black?style=flat-square&logo=flask)

---

## Features

- **4 advisory tiers** — Quick Insight (Haiku), Strategic Brief (Sonnet), Expert Analysis (Opus), and Dual-Model auto-routing
- **Streaming responses** via Server-Sent Events with live typing indicator
- **Smart model routing** — Haiku classifies query complexity, escalates to Opus when needed
- **Real-time cost tracker** — token counts and USD cost per call and session total
- **Model Activity panel** — live log of model calls, routing decisions, and token stats
- **Multi-turn memory** — conversation history kept server-side per session
- **Pre-loaded advisory prompts** — M&A, go-to-market, board briefings, Series B, and more
- **Professional light theme** — indigo/slate palette, no dark background

---

## Quick Start

### 1. Clone

```bash
git clone https://github.com/SrinivasBathula9/claude-advisory-demo.git
cd claude-advisory-demo
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
# Open .env and add your Anthropic API key
```

`.env` contents:
```
ANTHROPIC_API_KEY=sk-ant-...
```

> Get your API key at [console.anthropic.com](https://console.anthropic.com)

### 4. Run

```bash
python app.py
```

Open [http://localhost:5000](http://localhost:5000)

---

## Advisory Tiers

| Tier | Model | Best For |
|---|---|---|
| Quick Insight | claude-haiku-4-5 | Fast factual questions, short summaries |
| Strategic Brief | claude-sonnet-4-6 | Balanced depth — reports, analysis, planning |
| Expert Analysis | claude-opus-4-6 | Deep strategy, complex frameworks |
| Dual-Model | Haiku → Opus | Auto-routes: simple queries stay on Haiku, complex escalate to Opus |

---

## Project Structure

```
claude-advisory-demo/
├── app.py                 # Flask backend — API proxy, streaming, routing
├── requirements.txt
├── .env.example           # Safe template (never commit .env)
├── implementation.md      # Architecture and design decisions
├── templates/
│   └── index.html         # Single-page frontend
└── static/
    ├── css/styles.css     # Professional light-theme styles
    └── js/app.js          # Chat engine, SSE, cost tracking, markdown
```

---

## Security

- API keys are stored server-side only — never sent to the browser
- `.env` is in `.gitignore` and will never be committed
- Conversation history is kept in server-side Flask sessions

---

## License

MIT
