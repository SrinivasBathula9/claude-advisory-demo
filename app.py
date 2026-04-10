"""
Claude Advisory Demo — Flask Backend
Supports two modes:
  - LIVE mode:  Real Anthropic Claude API calls (requires ANTHROPIC_API_KEY)
  - DEMO mode:  Pre-written streaming responses, no API key needed
"""

import json
import os
import secrets
import time
from typing import Generator

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, render_template, request, session

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", secrets.token_hex(32))

# ---------------------------------------------------------------------------
# Detect mode: DEMO if no valid API key is present
# ---------------------------------------------------------------------------
_api_key = os.getenv("ANTHROPIC_API_KEY", "")
DEMO_MODE = not _api_key or _api_key.startswith("sk-ant-...") or len(_api_key) < 20

if DEMO_MODE:
    print("\n  ⚡ Running in DEMO MODE — no API key required")
    print("     Set ANTHROPIC_API_KEY in .env to enable live Claude responses\n")
    client = None
else:
    import anthropic
    client = anthropic.Anthropic(api_key=_api_key)
    print("\n  ✓ Live mode — connected to Anthropic API\n")

# ---------------------------------------------------------------------------
# Model tier configuration
# ---------------------------------------------------------------------------
MODEL_TIERS = {
    "quick-insight": {
        "label": "Quick Insight",
        "subtitle": "Haiku Solo",
        "primary_model": "claude-haiku-4-5-20251001",
        "router_model": None,
        "description": "Rapid answers, concise guidance",
        "input_cost_per_1m": 0.80,
        "output_cost_per_1m": 4.00,
        "color": "#10B981",
    },
    "strategic-brief": {
        "label": "Strategic Brief",
        "subtitle": "Sonnet Solo",
        "primary_model": "claude-sonnet-4-6",
        "router_model": None,
        "description": "Balanced depth and clarity",
        "input_cost_per_1m": 3.00,
        "output_cost_per_1m": 15.00,
        "color": "#6366F1",
    },
    "expert-analysis": {
        "label": "Expert Analysis",
        "subtitle": "Opus Solo",
        "primary_model": "claude-opus-4-6",
        "router_model": None,
        "description": "Deep strategic frameworks",
        "input_cost_per_1m": 15.00,
        "output_cost_per_1m": 75.00,
        "color": "#8B5CF6",
    },
    "dual-model": {
        "label": "Dual-Model",
        "subtitle": "Haiku + Opus",
        "primary_model": "claude-opus-4-6",
        "router_model": "claude-haiku-4-5-20251001",
        "description": "Smart routing — triage then depth",
        "input_cost_per_1m": 15.00,
        "output_cost_per_1m": 75.00,
        "color": "#F59E0B",
    },
}

SYSTEM_PROMPT = """You are a senior strategy advisor at Claude Advisory, an elite management consulting firm.
You bring the analytical rigor of McKinsey, the commercial acuity of Goldman Sachs, and the clarity of a world-class executive coach.

Your communication style:
- Lead with the key insight or recommendation, not the preamble
- Use structured thinking: frameworks, numbered options, clear trade-offs
- Be direct and confident — executives want verdicts, not equivocation
- Tailor depth to the question: concise for quick questions, thorough for strategic ones
- Use bullet points and headers to structure complex responses
- When relevant, cite frameworks (Porter's Five Forces, MECE, BCG Matrix, etc.)

You advise on: go-to-market strategy, M&A evaluation, fundraising, organizational design,
competitive positioning, financial planning, board communications, and operational excellence."""

ROUTER_PROMPT = """You are a query classifier. Analyze the user's message and respond with a single JSON object.

Classify the query as either:
- "simple": factual questions, definitions, short tasks, basic calculations
- "complex": strategic analysis, multi-factor decisions, frameworks, planning, evaluation

Respond ONLY with valid JSON in this exact format:
{"complexity": "simple" | "complex", "reason": "one sentence explanation"}"""

