import json
import os

import groq
from fastapi import HTTPException
from groq import AsyncGroq
from pydantic import BaseModel, ValidationError

from .prompts import SYSTEM_PROMPT, build_user_prompt


class Experience(BaseModel):
    title: str = ""
    company: str = ""
    dates: str = ""
    bullets: list[str] = []


class Project(BaseModel):
    name: str = ""
    bullets: list[str] = []


class CustomizedResume(BaseModel):
    name: str = ""
    contact: str = ""
    summary: str = ""
    skills: list[str] = []
    experience: list[Experience] = []
    projects: list[Project] = []
    education: list[str] = []
    missing_keywords: list[str] = []
    match_score: int = 0


async def customize_resume(jd_text: str, resume_text: str) -> CustomizedResume:
    api_key = os.getenv("LLM_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="Server is missing LLM_API_KEY.")

    model = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
    client = AsyncGroq(api_key=api_key, timeout=60.0)

    for _ in range(2):  # one retry if the model returns bad JSON
        try:
            response = await client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": build_user_prompt(jd_text, resume_text)},
                ],
                response_format={"type": "json_object"},
                temperature=0.4,
            )
            return CustomizedResume(**json.loads(response.choices[0].message.content))
        except groq.RateLimitError:
            raise HTTPException(
                status_code=429,
                detail="AI rate limit reached. Please wait a minute and try again.",
            )
        except groq.APIStatusError as e:
            print(f"GROQ ERROR: status={e.status_code} message={e.message}", flush=True)
            raise HTTPException(
                status_code=502,
                detail="The AI service failed. Please try again.",
            )
        except groq.APIConnectionError as e:
            print(f"GROQ CONNECTION ERROR: {e}", flush=True)
            raise HTTPException(
                status_code=502,
                detail="Could not reach the AI service. Please try again.",
            )
        except (json.JSONDecodeError, ValidationError, TypeError):
            continue

    raise HTTPException(
        status_code=502,
        detail="The AI returned an invalid response. Please try again.",
    )