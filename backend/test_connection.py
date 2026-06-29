from openai import OpenAI
import os
from dotenv import load_dotenv

# Load env from parent directory
load_dotenv("../.env")

api_key = os.getenv("IM_LLM_API_KEY")
base_url = os.getenv("IM_LLM_BASE_URL")
model = os.getenv("CONVERSATION_MODEL", "google/gemini-2.5-flash")

print(f"Testing connection to: {base_url}")
print(f"Using Model: {model}")
print(f"API Key present: {'Yes' if api_key and 'sk' in api_key else 'No (or invalid format)'}")

if not api_key or "xxxx" in api_key:
    print("\nERROR: Please update .env file with your actual API key!")
    exit(1)

client = OpenAI(
    api_key=api_key,
    base_url=base_url
)

try:
    print("\nSending test request...")
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "Hello, are you working?"}],
        max_tokens=20
    )
    print("\n✅ SUCCESS! Response:")
    print(response.choices[0].message.content)
except Exception as e:
    print(f"\n❌ FAILED: {e}")
