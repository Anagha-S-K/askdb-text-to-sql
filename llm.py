import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"), http_options=types.HttpOptions(timeout=60000),) #60secs timeout
MODEL = os.getenv("MODEL_NAME") #loading the model
RETRYABLE = (429, 500, 503, 504) 


def ask_llm(contents, system=None, temperature=0.4, max_retries=3, schema=None):
    config = types.GenerateContentConfig(system_instruction=system, temperature=temperature, response_mime_type="application/json" if schema else None, response_schema=schema)

    for attempt in range(max_retries+1):
    
        try:
            response=client.models.generate_content(model=MODEL, contents=contents, config=config)
            return response.parsed if schema else response.text
        except errors.APIError as e:
            if e.code not in RETRYABLE or attempt == max_retries:
                raise
            wait = 2 ** attempt
            print(f"[retry {attempt + 1}] error {e.code}, waiting {wait}s")
            time.sleep(wait)



if __name__ == "__main__":
    print(ask_llm("Say hello in five words."))