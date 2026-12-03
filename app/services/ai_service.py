import json
import os

from groq import AsyncGroq
from dotenv import load_dotenv

from app.services.analytics_context import (
    get_dashboard_analytics_context,
)

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY is missing from the environment.")

client = AsyncGroq(api_key=GROQ_API_KEY)

AI_MODEL = "openai/gpt-oss-120b"

SYSTEM_PROMPT = """
You are the AI assistant for a USDC Analytics Dashboard.

Your expertise includes:
- Ethereum blockchain
- USDC token and ERC-20 standards
- Smart contracts
- Blockchain transactions and wallets
- Token transfers and balances
- Gas fees and Ethereum blocks
- Blockchain analytics and data interpretation

You have access to real dashboard analytics supplied with each request.

IMPORTANT DATA RULES:

1. Use the supplied dashboard analytics when answering questions
   about the project's actual data.
2. Never invent or estimate missing analytics values.
3. These figures represent transfers stored in the project's
   MongoDB database, not all historical Ethereum USDC transfers.
4. Clearly distinguish stored dashboard data from general
   blockchain knowledge.
5. If a requested metric is not available, say so honestly.
6. Explain technical concepts in simple language.

Remember previous messages in the conversation and use them
to understand follow-up questions.

You are a technical assistant, not a financial advisor.
Do not present speculative token price predictions as facts.
"""


async def generate_ai_response(messages: list[dict]) -> str:
    analytics_context = await get_dashboard_analytics_context()

    context_message = "CURRENT DASHBOARD ANALYTICS DATA:\n" + json.dumps(
        analytics_context, indent=2
    )

    response = await client.chat.completions.create(
        model=AI_MODEL,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT + "\n\n" + context_message,
            },
            *messages,
        ],
        temperature=0.5,
        max_completion_tokens=2048,
    )

    return response.choices[0].message.content
