
import os
from dotenv import load_dotenv
from groq import Groq

# Load credentials
load_dotenv()

# Connect to Groq
client = Groq(
    api_key=os.environ["GROQ_API_KEY"]
)

# Select our two models
models = {
    "Generation": os.environ["GROQ_GENERATION_MODEL"],
    "Judge": os.environ["GROQ_JUDGE_MODEL"]
}

# Test each model
for role, model in models.items():

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": "Reply with: FinLens LLM connected successfully!"
            }
        ]
    )

    print(f"\nRole: {role}")
    print(f"Model: {model}")
    print(f"Response: {response.choices[0].message.content}")
    print(f"Tokens used: {response.usage.total_tokens}")
