from typing import Optional
from pydantic import BaseModel
import google.generativeai as genai
import os
import re
import json
from dotenv import load_dotenv

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if GEMINI_API_KEY and GEMINI_API_KEY != "your-gemini-api-key-here":
    genai.configure(api_key=GEMINI_API_KEY)

class ReportSummary(BaseModel):
    summary: str
    hazard_type: str
    urgency_score: int

def analyze_report(caption: Optional[str], image_caption: Optional[str]) -> ReportSummary:
    """
    Given a processed caption (from text/audio) and an image caption, use Gemini to generate:
    - a one-line summary
    - hazard type (one word)
    - urgency score (1-10)
    Returns a ReportSummary object.
    """
    if not GEMINI_API_KEY or GEMINI_API_KEY == "your-gemini-api-key-here":
        print("⚠️ Gemini API key not configured - returning basic analysis")
        return ReportSummary(
            summary=caption or image_caption or "Report submitted without AI analysis",
            hazard_type="general",
            urgency_score=5
        )
    
    prompt = (
        "Given the following two captions from a disaster report, "
        "generate a one-line summary, identify the hazard type in one word, "
        "and assign an urgency score between 1 (not urgent) and 10 (extremely urgent). "
        "Return ONLY valid JSON, no extra text, no explanation. "
        "Format: {\"summary\": ..., \"hazard_type\": ..., \"urgency_score\": ...}\n"
        f"Caption: {caption}\n"
        f"Image Caption: {image_caption}"
    )

    try:
        model = genai.GenerativeModel("models/gemini-1.5-pro")
        response = model.generate_content(prompt)
        
        # Gemini sometimes wraps JSON in extra text → extract only the JSON part
        raw_output = response.candidates[0].content.parts[0].text
        match = re.search(r"\{.*\}", raw_output, re.DOTALL)
        if not match:
            raise ValueError("No JSON found in response")
        result = json.loads(match.group(0))
        return ReportSummary(**result)

    except Exception as e:
        error_msg = str(e)
        if "API_KEY_SERVICE_BLOCKED" in error_msg or "403" in error_msg:
            print("⚠️ Gemini API access blocked - returning basic analysis")
            return ReportSummary(
                summary=caption or image_caption or "Emergency report submitted",
                hazard_type="general", 
                urgency_score=5
            )
        else:
            print(f"Error parsing Gemini response: {e}\nRaw response: {response}")
            # Fallback default
            return ReportSummary(
                summary=caption or image_caption or "Report submitted",
                hazard_type="general", 
                urgency_score=5
            )

# Example usage
def _example():
    cap = (
       "Water from yesterday's rain is still collected on the service road, making it difficult for bikes and small vehicles to pass, but cars can still move slowly."
    )
    img_cap = (
        "A road with ankle-deep water, a few motorbikes parked at the side, and cars carefully driving through the puddle."
    )
    result = analyze_report(cap, img_cap)
    print(result.model_dump_json())  # ✅ Pydantic v2

if __name__ == "__main__":
    _example()
