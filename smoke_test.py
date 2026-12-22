from dotenv import load_dotenv
load_dotenv()

from model_gateway import call_model

r = call_model("lead_planning", prompt="Reply with: ok")
print("text:", r["text"])
print("provider:", r["model_provider"])
print("cost:", r["estimated_cost_usd"])