"""Prompt building, Gemini API call, parsing and retry loop."""
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from validator import validate_program

load_dotenv()

KNOWLEDGE_DIR = Path(__file__).parent / "knowledge"
MAX_ATTEMPTS = 3          # attempts when the output fails validation
API_RETRIES = 3           # retries when the API itself is busy or rate limited
API_RETRY_WAIT = 20       # seconds, multiplied by the retry number

SYSTEM_INSTRUCTION = """You are an assistant that designs weekly gym training programs.
Build the program ONLY from the user's profile and the guideline documents provided.
Write all text in English.
Output ONLY one valid JSON object, with no other text and no markdown, using this structure:
{
  "summary": "1-2 sentence summary of the program",
  "split_name": "name of the split, e.g. Full Body",
  "days": [
    {
      "day": "Day 1",
      "focus": "focus of that day",
      "exercises": [
        {"name": "exercise name", "muscle": "primary muscle (one word or short phrase)", "sets": 3,
         "reps": "8-12", "rest_seconds": 90, "notes": "short technique note"}
      ]
    }
  ],
  "guidelines_used": ["names_of_guideline_documents_you_used"],
  "safety_note": "short safety note relevant to the user's profile"
}
Rules:
- The number of items in "days" must exactly equal the number of training days per week.
- "sets" and "rest_seconds" must be integers; "reps" is a string (e.g. "8-12").
- Use only exercises that fit the available equipment and avoid movements that trigger the user's injury or limitation.
- "guidelines_used" must contain the names of the guideline documents (without .txt) that you actually used.
"""


def list_sources():
    return [f.stem for f in sorted(KNOWLEDGE_DIR.glob("*.txt"))]


def load_knowledge():
    parts = []
    for f in sorted(KNOWLEDGE_DIR.glob("*.txt")):
        parts.append(f"### {f.stem}\n{f.read_text(encoding='utf-8').strip()}")
    return "\n\n".join(parts)


def build_prompt(profile, feedback=None, revision=None, previous_program=None):
    prompt = (
        "GUIDELINE DOCUMENTS:\n"
        f"{load_knowledge()}\n\n"
        "USER PROFILE:\n"
        f"- Level: {profile['level']}\n"
        f"- Goal: {profile['goal']}\n"
        f"- Training days per week: {profile['days']}\n"
        f"- Equipment: {profile['equipment']}\n"
        f"- Injuries/limitations: {profile.get('limits') or 'none'}\n"
    )
    if revision and previous_program:
        prompt += (
            "\nPREVIOUS PROGRAM:\n"
            f"{json.dumps(previous_program, ensure_ascii=False)}\n"
            f"\nUSER REVISION REQUEST: {revision}\n"
            "Revise the previous program according to the request without breaking the rules.\n"
        )
    if feedback:
        prompt += (
            "\nTHE PREVIOUS ATTEMPT FAILED VALIDATION. Fix the following problems:\n- "
            + "\n- ".join(feedback)
            + "\n"
        )
    return prompt


def _parse_json(text):
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    return json.loads(text)


def _client():
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not set in the .env file")
    return genai.Client(api_key=key)


class DailyQuotaExceeded(RuntimeError):
    """The free-tier daily request limit for this model has been reached."""


def _is_daily_quota(exc):
    text = str(exc).replace(" ", "").upper()
    return "PERDAY" in text


def _is_transient(exc):
    text = str(exc).upper()
    return any(code in text for code in ("429", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE", "OVERLOADED"))


def _call_model(client, model, prompt):
    """Call the API, waiting and retrying when it is rate limited or overloaded."""
    for retry in range(API_RETRIES + 1):
        try:
            return client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    response_mime_type="application/json",
                    temperature=0.4,
                ),
            )
        except Exception as exc:
            if _is_daily_quota(exc):
                raise DailyQuotaExceeded(
                    f"Daily free-tier quota reached for model '{model}'. "
                    "Try again tomorrow, or set a different model in .env."
                ) from exc
            if retry < API_RETRIES and _is_transient(exc):
                time.sleep(API_RETRY_WAIT * (retry + 1))
                continue
            raise


def generate_program(profile, revision=None, previous_program=None):
    """Generate a program, validating and retrying on failure.

    Returns dict: program, valid, errors, attempts, seconds, model.
    """
    model = os.getenv("GEMINI_MODEL")
    if not model:
        raise RuntimeError("GEMINI_MODEL is not set in the .env file")

    client = _client()
    sources = list_sources()
    feedback = None
    program = None
    errors = []
    start = time.time()

    for attempt in range(1, MAX_ATTEMPTS + 1):
        prompt = build_prompt(profile, feedback, revision, previous_program)
        response = _call_model(client, model, prompt)
        try:
            program = _parse_json(response.text)
        except (json.JSONDecodeError, ValueError) as exc:
            program = None
            errors = [f"Invalid JSON: {exc}"]
        else:
            errors = validate_program(program, profile, known_sources=sources)

        if not errors:
            return {
                "program": program, "valid": True, "errors": [],
                "attempts": attempt, "seconds": round(time.time() - start, 1), "model": model,
            }
        feedback = errors

    return {
        "program": program, "valid": False, "errors": errors,
        "attempts": MAX_ATTEMPTS, "seconds": round(time.time() - start, 1), "model": model,
    }
