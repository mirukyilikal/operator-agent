from dotenv import load_dotenv
load_dotenv()

from model_gateway import call_gemini, call_groq, call_openrouter

print("Gemini:", call_gemini("Reply with the single word: ok")["text"])
print("Groq:", call_groq([{"role": "user", "content": "Reply with: ok"}])["text"])
print("OpenRouter:", call_openrouter([{"role": "user", "content": "Reply with: ok"}])["text"])