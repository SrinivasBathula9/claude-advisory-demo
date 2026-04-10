"""
Claude Advisory Demo — Flask Backend
A multi-model AI advisory platform powered by the Anthropic Claude API.
"""

import json
import os
import secrets
import time
from typing import Generator

import anthropic
from dotenv import load_dotenv
from flask import Flask, Response, jsonify, render_template, request, session

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", secrets.token_hex(32))

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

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
        "color": "#10B981",  # emerald
    },
    "strategic-brief": {
        "label": "Strategic Brief",
        "subtitle": "Sonnet Solo",
        "primary_model": "claude-sonnet-4-6",
        "router_model": None,
        "description": "Balanced depth and clarity",
        "input_cost_per_1m": 3.00,
        "output_cost_per_1m": 15.00,
        "color": "#6366F1",  # indigo
    },
    "expert-analysis": {
        "label": "Expert Analysis",
        "subtitle": "Opus Solo",
        "primary_model": "claude-opus-4-6",
        "router_model": None,
        "description": "Deep strategic frameworks",
        "input_cost_per_1m": 15.00,
        "output_cost_per_1m": 75.00,
        "color": "#8B5CF6",  # violet
    },
    "dual-model": {
        "label": "Dual-Model",
        "subtitle": "Haiku + Opus",
        "primary_model": "claude-opus-4-6",
        "router_model": "claude-haiku-4-5-20251001",
        "description": "Smart routing — triage then depth",
        "input_cost_per_1m": 15.00,
        "output_cost_per_1m": 75.00,
        "color": "#F59E0B",  # amber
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
# Helper functions
# ---------------------------------------------------------------------------

def calculate_cost(input_tokens: int, output_tokens: int, tier_key: str) -> float:
    """Calculate the cost in USD for a given token usage."""
    tier = MODEL_TIERS.get(tier_key, MODEL_TIERS["strategic-brief"])
    input_cost = (input_tokens / 1_000_000) * tier["input_cost_per_1m"]
    output_cost = (output_tokens / 1_000_000) * tier["output_cost_per_1m"]
    return round(input_cost + output_cost, 6)


def get_history() -> list:
    """Retrieve conversation history from the session."""
    return session.get("history", [])


def save_history(history: list) -> None:
    """Persist conversation history to the session."""
    # Keep last 20 turns to avoid session bloat
    session["history"] = history[-40:]


def stream_response(
    messages: list,
    model: str,
    tier_key: str,
    router_used: bool = False,
    router_model: str | None = None,
) -> Generator[str, None, None]:
    """Stream a Claude response as Server-Sent Events."""

    # Signal model activity to the client
    activity = {
        "type": "activity",
        "primary_model": model,
        "router_model": router_model if router_used else None,
        "tier": tier_key,
        "tier_label": MODEL_TIERS[tier_key]["label"],
        "router_used": router_used,
    }
    yield f"data: {json.dumps(activity)}\n\n"

    total_input_tokens = 0
    total_output_tokens = 0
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

        # Final usage stats
        final_msg = stream.get_final_message()
        total_input_tokens = final_msg.usage.input_tokens
        total_output_tokens = final_msg.usage.output_tokens

    cost = calculate_cost(total_input_tokens, total_output_tokens, tier_key)

    done_event = {
        "type": "done",
        "input_tokens": total_input_tokens,
        "output_tokens": total_output_tokens,
        "cost": cost,
        "full_text": full_text,
    }
    yield f"data: {json.dumps(done_event)}\n\n"


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html", tiers=MODEL_TIERS)


@app.route("/chat", methods=["POST"])
def chat():
    """Handle a chat message and stream the response."""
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
        router_used = False
        chosen_model = tier["primary_model"]
        router_model_id = tier["router_model"]

        # Dual-model: use Haiku to classify complexity first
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

                # Signal router decision
                router_event = {
                    "type": "router_decision",
                    "router_model": router_model_id,
                    "complexity": complexity,
                    "reason": classification.get("reason", ""),
                }
                yield f"data: {json.dumps(router_event)}\n\n"

                if complexity == "simple":
                    chosen_model = router_model_id  # answer with Haiku directly
                    router_used = False  # no secondary model needed
                else:
                    chosen_model = tier["primary_model"]  # escalate to Opus
                    router_used = True

            except Exception:
                # Fall back gracefully if classification fails
                chosen_model = tier["primary_model"]
                router_used = False

        yield from stream_response(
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
            # Extract full_text from done event to save to history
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
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.route("/reset", methods=["POST"])
def reset():
    """Clear the conversation history and return confirmation."""
    session.pop("history", None)
    return jsonify({"status": "ok", "message": "Session cleared"})


@app.route("/tiers", methods=["GET"])
def tiers():
    """Return model tier configuration for the frontend."""
    return jsonify(MODEL_TIERS)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("DEBUG", "false").lower() == "true"
    print(f"\n  Claude Advisory Demo running at http://localhost:{port}\n")
    app.run(host="0.0.0.0", port=port, debug=debug)