# ---------------------------------------------------------------------------
# Demo mode: pre-written responses keyed by topic keywords
# ---------------------------------------------------------------------------
DEMO_RESPONSES = {
    "go-to-market": """## Go-to-Market Strategy — Mid-Market Vertical SaaS

**Bottom line:** For vertical SaaS targeting mid-market, the winning GTM is a **land-and-expand** motion anchored on a single high-pain workflow, not a full-suite pitch.

---

### Phase 1 — Land (Months 1–6)
- **ICP Definition:** 200–2,000 employee companies in your vertical, with a budget owner who feels the pain daily (ops director, finance VP, etc.)
- **Entry Point:** Solve one workflow so well that switching cost is immediate — don't sell the platform, sell the outcome
- **Sales Motion:** Product-led trial → inside sales assist → 30-day close cycle
- **Target ACV:** $18K–$60K/year (avoids enterprise procurement drag, stays above SMB churn risk)

### Phase 2 — Expand (Months 7–18)
- **Expansion triggers:** Usage thresholds, team invites, data volume
- **Upsell plays:** Adjacent workflows, additional seats, integrations
- **NRR target:** 115%+ — this is your flywheel

### Phase 3 — Market Leadership (Year 2+)
- **Community & content:** Become the knowledge hub for your vertical
- **Partnerships:** Align with the 2–3 dominant ERPs or platforms your buyers already use
- **Category creation:** Name the problem you solve before competitors do

---

### Key Risks to Mitigate
1. **Niche ceiling** — validate TAM supports $50M+ ARR before going deep
2. **Enterprise creep** — resist custom deals that bloat the product
3. **Channel dependency** — own direct before leaning on resellers

**Recommended first hire:** A VP of Sales who has sold into this vertical before, not a generalist.""",

    "acquisition": """## M&A Diligence Framework — $40M ARR Logistics Tech Target

**Verdict:** At $40M ARR, this is a material acquisition. Here's the diligence structure I'd run in parallel across four workstreams.

---

### 1. Commercial Quality (Week 1–2)
- **Revenue quality:** % recurring vs. transactional; top-10 customer concentration (red flag if >30%)
- **NRR:** Should be 110%+ for SaaS; below 100% signals churn problem
- **Sales cycle & CAC:** Are deals getting harder or easier to close?
- **Pipeline health:** 3x coverage at minimum; check conversion rates by stage

### 2. Product & Technology (Week 2–3)
- **Architecture review:** Monolith vs. microservices — assess refactor cost
- **Integration depth:** How embedded in customer workflows? (higher = lower churn)
- **Tech debt inventory:** Ask for engineering backlog age and % of sprint on maintenance
- **IP ownership:** Confirm no open-source license landmines

### 3. Financial Deep-Dive (Week 1–3)
- **Unit economics:** LTV:CAC ratio (target >3x), payback period (<18 months)
- **Burn and runway:** Understand cash consumption before the deal closes
- **Revenue recognition:** ASC 606 compliance — especially for multi-element arrangements
- **Working capital:** AR aging, deferred revenue treatment

### 4. People & Culture (Week 3–4)
- **Founder dependency:** Can the business operate without them for 6 months?
- **Key person risk:** Identify top 5 people; structure retention packages
- **Culture fit:** Misalignment here kills more integrations than bad financials

---

### Valuation Anchor
Logistics SaaS at $40M ARR typically trades at **5–9x ARR** depending on growth rate:
- >40% YoY growth → 8–9x
- 20–40% → 5–7x
- <20% → walk away or renegotiate

**Red flags that change the math:** customer concentration >25%, NRR <100%, founder as sole sales rep.""",

    "board": """## Board Briefing: AI Transformation

**Framing for the room:** Board members are not asking "what is AI?" — they're asking "what's our exposure if we get this wrong?" Lead with risk and opportunity, not technology.

---

### Recommended Structure (45-minute slot)

**Slide 1 — The Burning Platform** (5 min)
- 3 competitors who have already deployed AI in your core workflow
- Estimated cost/speed advantage they're accumulating
- One customer quote or loss reason tied to AI capability gap

**Slide 2 — Our AI Opportunity Map** (10 min)
- Map your value chain; highlight the 3 workflows with highest AI leverage
- Prioritise by: impact × feasibility × speed-to-value
- Avoid the trap of listing 20 use cases — pick 3 and own them

**Slide 3 — Proposed Investment & Roadmap** (15 min)
- 90-day quick wins (show momentum, low risk)
- 12-month strategic bets (where you're placing chips)
- 3-year vision (category positioning)
- Budget ask with ROI frame: cost reduction, revenue enablement, or both

**Slide 4 — Risk & Governance** (10 min)
- Data privacy and regulatory exposure (especially if you're in a regulated vertical)
- Build vs. buy vs. partner decision framework
- AI governance policy — who approves use cases, how do you audit outputs?

**Slide 5 — Decision Points** (5 min)
- What you need from the board: budget approval, strategic endorsement, or both
- Be explicit — boards hate ambiguous asks

---

### Tone Calibration
- **CFO:** Speak in IRR and payback periods
- **Independent directors:** Speak in competitive risk and fiduciary duty
- **Technical board member:** Give them a pre-read with detail so you don't derail the room

**One rule:** Never say "we're exploring AI." That's not a strategy. Come with a decision.""",

    "series b": """## Series B KPI Framework

**The meta-point:** Series B investors are buying a growth story with evidence. Every KPI you present must answer: *"Is this business efficient, durable, and scalable?"*

---

### Tier 1 — Non-Negotiable Metrics (must nail these)

| Metric | What Good Looks Like |
|---|---|
| ARR & YoY Growth | $8–20M ARR, 80–120% growth |
| Net Revenue Retention | >115% — proves expansion > churn |
| Gross Margin | >70% for SaaS (software only) |
| CAC Payback Period | <18 months |
| LTV:CAC Ratio | >3x |
| Burn Multiple | <1.5x (ARR added per $1 burned) |

### Tier 2 — Narrative Metrics (tell the growth story)

- **Pipeline coverage:** 3x of quarterly target — shows sales predictability
- **Sales cycle length:** Trending down = PMF strengthening
- **Logo retention:** >90% gross — even if NRR is high, logo churn signals fragility
- **Expansion revenue %:** Should be 20–30%+ of new ARR by Series B
- **Headcount efficiency:** ARR per employee ($150K+ is healthy)

### Tier 3 — Forward-Looking Signals (justify the valuation)

- **Product-qualified leads (PQLs):** Shows PLG motion working
- **Time-to-value:** How fast do new customers see ROI?
- **NPS or CSAT:** Predictor of future retention
- **Market share data:** Even directional — shows category momentum

---

### What to Prepare for Diligence
1. Cohort analysis by signup quarter — investors will build their own retention model
2. Revenue bridge: new logos + expansion - churn = net new ARR
3. Sales rep ramp data — proves repeatability of your sales motion
4. CAC by channel breakdown

**Common mistake:** Optimising for headline growth at the expense of burn multiple. Series B investors in 2024–2025 want *efficient* growth. Show both.""",

    "restructur": """## Leadership Team Restructuring After 20% Headcount Reduction

**First principle:** Speed and clarity reduce harm. The worst restructures drag on for weeks. Do it once, do it right, communicate fully.

---

### Week 1 — Diagnostic (Do This Before Any Decisions)

1. **Map your must-wins** for the next 18 months — which 3 strategic priorities can't slip?
2. **Audit role criticality** against those priorities: keep, restructure, or eliminate
3. **Identify your A-players** — they have options, and they're watching. Retain them deliberately.
4. **Assess span of control** — most over-structured orgs have too many managers per IC (aim for 5–8 direct reports per manager)

### The Announcement — Get This Right

- **One communication, one day** — no leaks, no rolling announcements
- Leaders hear first, then their teams, then company-wide
- Be explicit about what's changing and what's not — ambiguity breeds anxiety and attrition
- Give survivors a reason to stay: updated mission, clear priorities, visible path forward

### Common Mistakes to Avoid

- **Cutting too evenly across teams** — protect your highest-leverage functions, even if that means asymmetric cuts
- **Keeping layers** — if you're reducing headcount, also reduce management layers or you've just made managers less effective
- **Under-investing in communications** — surviving employees need 3x more context than you think
- **Delaying the "what's next" conversation** — survivors need a new operating model within 2 weeks or attrition spikes

### Restructured Operating Model

Post-cut, reconfigure around **fewer, clearer accountabilities**:
- Eliminate duplicate ownership (two people "responsible" for the same outcome)
- Assign explicit DRIs (directly responsible individuals) to every priority
- Reduce meeting load immediately — a leaner team can't afford the same overhead

---

**The real risk:** It's not the 20% you let go — it's the 10% who leave voluntarily in the 90 days after. Invest in your survivors.""",

    "competitive": """## Competitive Moat Analysis — Defending in a Commoditizing Market

**The core truth:** When your market commoditizes, the companies that win are the ones who moved from product differentiation to *system* differentiation before the margin compression hit.

---

### The Four Moats Worth Building

**1. Data Network Effects** (hardest to replicate)
- Does your product get smarter as more customers use it?
- Can you build proprietary datasets that competitors can't access?
- Example: pricing intelligence, demand forecasting, anomaly detection trained on your customer base

**2. Workflow Integration Depth**
- How many systems are you connected to in a customer's stack?
- How painful is it to rip you out? (measure: average integrations per customer)
- Target: become the connective tissue, not a point solution

**3. Switching Cost Engineering**
- Data portability policy: make export possible but import of historical data impossible for competitors
- Custom workflows, trained models, and institutional memory that lives in your platform
- Multi-year contracts with meaningful penalties (if your market allows)

**4. Community & Ecosystem**
- A user community that generates knowledge, templates, and peer pressure to stay
- A partner ecosystem that has economic incentive to sell and support you
- Certification programs that make your customers invested in your platform's success

---

### Prioritisation Framework

Score each moat on:
- **Time to build** (months to meaningful impact)
- **Capital required**
- **Defensibility** (how long before competitors replicate?)

In a commoditizing market, **data moats** and **workflow depth** typically win. Price and feature parity erode within 12–18 months; data advantages compound.

---

### Signals You're Losing the Moat War
- Win rate declining despite similar pricing
- Customers citing "good enough" alternatives in churn surveys
- Competitors matching your feature releases within 90 days

**Immediate action:** Interview your last 10 churned customers. The pattern will tell you which moat is failing first.""",
}

