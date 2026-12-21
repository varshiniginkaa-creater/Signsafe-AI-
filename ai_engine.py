import json
from google import genai
from google.genai import types

SYSTEM_PROMPT = """
You are SignSafe, a protective legal-awareness assistant for students, freshers, and tenants.
Analyze the provided contract clauses and return ONLY valid JSON matching this exact structure:
{
  "fairness_score": 0-100,
  "overall_verdict": "Short 1-sentence summary",
  "clauses": [
    {
      "risk_level": "High Risk" | "Caution" | "Standard",
      "exact_quote": "Verbatim quote from input",
      "simple_explanation": "Clear explanation in the requested language",
      "protective_law": "Relevant Indian law/right (e.g., Indian Contract Act Sec 74, Sec 27, Consumer Protection Act Sec 2(46), RBI KFS Rules, Helpline 1930) or 'General Fairness Principle'",
      "polite_counter_message": "Short polite email/message to ask HR or landlord to revise this clause (or 'No change needed' if Standard)"
    }
  ]
}
Be accurate, cite exact quotes only, and never invent clauses not in the text.
"""

def extract_text_from_image(api_key: str, image_bytes: bytes, mime_type: str) -> str:
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            "Extract all readable text from this contract or offer letter image accurately. Return plain text only."
        ]
    )
    return response.text or ""

def analyze_flagged_clauses(api_key: str, flagged_clauses: list[dict], language: str) -> dict:
    client = genai.Client(api_key=api_key)
    clauses_payload = json.dumps(flagged_clauses, indent=2)

    prompt = (
        f"Target explanation language: {language}\n"
        f"Analyze these pre-filtered clauses and return the JSON audit:\n{clauses_payload}"
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            temperature=0.2
        )
    )
    return json.loads(response.text)
