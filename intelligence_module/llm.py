import os
from google import genai

# Using gemini-2.5-flash for fast and capable responses, with fallback to 1.5-flash
MODELS_TO_TRY = ["gemini-2.5-flash", "gemini-1.5-flash"]
MAX_RETRIES = 3
RETRY_DELAY = 1.5  # seconds

def generate_answer(prompt: str) -> str:
    """
    Send a prompt to the Gemini API.
    Assumes GEMINI_API_KEY environment variable is set.
    Includes retry logic for generic 503/429 errors and model fallbacks.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return "⚠️ Gemini API key not found. Please set the GEMINI_API_KEY environment variable."

    client = genai.Client(api_key=api_key)
    last_error = None

    for model_name in MODELS_TO_TRY:
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                if response.text:
                    return response.text.strip()
                return "⚠️ Gemini returned an empty response."
                
            except Exception as e:
                last_error = str(e)
                error_str = last_error.lower()
                
                import time
                # Check for rate limits or unavailable statuses
                if "503" in error_str or "unavailable" in error_str or "429" in error_str or "quota" in error_str:
                    print(f"[LLM] {model_name} busy (attempt {attempt}/{MAX_RETRIES}). Retrying in {RETRY_DELAY}s...")
                    time.sleep(RETRY_DELAY)
                    continue
                else:
                    # Other errors (e.g. invalid request), no point retrying this model
                    print(f"[LLM] {model_name} failed: {last_error}")
                    break
        
        # If we reach here, we exhausted retries or broke early. Loop moves to the next model.
        print(f"[LLM] Exhausted attempts for {model_name}. Falling back to next model if available...")

    return f"⚠️ LLM context generation failed. The server is under high demand right now. Last network error: {last_error}"