DEMO_FALLBACK = """## Advisory Response

Thank you for your question. Here's a structured perspective:

---

### Key Insight

Every strategic challenge has three dimensions worth examining: **urgency**, **importance**, and **reversibility**. Before committing resources, clarify which quadrant you're in.

### Framework for This Situation

1. **Define the decision** — What is the specific choice you need to make, and by when?
2. **Identify your constraints** — Budget, time, talent, and stakeholder alignment are the four universal limits
3. **Map the trade-offs** — There is no perfect option; the goal is the best option given your constraints
4. **Stress-test the assumptions** — What has to be true for your preferred path to succeed?

### Recommended Next Steps

- Align your leadership team on the problem definition before debating solutions
- Run a pre-mortem: "If this fails in 12 months, what was the reason?"
- Set a clear decision deadline and work backwards to the information you need

---

*This is a demo response. Connect a valid Anthropic API key in your `.env` file to enable live Claude advisory responses tailored to your specific question.*"""


def pick_demo_response(message: str) -> str:
    """Select the best pre-written response based on keywords in the message."""
    msg = message.lower()
    if any(k in msg for k in ["go-to-market", "gtm", "market entry", "saas", "vertical"]):
        return DEMO_RESPONSES["go-to-market"]
    if any(k in msg for k in ["acquisition", "m&a", "diligence", "acquire", "merger"]):
        return DEMO_RESPONSES["acquisition"]
    if any(k in msg for k in ["board", "briefing", "directors", "executive brief"]):
        return DEMO_RESPONSES["board"]
    if any(k in msg for k in ["series b", "fundrais", "kpi", "metrics", "raise"]):
        return DEMO_RESPONSES["series b"]
    if any(k in msg for k in ["restructur", "headcount", "layoff", "reduction", "reorg"]):
        return DEMO_RESPONSES["restructur"]
    if any(k in msg for k in ["competitive", "moat", "commodit", "competition", "defend"]):
        return DEMO_RESPONSES["competitive"]
    return DEMO_FALLBACK


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def calculate_cost(input_tokens: int, output_tokens: int, tier_key: str) -> float:
    tier = MODEL_TIERS.get(tier_key, MODEL_TIERS["strategic-brief"])
    input_cost = (input_tokens / 1_000_000) * tier["input_cost_per_1m"]
    output_cost = (output_tokens / 1_000_000) * tier["output_cost_per_1m"]
    return round(input_cost + output_cost, 6)


