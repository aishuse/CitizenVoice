# src/agents/intent.py
import json
from src.state import AgentState
from src.llm_client import llm_client

SYSTEM_PROMPT = """You are an AI assistant for a government grievance system. Classify the citizen's feedback.

Output ONLY a JSON object with these fields:
{
    "intent": "Complaint" or "Suggestion" or "Appreciation" or "Other",
    "sentiment": "Positive" or "Neutral" or "Negative",
    "confidence": a number between 0 and 1 (how certain you are)
}

Do not add any other text or explanation."""

def extract_json(text: str) -> dict:
    """Extract JSON from LLM response (handles markdown etc.)"""
    # Remove markdown code blocks if present
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]
    return json.loads(text.strip())

def intent_agent(state: AgentState) -> AgentState:
    user_prompt = f"Citizen feedback: {state['citizen_text']}"
    
    response, latency, error = llm_client.call_with_fallback(SYSTEM_PROMPT, user_prompt)
    
    if error or not response:
        state["intent"] = "Complaint"
        state["sentiment"] = "Neutral"
        state["confidence"] = 0.5
        state["needs_review"] = True
        state["errors"].append(f"Intent agent failed: {error}")
        return state
    
    try:
        parsed = extract_json(response)
        state["intent"] = parsed.get("intent", "Other")
        state["sentiment"] = parsed.get("sentiment", "Neutral")
        state["confidence"] = parsed.get("confidence", 0.5)
    except json.JSONDecodeError as e:
        state["intent"] = "Complaint"
        state["sentiment"] = "Neutral"
        state["confidence"] = 0.4
        state["needs_review"] = True
        state["errors"].append(f"Intent agent JSON parse error: {e}")
    
    return state