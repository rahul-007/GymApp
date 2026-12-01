import datetime as dt
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, v: str) -> str:
        if len(v.encode()) > 72:
            raise ValueError("Password must be at most 72 bytes")
        return v


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: EmailStr

    model_config = {"from_attributes": True}


Experience = Literal["beginner", "some_experience", "intermediate"]
Goal = Literal["general_fitness", "build_muscle", "lose_fat", "learn_basics"]
Diet = Literal["no_preference", "vegetarian", "eggetarian", "vegan", "non_vegetarian"]
Units = Literal["metric", "imperial"]


class ProfileIn(BaseModel):
    experience_level: Experience
    goal: Goal
    diet_preference: Diet
    units: Units
    consent: bool

    @field_validator("consent")
    @classmethod
    def consent_required(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Consent is required to save your profile")
        return v


class DeleteAccountIn(BaseModel):
    password: str = Field(min_length=1, max_length=200)


class ProfileOut(BaseModel):
    experience_level: Experience
    goal: Goal
    diet_preference: Diet
    units: Units

    model_config = {"from_attributes": True}


class TopicSummary(BaseModel):
    slug: str
    title: str


class CategoryOut(BaseModel):
    slug: str
    name: str
    description: str
    topics: list[TopicSummary]


class TopicOut(BaseModel):
    slug: str
    title: str
    body: str
    category: str
    source_refs: list[dict]
    reviewed_by: str | None


class MediaOut(BaseModel):
    url: str
    license: str
    attribution: str


class ExerciseSummary(BaseModel):
    slug: str
    name: str
    phase: str
    equipment: str
    primary_muscles: list[str]
    thumbnail: str | None


class ExerciseOut(BaseModel):
    slug: str
    name: str
    category: str
    phase: str
    equipment: str
    primary_muscles: list[str]
    secondary_muscles: list[str]
    setup: str
    execution: str
    common_mistakes: str
    technique_tips: str
    safety_notes: str
    ai_filled_sections: list[str]
    source_name: str | None
    source_url: str | None
    reviewed_by: str | None
    media: list[MediaOut]


class ParseIn(BaseModel):
    text: str = Field(default="", max_length=500)
    image_base64: str | None = Field(default=None, max_length=5_500_000)
    image_mime: Literal["image/jpeg", "image/png", "image/webp"] | None = None

    @model_validator(mode="after")
    def needs_input(self):
        if len(self.text.strip()) < 2 and not self.image_base64:
            raise ValueError("Describe your meal or add a photo")
        if self.image_base64 and not self.image_mime:
            raise ValueError("Image type is required")
        return self


class FoodMatchOut(BaseModel):
    food_id: int
    name: str
    source_name: str
    energy_kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fibre_g: float


class ManualNutrients(BaseModel):
    """Per 100 g, entered by the user when no database food fits."""

    energy_kcal: float = Field(ge=0, le=900)
    protein_g: float = Field(ge=0, le=100)
    carbs_g: float = Field(ge=0, le=100)
    fat_g: float = Field(ge=0, le=100)
    fibre_g: float = Field(default=0, ge=0, le=100)


class WebSourceOut(BaseModel):
    title: str
    url: str


class ProposedItem(BaseModel):
    name: str
    quantity: float
    unit: str
    grams: float | None
    basis: Literal["direct", "measure", "estimated", "unknown"]
    match_how: Literal["alias", "similar", "none"]
    match: FoodMatchOut | None
    alternatives: list[FoodMatchOut]
    ai_estimate: ManualNutrients | None = None
    summary: str | None = None  # LLM summary of the Tavily web results for this food
    sources: list[WebSourceOut] = []
    question: str | None


class ParseOut(BaseModel):
    items: list[ProposedItem]


class PortionNutrients(BaseModel):
    """Totals for the whole portion, as shown or edited by the user."""

    energy_kcal: float = Field(ge=0, le=20000)
    protein_g: float = Field(ge=0, le=5000)
    carbs_g: float = Field(ge=0, le=5000)
    fat_g: float = Field(ge=0, le=5000)
    fibre_g: float = Field(default=0, ge=0, le=5000)


class MealItemIn(BaseModel):
    food_id: int | None = None
    name: str = Field(min_length=1, max_length=300)
    grams: float = Field(gt=0, le=5000)
    manual: ManualNutrients | None = None
    nutrients: PortionNutrients | None = None
    ai_estimate: bool = False


class MealIn(BaseModel):
    meal_type: Literal["breakfast", "lunch", "dinner", "snack", ""] = ""
    date: dt.date | None = None
    items: list[MealItemIn] = Field(min_length=1, max_length=30)


class Nutrients(BaseModel):
    energy_kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fibre_g: float


class MealItemOut(BaseModel):
    id: int
    food_id: int | None
    name: str
    grams: float
    source_label: str
    is_ai_estimate: bool
    nutrients: Nutrients


class MealOut(BaseModel):
    id: int
    meal_type: str
    eaten_at: dt.datetime
    items: list[MealItemOut]
    totals: Nutrients


class DayOut(BaseModel):
    date: dt.date
    meals: list[MealOut]
    totals: Nutrients


class DayTotal(BaseModel):
    date: dt.date
    meals: int
    totals: Nutrients


class ItemPatch(BaseModel):
    grams: float | None = Field(default=None, gt=0, le=5000)
    nutrients: PortionNutrients | None = None

    @model_validator(mode="after")
    def needs_change(self):
        if self.grams is None and self.nutrients is None:
            raise ValueError("Provide an amount or nutrition values")
        return self


class AnswerIn(BaseModel):
    kind: Literal["learn", "exercise"]
    query: str = Field(min_length=2, max_length=200)


class WebSource(BaseModel):
    title: str
    url: str


class AnswerOut(BaseModel):
    text: str
    label: str
    origin: Literal["ai", "web"] = "ai"
    sources: list[WebSource] = []


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2000)


class ChatIn(BaseModel):
    mode: Literal["library", "general", "exercise"]
    message: str = Field(min_length=2, max_length=500)
    history: list[ChatTurn] = Field(default_factory=list, max_length=20)
    exercise_slug: str | None = Field(default=None, max_length=150)

    @model_validator(mode="after")
    def exercise_needs_slug(self):
        if self.mode == "exercise" and not self.exercise_slug:
            raise ValueError("exercise_slug is required in exercise mode")
        return self


class Citation(BaseModel):
    slug: str
    title: str


class ChatOut(BaseModel):
    text: str
    mode: Literal["library", "general", "exercise"]
    badge: str
    citations: list[Citation]
    suggest_general: bool
    blocked: bool = False


class ReportIn(BaseModel):
    category: Literal["content", "ai_answer", "food_data", "bug", "other"]
    context: str = Field(default="", max_length=200)
    message: str = Field(min_length=5, max_length=1000)
