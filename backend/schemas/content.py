from pydantic import BaseModel, Field
from datetime import datetime
from typing import Literal

# Constrain content_type and tone to known values
ContentType = Literal[
    "blog_post",
    "social_media",
    "email",
    "product_description",
    "ad_copy",
]

Tone = Literal[
    "Professional",
    "Casual",
    "Enthusiastic",
    "Informative",
    "Persuasive",
    "Humorous",
]


class ContentRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=2000, description="The content generation prompt (max 2000 chars)")
    content_type: ContentType
    tone: Tone
    word_count: int = Field(..., ge=50, le=2000, description="Target word count (50-2000)")


class ContentResponse(BaseModel):
    generated_text: str


class ContentHistoryResponse(BaseModel):
    id: int
    content_type: str
    prompt: str
    generated_text: str
    tone: str
    word_count: int
    created_at: datetime

    class Config:
        from_attributes = True
