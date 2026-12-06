import json
import logging
import os

from fastapi import HTTPException
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field, ValidationError

from .prompts import SYSTEM_PROMPT, build_user_prompt

logger = logging.getLogger(__name__)


class Experience(BaseModel):
    title: str = ""
    company: str = ""
    dates: str = ""
    bullets: list[str] = Field(default_factory=list)


class Project(BaseModel):
    name: str = ""
    bullets: list[str] = Field(default_factory=list)


class CustomizedResume(BaseModel):
    name: str = ""
    contact: str = ""
    summary: str = ""
    skills: list[str] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    match_score: int = 0


async def customize_resume(jd_text: str, resume_text: str) -> CustomizedResume:
    api_key = os.getenv("LLM_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="Server is missing LLM_API_KEY.")

    model = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite")
    client = genai.Client(api_key=api_key)
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        response_mime_type="application/json",
        temperature=0.4,
    )

    for attempt in range(2):  # one retry if the model returns bad JSON
        try:
            response = await client.aio.models.generate_content(
                model=model,
                contents=build_user_prompt(jd_text, resume_text),
                config=config,
            )
            return CustomizedResume(**json.loads(response.text))
        except errors.APIError as e:
            message = str(e).replace(api_key, "[REDACTED]")
            logger.error(
                "Gemini API request failed (model=%s, code=%s): %s",
                model,
                e.code,
                message,
            )
            if e.code == 429:
                raise HTTPException(
                    status_code=429,
                    detail="AI rate limit reached. Please wait a minute and try again.",
                )
            raise HTTPException(
                status_code=502,
                detail="The AI service failed. Please try again.",
            )
        except (json.JSONDecodeError, ValidationError, TypeError) as e:
            logger.warning(
                "Gemini returned an invalid resume response (model=%s, attempt=%s, error=%s)",
                model,
                attempt + 1,
                type(e).__name__,
            )
            continue

    raise HTTPException(
        status_code=502,
        detail="The AI returned an invalid response. Please try again.",
    )