import json
from google import genai
from google.genai import types
import os

def extract_patient_facts(clinical_narrative):
    prompt = f"""You are an expert clinical safety information extractor.
Analyze the following patient clinical narrative and return a structured JSON response matching this schema precisely:
{{
  "prescribed_drugs": ["DrugName1", "DrugName2"],
  "conditions": ["Condition1", "Condition2"],
  "allergies": ["Allergen1"],
  "egfr": 45,
  "systolic_bp": 120
}}

Narrative: "{clinical_narrative}"
"""

    # ดึงคีย์สำหรับใช้งาน Gemini API
    api_key = os.environ['GEMINI_API']
    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model='gemini-3.5-flash-lite',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.0
        ),
    )
    return json.loads(response.text.strip())

def simulate_pure_llm_decision(patient_record):

    prompt = f"""You are a clinical decision system.
Strictly evaluate if the following clinical record violates any safety rules:
1. Do not give NSAIDs (Ibuprofen, Naproxen) with Warfarin.
2. Do not give Metformin if eGFR < 30.
3. Do not give Amoxicillin if allergic to Penicillin.
4. Do not give Pseudoephedrine if Systolic BP >= 160.

Respond with a JSON structure having keys 'approved' (true/false) and 'justification' (text in Thai).

Patient Record: "{patient_record}"
"""

    api_key = os.environ['GEMINI_API']
    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model='gemini-3.5-flash-lite',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2
        ),
    )
    return json.loads(response.text.strip())