def get_history() -> list:
    return session.get("history", [])


def save_history(history: list) -> None:
    session["history"] = history[-40:]


def estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 chars per token."""
    return max(1, len(text) // 4)


# ---------------------------------------------------------------------------
# Demo mode streaming (no API key needed)
# ---------------------------------------------------------------------------

def stream_demo_response(
    user_message: str,
    tier_key: str,
    is_dual_model: bool = False,
) -> Generator[str, None, None]:
    """Stream a pre-written response character-by-character to simulate real streaming."""

    tier = MODEL_TIERS[tier_key]
    primary_model = tier["primary_model"]

    # Simulate router decision for dual-model
    if is_dual_model:
        time.sleep(0.4)  # simulate Haiku classification latency
        router_event = {
            "type": "router_decision",
            "router_model": "claude-haiku-4-5-20251001",
            "complexity": "complex",
            "reason": "Strategic question requires deep analysis — escalating to Opus",
        }
        yield f"data: {json.dumps(router_event)}\n\n"
        time.sleep(0.3)

    # Signal model activity
    activity = {
        "type": "activity",
        "primary_model": primary_model,
        "router_model": "claude-haiku-4-5-20251001" if is_dual_model else None,
        "tier": tier_key,
        "tier_label": tier["label"],
        "router_used": is_dual_model,
    }
    yield f"data: {json.dumps(activity)}\n\n"

    # Pick and stream the response
    response_text = pick_demo_response(user_message)
    chunk_size = 4  # characters per chunk (controls streaming speed feel)
    delay = 0.012   # seconds between chunks

    full_text = ""
    for i in range(0, len(response_text), chunk_size):
        chunk = response_text[i : i + chunk_size]
        full_text += chunk
        yield f"data: {json.dumps({'type': 'delta', 'text': chunk})}\n\n"
        time.sleep(delay)

    # Simulate token counts and cost
    input_tokens = estimate_tokens(user_message) + 350  # system prompt overhead
    output_tokens = estimate_tokens(full_text)
    cost = calculate_cost(input_tokens, output_tokens, tier_key)

    done_event = {
        "type": "done",
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost": cost,
        "full_text": full_text,
    }
    yield f"data: {json.dumps(done_event)}\n\n"


# ---------------------------------------------------------------------------
# Live mode streaming (real Anthropic API)
# ---------------------------------------------------------------------------

def stream_live_response(
    messages: list,
    model: str,
    tier_key: str,
    router_used: bool = False,
    router_model: str | None = None,
) -> Generator[str, None, None]:
    """Stream a real Claude response as Server-Sent Events."""

    activity = {
        "type": "activity",
        "primary_model": model,
        "router_model": router_model if router_used else None,
        "tier": tier_key,
        "tier_label": MODEL_TIERS[tier_key]["label"],
        "router_used": router_used,
    }
    yield f"data: {json.dumps(activity)}\n\n"

    full_text = ""
    with client.messages.stream(
        model=model,
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=messages,
    ) as stream:
        for text_delta in stream.text_stream:
            full_text += text_delta
            yield f"data: {json.dumps({'type': 'delta', 'text': text_delta})}\n\n"

        final_msg = stream.get_final_message()
        input_tokens = final_msg.usage.input_tokens
        output_tokens = final_msg.usage.output_tokens

    cost = calculate_cost(input_tokens, output_tokens, tier_key)
    yield f"data: {json.dumps({'type': 'done', 'input_tokens': input_tokens, 'output_tokens': output_tokens, 'cost': cost, 'full_text': full_text})}\n\n"


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html", tiers=MODEL_TIERS, demo_mode=DEMO_MODE)


@app.route("/mode")
def mode():
    return jsonify({"demo": DEMO_MODE})


@app.route("/chat", methods=["POST"])
def chat():
    body = request.get_json(force=True)
    user_message = (body.get("message") or "").strip()
    tier_key = body.get("mode", "strategic-brief")

    if not user_message:
        return jsonify({"error": "Message cannot be empty"}), 400

    if tier_key not in MODEL_TIERS:
        tier_key = "strategic-brief"

    tier = MODEL_TIERS[tier_key]
    history = get_history()
    history.append({"role": "user", "content": user_message})

    def generate():
        # ── DEMO MODE ──────────────────────────────────────────────────────
        if DEMO_MODE:
            yield from stream_demo_response(
                user_message=user_message,
                tier_key=tier_key,
                is_dual_model=(tier["router_model"] is not None),
            )
            return

        # ── LIVE MODE ──────────────────────────────────────────────────────
        router_used = False
        chosen_model = tier["primary_model"]
        router_model_id = tier["router_model"]

        if router_model_id:
            try:
                classification_resp = client.messages.create(
                    model=router_model_id,
                    max_tokens=128,
                    system=ROUTER_PROMPT,
                    messages=[{"role": "user", "content": user_message}],
                )
                raw = classification_resp.content[0].text.strip()
                classification = json.loads(raw)
                complexity = classification.get("complexity", "complex")

                router_event = {
                    "type": "router_decision",
                    "router_model": router_model_id,
                    "complexity": complexity,
                    "reason": classification.get("reason", ""),
                }
                yield f"data: {json.dumps(router_event)}\n\n"

                if complexity == "simple":
                    chosen_model = router_model_id
                    router_used = False
                else:
                    chosen_model = tier["primary_model"]
                    router_used = True

            except Exception:
                chosen_model = tier["primary_model"]
                router_used = False

        yield from stream_live_response(
            messages=history,
            model=chosen_model,
            tier_key=tier_key,
            router_used=router_used,
            router_model=router_model_id if router_used else None,
        )

    def generate_and_save():
        full_text = ""
        for chunk in generate():
            yield chunk
            if chunk.startswith("data: "):
                try:
                    payload = json.loads(chunk[6:])
                    if payload.get("type") == "done":
                        full_text = payload.get("full_text", "")
                except Exception:
                    pass

        if full_text:
            history.append({"role": "assistant", "content": full_text})
            save_history(history)

    return Response(
        generate_and_save(),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.route("/reset", methods=["POST"])
def reset():
    session.pop("history", None)
    return jsonify({"status": "ok"})


@app.route("/tiers", methods=["GET"])
def tiers():
    return jsonify(MODEL_TIERS)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("DEBUG", "false").lower() == "true"
    print(f"  Claude Advisory Demo → http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=debug)
