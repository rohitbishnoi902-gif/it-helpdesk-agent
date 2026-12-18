"""Check that your key works and list the model names you can use."""
import os

from dotenv import load_dotenv
from openai import OpenAI

from helpdesk.llm import DEFAULT_URL

load_dotenv()
key = os.getenv("LLM_API_KEY")
if not key:
    raise SystemExit("LLM_API_KEY is empty. Open the .env file and paste your key.")

client = OpenAI(api_key=key, base_url=os.getenv("LLM_BASE_URL", DEFAULT_URL), timeout=30)

try:
    names = sorted(m.id for m in client.models.list())
    print("Models you can use (copy one into LLM_MODEL):")
    for name in names:
        print("  ", name)
except Exception as error:
    print("Could not list models:", error)

model = os.getenv("LLM_MODEL")
if model:
    try:
        reply = client.chat.completions.create(
            model=model, messages=[{"role": "user", "content": "Say hello in 3 words."}])
        print("Test call to", model, "->", reply.choices[0].message.content)
    except Exception as error:
        print("Test call failed:", error)
else:
    print("LLM_MODEL is empty. Pick a name from the list above and put it in .env")
