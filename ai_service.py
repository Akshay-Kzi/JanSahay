import os
import json
import requests
import re
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
MODEL_NAME = "google/gemini-2.5-flash"  # Flexible, free-tier or extremely cheap fast model

def call_ai(prompt: str) -> str:
    """
    Calls the OpenRouter API with the given prompt.
    Includes timeout handling and graceful fallback.
    """
    if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "your_openrouter_key_here":
        print("AI Service Disabled: No valid OPENROUTER_API_KEY provided.")
        return ""
        
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "HTTP-Referer": "http://localhost:8000",
        "X-Title": "JanSahay Prototype",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.2
    }
    
    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=7  # Strict 5-7 second timeout per requirements
        )
        response.raise_for_status()
        data = response.json()
        if "choices" in data and len(data["choices"]) > 0:
            return data["choices"][0]["message"]["content"]
        return ""
    except Exception as e:
        print(f"AI Service Error: {e}")
        return ""

def extract_profile_ai(text: str) -> dict:
    """
    Uses AI to extract the structured JSON profile from natural language.
    """
    prompt = f"""Extract structured JSON from the following sentence.
Return only valid JSON in this format:
{{
  "age": integer (or null),
  "state": string (or null),
  "income": integer (or null),
  "crop": string (or null),
  "land_owner": boolean
}}

Rules:
- Convert 'lakh' into numeric rupees (e.g., 1.8 lakh = 180000).
- Infer land_owner as true if not specified.
- Only return the JSON object. No markdown formatting, no explanations.

Sentence: "{text}"
"""
    result = call_ai(prompt)
    if not result:
        return None
        
    try:
        # Clean up in case there's markdown formatting
        cleaned_result = result.strip()
        if cleaned_result.startswith("```json"):
            cleaned_result = cleaned_result[7:]
        if cleaned_result.startswith("```"):
            cleaned_result = cleaned_result[3:]
        if cleaned_result.endswith("```"):
            cleaned_result = cleaned_result[:-3]
            
        data = json.loads(cleaned_result.strip())
        
        # Validate schema basics
        if not isinstance(data.get("age"), (int, type(None))): return None
        if not isinstance(data.get("state"), (str, type(None))): return None
        if not isinstance(data.get("income"), (int, type(None))): return None
        if not isinstance(data.get("crop"), (str, type(None))): return None
        
        # Ensure land_owner is boolean
        data["land_owner"] = bool(data.get("land_owner", True))
        
        return data
    except Exception as e:
        print(f"AI Profile Parsing Failed: {e}")
        return None


def generate_eligibility_explanation(profile: dict, scheme: dict) -> str:
    """
    Explains clearly why a user qualifies.
    """
    prompt = f"""This user qualifies for the scheme. Explain clearly and simply why this user qualifies for this scheme.
Be specific. Mention their income, state, and relevant eligibility criteria matching the scheme rules.
Limit response to 3-4 sentences.

User Profile: {json.dumps(profile)}
Scheme Rules: 
- Income Limit: {scheme.get('income_limit', 'None/Any')}
- Applicable States: {scheme.get('applicable_states')}
- Crop Applicability: {scheme.get('crop_applicability')}
- Requires Land Owner: {scheme.get('land_owner_required')}
"""
    explanation = call_ai(prompt)
    if explanation:
        return explanation.strip()
    return "You meet the standard income, state, and crop eligibility requirements for this scheme."


def generate_ineligibility_reason(profile: dict, scheme: dict) -> str:
    """
    Politely explains why a user does NOT qualify.
    """
    prompt = f"""This user does not qualify for the scheme because of a mismatch in criteria.

User Profile: {json.dumps(profile)}
Scheme Rules:
- Income Limit: {scheme.get('income_limit', 'None/Any')}
- Applicable States: {scheme.get('applicable_states')}
- Crop Applicability: {scheme.get('crop_applicability')}
- Requires Land Owner: {scheme.get('land_owner_required')}

Explain politely, clearly, and concisely why they are not eligible based ONLY on the mismatched data above.
Do not invent rules. Limit to 2 sentences.
"""
    reason = call_ai(prompt)
    if reason:
        return reason.strip()
    return "Your profile does not match the state, crop, land ownership, or income requirements for this scheme."


def simplify_steps(steps: list) -> list:
    """
    Rewrites application steps in simpler terms.
    """
    if not steps:
        return []
        
    prompt = f"""Rewrite the following government application steps in simple, easy-to-understand language suitable for rural farmers.
Do not change the meaning.
Keep the numbered format (ex: 1. Do this \\n 2. Do that). NO other text.

Original Steps:
{chr(10).join(steps)}
"""
    result = call_ai(prompt)
    if result:
        # Parse the numbered lines back into a list
        parsed_steps = []
        for line in result.split('\n'):
            line = line.strip()
            # Remove the number prefix if it exists to keep raw steps or keep it depending on front-end.
            # We'll strip regex '^\d+[\.\)]\s*' so it matches the original format
            clean_line = re.sub(r'^\d+[\.\)]\s*', '', line)
            if clean_line:
                parsed_steps.append(clean_line)
        
        # fallback if parsing failed entirely
        if len(parsed_steps) > 0:
            return parsed_steps
            
    return steps
