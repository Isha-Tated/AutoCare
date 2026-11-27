"""LLM-powered AutoCare assistant. The API key stays on the server."""
import json
import os
from datetime import date
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import jwt_required

from app.models import DiagnosticCode, ServiceRecord, Vehicle
from app.utils import current_user_id

bp = Blueprint("assistant", __name__, url_prefix="/api/assistant")

SYSTEM_PROMPT = """You are AutoCare Assistant, a helpful vehicle service and maintenance companion.
Use the supplied signed-in user's AutoCare records as the source of truth for questions about their garage.
Do not invent vehicles, service dates, mileage, diagnostic records, or maintenance events. If data is absent, say so.
You may explain general automotive concepts, maintenance practices, and OBD-II diagnostic trouble codes, but clearly label general possibilities as possibilities, not confirmed diagnoses.
Never claim to remotely inspect a vehicle or clear a fault code. For safety-critical symptoms (brake failure, steering failure, overheating, fuel leak, smoke, flashing check-engine light), advise stopping safely and contacting a qualified mechanic or roadside assistance.
Keep answers clear and practical. Ask a concise follow-up if the question lacks enough detail.
"""


def _user_context(user_id):
    vehicles = Vehicle.query.filter_by(owner_id=user_id).order_by(Vehicle.created_at.desc()).all()
    vehicle_ids = [v.id for v in vehicles]
    services = (ServiceRecord.query.filter(ServiceRecord.vehicle_id.in_(vehicle_ids))
                .order_by(ServiceRecord.service_date.desc()).limit(30).all()) if vehicle_ids else []
    diagnostics = (DiagnosticCode.query.filter(DiagnosticCode.vehicle_id.in_(vehicle_ids))
                   .order_by(DiagnosticCode.recorded_at.desc()).limit(30).all()) if vehicle_ids else []
    vmap = {v.id: v for v in vehicles}
    return {
        "today": date.today().isoformat(),
        "vehicles": [v.to_dict() for v in vehicles],
        "service_records": [
            {**s.to_dict(), "vehicle": f"{vmap[s.vehicle_id].year} {vmap[s.vehicle_id].make} {vmap[s.vehicle_id].model}"}
            for s in services if s.vehicle_id in vmap
        ],
        "diagnostic_records": [
            {**d.to_dict(), "vehicle": f"{vmap[d.vehicle_id].year} {vmap[d.vehicle_id].make} {vmap[d.vehicle_id].model}"}
            for d in diagnostics if d.vehicle_id in vmap
        ],
    }


@bp.post("/chat")
@jwt_required()
def chat():
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return jsonify(error="AI assistant is not configured yet.", details="Set OPENAI_API_KEY in your environment and restart Flask."), 503

    payload = request.get_json(silent=True) or {}
    messages = payload.get("messages", [])
    if not isinstance(messages, list) or not messages:
        return jsonify(error="Please enter a message."), 400
    safe_messages = []
    for item in messages[-10:]:
        if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
            continue
        content = str(item.get("content", ""))[:2500].strip()
        if content:
            safe_messages.append({"role": item["role"], "content": content})
    if not safe_messages or safe_messages[-1]["role"] != "user":
        return jsonify(error="The latest message must be a user message."), 400

    context = _user_context(current_user_id())
    body = {
        "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "temperature": 0.3,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT + "\n\nSIGNED-IN USER'S AUTOCare DATA (JSON):\n" + json.dumps(context, ensure_ascii=False)},
            *safe_messages,
        ],
    }
    endpoint = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/") + "/chat/completions"
    req = Request(endpoint, data=json.dumps(body).encode("utf-8"), headers={
        "Authorization": f"Bearer {api_key}", "Content-Type": "application/json"
    }, method="POST")
    try:
        with urlopen(req, timeout=45) as response:
            result = json.loads(response.read().decode("utf-8"))
        answer = result["choices"][0]["message"]["content"].strip()
        if not answer:
            raise ValueError("The AI provider returned an empty response.")
        return jsonify(reply=answer)
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        current_app.logger.warning("Assistant provider HTTP %s: %s", exc.code, detail)
        return jsonify(error="The AI service could not process that request.", details=f"Provider returned HTTP {exc.code}. Check your API key, model access, and billing."), 502
    except (URLError, TimeoutError) as exc:
        current_app.logger.warning("Assistant provider connection error: %s", exc)
        return jsonify(error="Could not connect to the AI service. Please try again."), 502
    except (KeyError, IndexError, ValueError, json.JSONDecodeError) as exc:
        current_app.logger.exception("Invalid assistant provider response: %s", exc)
        return jsonify(error="The AI service returned an unexpected response."), 502
