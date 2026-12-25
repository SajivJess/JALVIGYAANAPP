import os
from typing import Optional
from PIL import Image
# You need to install the Google Generative AI SDK for Gemini:
# pip install google-generativeai
import google.generativeai as genai
# Load environment variables from .env
from dotenv import load_dotenv


load_dotenv()

# Set your Gemini API key from environment variable
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

def get_image_caption(image_path: str) -> Optional[str]:
    """
    Uses Gemini model to generate a simple one-line caption for the given image.
    Returns the caption as a string, or None if failed.
    """
    if not GEMINI_API_KEY or GEMINI_API_KEY == "your-gemini-api-key-here":
        print("⚠️ Gemini API key not configured - skipping image caption generation")
        return None  # Skip captioning entirely
    
    if not os.path.exists(image_path):
        print(f"Image file not found: {image_path}")
        return None

    genai.configure(api_key=GEMINI_API_KEY)
    try:
        image = Image.open(image_path)
        # Use the working prompt-first, image-second order
        model = genai.GenerativeModel("models/gemini-1.5-pro")
        prompt = (
            "The image provided is expected to be related to a coastal region, sea, or weather. "
            "If the image is relevant, describe it in one simple line. "
            "If the image is not related to coastal, sea, or weather, respond with: 'No relevant info could be extracted from the image.'"
        )
        response = model.generate_content([prompt, image])
        caption = getattr(response, 'text', None)
        if caption:
            caption = caption.strip()
            print(f"[✓] Gemini Caption: {caption}")
            return caption
        else:
            print("[!] No text caption returned by Gemini.")
            return None  # Skip captioning
    except Exception as e:
        error_msg = str(e)
        if "API_KEY_SERVICE_BLOCKED" in error_msg or "403" in error_msg:
            print("⚠️ Gemini API access blocked - skipping image captioning")
            return None  # Skip captioning entirely
        else:
            print(f"Error generating caption: {e}")
            return None  # Skip captioning on any error

# Example usage
if __name__ == "__main__":
    # Replace 'example.jpg' with your image file path
    get_image_caption("tsunami imge.jpg")
