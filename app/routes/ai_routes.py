from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from groq import (
    APIConnectionError,
    APIStatusError,
    RateLimitError,
)

from app.services.ai_service import generate_ai_response

router = APIRouter(
    prefix="/api/ai",
    tags=["AI Assistant"],
)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(
        min_length=1,
        max_length=20,
    )


@router.get("/health")
async def ai_health_check():
    return {
        "success": True,
        "message": "AI Assistant API is ready.",
    }


@router.post("/chat")
async def chat_with_ai(request: ChatRequest):
    try:
        messages = [message.model_dump() for message in request.messages]

        # The latest message must be from the user.
        if messages[-1]["role"] != "user":
            raise HTTPException(
                status_code=400,
                detail="The latest message must be from the user.",
            )

        reply = await generate_ai_response(messages)

        return {
            "success": True,
            "reply": reply,
            "model": "openai/gpt-oss-120b",
        }

    except RateLimitError:
        raise HTTPException(
            status_code=429,
            detail="AI service rate limit reached. Please try again shortly.",
        )

    except APIConnectionError:
        raise HTTPException(
            status_code=503,
            detail="Unable to connect to the AI service. Please try again.",
        )

    except APIStatusError:
        raise HTTPException(
            status_code=502,
            detail="The AI service returned an error. Please try again.",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Something went wrong while generating the AI response.",
        )
