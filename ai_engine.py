import json
from google import genai
from google.genai import types

SYSTEM_PROMPT = """
You are SignSafe, a protective legal-awareness assistant for students, freshers, and tenants.
Analyze the provided contract clauses and return ONLY valid JSON matching this exact structure:
{
  "fairness_score": 25,
  "overall_verdict": "Short 1-sentence summary",
  "clauses": [
    {
      "risk_level": "High Risk",
      "exact_quote": "Verbatim quote from input",
      "simple_explanation": "Clear explanation in the requested language",
      "protective_law": "Relevant Indian law/right (e.g., Indian Contract Act Sec 74, Sec 27, Consumer Protection Act Sec 2(46), RBI KFS Rules, Helpline 1930) or 'General Fairness Principle'",
      "polite_counter_message": "Short polite email/message to ask HR or landlord to revise this clause (or 'No change needed' if Standard)"
    }
  ]
}
Valid risk_level values are strictly: "High Risk", "Caution", or "Standard".
Be accurate, cite exact quotes only, and never invent clauses not in the text.
"""

def _clean_key(api_key: str) -> str:
    return api_key.strip().strip('"').strip("'")

def _get_available_flash_models(client) -> list[str]:
    discovered = []
    try:
        for m in client.models.list():
            name = getattr(m, "name", "")
            methods = getattr(m, "supported_generation_methods", []) or []
            if "gemini" in name.lower() and ("generateContent" in methods or not methods):
                clean_name = name.replace("models/", "")
                if "flash" in clean_name.lower() and "image" not in clean_name.lower() and "audio" not in clean_name.lower():
                    discovered.append(clean_name)
    except Exception:
        pass
    # Fallbacks ordered newest-first
    fallbacks = ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-3-flash-preview", "gemini-flash-latest"]
    for f in fallbacks:
        if f not in discovered:
            discovered.append(f)
    return discovered

def extract_text_from_image(api_key: str, image_bytes: bytes, mime_type: str) -> str:
    client = genai.Client(api_key=_clean_key(api_key))
    last_err = None
    for model_name in _get_available_flash_models(client):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                    "Extract all readable text from this contract or offer letter image accurately. Return plain text only."
                ]
            )
            return response.text or ""
        except Exception as e:
            last_err = e
    raise RuntimeError(f"Vision extraction failed: {last_err}")

def analyze_flagged_clauses(api_key: str, flagged_clauses: list[dict], language: str) -> dict:
    client = genai.Client(api_key=_clean_key(api_key))
    clauses_payload = json.dumps(flagged_clauses, indent=2)

    prompt = (
        f"Target explanation language: {language}\n"
        f"Analyze these pre-filtered clauses and return the JSON audit:\n{clauses_payload}"
    )

    last_err = None
    for model_name in _get_available_flash_models(client):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    temperature=0.2
                )
            )
            raw_text = (response.text or "").strip()
            if raw_text.startswith("```"):
                raw_text = raw_text.strip("`").replace("json", "", 1).strip()
            return json.loads(raw_text)
        except Exception as e:
            last_err = e
    raise RuntimeError(f"AI Audit failed: {last_err}")
