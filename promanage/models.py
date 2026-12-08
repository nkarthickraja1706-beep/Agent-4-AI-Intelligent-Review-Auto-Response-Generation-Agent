from datetime import date
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, field_validator

class Review(BaseModel):
    model_config = ConfigDict(populate_by_name=True, str_strip_whitespace=True)
    review_id: str = Field(alias='Review ID', min_length=1, max_length=200)
    location_id: str = Field(alias='GBP Location ID', min_length=1, max_length=200)
    business: str = Field(alias='Business Name', min_length=1, max_length=200)
    brand: str = Field(alias='Brand Name', min_length=1, max_length=200)
    category: str = Field(alias='Business Category', min_length=1, max_length=200)
    text: str = Field(alias='Review Text', min_length=1, max_length=10000)
    rating: int = Field(alias='Star Rating', ge=1, le=5)
    reviewer: str = Field(alias='Reviewer Name', max_length=200)
    review_date: date = Field(alias='Review Date')

class Settings(BaseModel):
    tone: str = Field(default='Warm, professional and concise', max_length=1000)
    guidelines: str = Field(default='Acknowledge only facts in the review. Do not invent details.', max_length=4000)
    templates: str = Field(default='', max_length=4000)
    location: str = Field(default='', max_length=300)
    language: Literal['Auto', 'English', 'Tamil', 'Hindi'] = 'Auto'
    threshold: float = Field(default=0.85, ge=0, le=1)

class Analysis(BaseModel):
    sentiment: Literal['Positive', 'Negative', 'Neutral', 'Mixed']
    language: str
    context: str
    risks: list[Literal['legal', 'medical', 'financial', 'sensitive', 'injection']]

class Draft(BaseModel):
    response: str = Field(min_length=1, max_length=4000)

class Risk(BaseModel):
    safe: bool
    reasons: list[str]
