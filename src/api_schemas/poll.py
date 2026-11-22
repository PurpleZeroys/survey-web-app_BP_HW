from datetime import datetime
from typing import Any, Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator


# ─── Вспомогательные схемы ───
class QuestionOptionCreate(BaseModel):
    text: str = Field(
        ..., min_length=1, max_length=500, description="Текст варианта ответа"
    )  # позиция вопроса в опросе может быть не указана. Если не у всех вопросов указана или указана неверно, то генерация на бэкенде
    position: int | None = Field(
        None, ge=1, le=100, description="Порядок отображения варианта ответа"
    )


class QuestionCreate(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000, description="Текст вопроса")
    type: str = Field(..., pattern="^(single_choice|multiple_choice|text|scale)$")
    is_required: bool | None = None
    position: int | None = Field(None, ge=1, le=100, description="Порядок отображения вопроса")
    options: list["QuestionOptionCreate"] | None = Field(
        None, description="Варианты ответов (от 2 до 10 для choice/scale)"
    )

    @field_validator("options", mode="before")
    @classmethod
    def normalize_empty_list(cls, v: Any) -> list | None:
        # [] превращаем в None, чтобы не триггерить min_length валидацию поля
        return None if v == [] else v

    @model_validator(mode="after")
    def validate_options_consistency(self) -> "QuestionCreate":
        if self.type == "text" and self.options is not None:
            raise ValueError("Варианты не поддерживаются для текстового вопроса")

        if self.type in ("single_choice", "multiple_choice", "scale"):
            if self.options is None or len(self.options) < 2:
                raise ValueError("Для выбора/шкалы необходимо минимум 2 варианта ответов")
            if len(self.options) > 10:
                raise ValueError("Максимум 10 вариантов ответов")

        return self


class PollCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200, description="Название опроса")
    description: str | None = Field(None, max_length=2000, description="Описание опроса")
    questions: list[QuestionCreate] = Field(
        ..., min_length=1, max_length=50, description="Список вопросов"
    )
    # Опциональные настройки
    status: str | None = Field(default="draft", pattern="^(draft|active|closed)$")
    expires_at: datetime | None = Field(None, description="Дата окончания опроса")  # default null
    is_anonymous: bool | None = Field(None)  # default true
    one_response_only: bool | None = Field(None)  # default true
    poll_type: str | None = Field(None, pattern="^(corporate|client)$")  # default 'corporate'
    language: str | None = Field(None, pattern="^(ru|en)$")  # default 'ru'
    max_participants: int | None = Field(None, ge=1)  #
    show_progress: bool | None = Field(None)  # default true
    notify_on_response: bool | None = Field(None)  # default false
    generated_by_ai: bool | None = Field(None)  # default false
    target_participants: int | None = Field(None)  # default null
    # Служебные поля для связи с AI-генерацией (заполняются фронтендом)
    ai_request_session_token: str | None = Field(None, description="Токен сессии AI-генерации")
    ai_generation_prompt: str | None = Field(None, description="Исходный промпт для истории чата")
    user_edited_draft: bool = Field(
        False,
        description="Передавайте true, если пользователь менял вопросы/настройки перед сохранением",
    )

    @model_validator(mode="after")
    def validate_expires_at(self) -> "PollCreate":
        if self.expires_at:
            # Если время пришло без пояса (naive), считаем, что это время Москвы (UTC+3)
            if self.expires_at.tzinfo is None:
                self.expires_at = self.expires_at.replace(tzinfo=ZoneInfo("Europe/Moscow"))

            # Валидация в одном часовом поясе
            if self.expires_at <= datetime.now(self.expires_at.tzinfo):
                raise ValueError("Дата окончания опроса должна быть строго в будущем")

        return self


class PollCreatedResponse(BaseModel):
    id: int = Field(..., description="Уникальный идентификатор опроса")
    title: str = Field(..., description="Название опроса")
    status: str = Field(..., description="Статус опроса")
    vote_link: str = Field(..., description="Ссылка на опрос для голосования")

    class Config:
        from_attributes = True  # для совместимости с ORM-объектами, если понадобится


class OptionResponse(BaseModel):
    id: int
    text: str
    position: int
    model_config = ConfigDict(from_attributes=True)


class QuestionResponse(BaseModel):
    id: int
    text: str
    type: str
    is_required: bool
    position: int
    options: list[OptionResponse]
    model_config = ConfigDict(from_attributes=True)


class PollDetailResponse(BaseModel):
    id: int
    title: str
    description: str | None = None
    status: str
    created_at: datetime
    published_at: datetime | None = None
    expires_at: datetime | None = None
    is_anonymous: bool | None = None
    one_response_only: bool | None = None
    poll_type: str | None = None
    language: str | None = None
    max_participants: int | None = None
    show_progress: bool | None = None
    notify_on_response: bool | None = None
    questions: list[QuestionResponse]

    @computed_field
    @property
    def questions_count(self) -> int:
        return len(self.questions)

    model_config = ConfigDict(from_attributes=True)


class OptionResult(BaseModel):
    option: str = Field(..., description="Текст варианта ответа")
    option_position: int = Field(..., description="Позиция варианта ответа")
    votes: int = Field(..., description="Количество голосов")
    percentage: float = Field(..., description="Процент голосов")


class QuestionResult(BaseModel):
    question_id: int = Field(..., description="ID вопроса")
    question_text: str = Field(..., description="Текст вопроса")
    question_position: int = Field(..., description="Позиция вопроса")
    question_type: str = Field(
        default="draft",
        pattern="^(single_choice|multiple_choice|scale|text)$",
        description="Тип вопроса",
    )
    question_votes: list[OptionResult] | None = Field(
        ..., description="Словарь с подсчётом голосов"
    )
    text_answers: list[str] | None = Field(..., description="Список с текстовыми ответами")


class AverageValue(BaseModel):
    question_id: int = Field(..., description="ID вопроса")
    question_text: str = Field(..., description="Текст вопроса")
    question_position: int = Field(..., description="Позиция вопроса")
    option: str = Field(default="Среднее значение", description="Текст метрики")
    avg_value: float = Field(..., description="Среднее значение")


class PollResponse(BaseModel):
    id: int = Field(..., description="Уникальный идентификатор опроса")
    title: str = Field(..., description="Название опроса")
    options: list[str] = Field(..., description="Список вариантов")
    description: str | None = Field(None, description="Описание опроса")
    created_at: datetime = Field(..., description="Дата и время создания")
    votes: list[OptionResult] = Field(..., description="Словарь с подсчётом голосов")


class PollResultsResponse(BaseModel):
    id: int = Field(..., description="Уникальный идентификатор опроса")
    title: str = Field(..., description="Название опроса")
    description: str | None = Field(None, description="Описание опроса")
    poll_type: str | None = Field(None, pattern="^(corporate|client)$")  # default 'corporate'
    language: str | None = Field(None, pattern="^(ru|en)$")  # default 'ru'
    created_at: datetime = Field(..., description="Дата и время создания")
    total_votes: int = Field(..., description="Общее количество голосов")
    votes: list[QuestionResult] | None = Field(..., description="Словарь с подсчётом голосов")
    avg_values: list[AverageValue] | None = Field(..., description="Словарь со средними значениями")
    response_rate: float = Field(..., description="Отклик на опрос")
    avg_completion_time: float = Field(..., description="Среднее время прохождения опроса")


class PollSummary(BaseModel):
    """Краткая информация для списка опросов"""

    id: int = Field(..., description="Уникальный идентификатор опроса")
    title: str = Field(..., description="Название опроса")
    status: str = Field(..., description="Статус опроса")
    type: str = Field(..., description="Тип опроса")
    created_at: datetime = Field(..., description="Дата и время создания")
    expires_at: datetime | None = Field(default=None, description="Дата окончания опроса")
    total_votes: int = Field(..., description="Общее количество голосов")
    questions_count: int = Field(..., description="Количество вопросов в опросе")


class AnswerRequest(BaseModel):
    """Ответ на вопрос"""

    question_id: int = Field(..., description="ID вопроса")
    option_id: int | None = Field(default=None, description="ID варианта ответа")
    text_value: str | None = Field(..., description="Текст")

    class Config:
        from_attributes = True


class VoteRequest(BaseModel):
    """Тело запроса для голосования"""

    answers: list[AnswerRequest] = Field(..., description="Полученные ответы от пользователя")


class VoteResponse(BaseModel):
    """Ответ после успешного голосования"""

    poll_id: int = Field(..., description="ID опроса")
    answers_confirmed: list[AnswerRequest] = Field(
        ..., description="Потвержденные ответы от пользователя"
    )
    message: str = Field(..., description="Статусное сообщение")


class PollStatusUpdate(BaseModel):
    """Тело запроса для изменения статуса опроса"""

    status: Literal["draft", "active", "closed"] = Field(
        ..., description="Новый статус опроса (draft, active, closed)"
    )


class GeneratePollRequest(BaseModel):
    prompt: str = Field(..., min_length=10, max_length=2000, description="Описание опроса для LLM")
    poll_type: Literal["corporate", "client"] = Field(
        ..., description="Тип опроса: corporate или client"
    )
    language: Literal["ru", "en"] = Field(..., description="Язык опроса: ru или en")
    questions_count: int = Field(
        ..., ge=1, le=10, description="Точное количество вопросов для генерации"
    )
    allowed_question_types: (
        list[Literal["single_choice", "multiple_choice", "scale", "text"]] | None
    ) = Field(default_factory=lambda: ["single_choice", "multiple_choice", "scale", "text"])
    is_anonymous: bool = Field(True)
    one_response_only: bool = Field(True)
    model: str = Field(
        default="openrouter/owl-alpha",
        pattern=r"^[a-z0-9_\-\.]+/[a-z0-9_\-\.]+(:[a-z0-9-]+)?$",
        description="ID модели на OpenRouter (например, google/gemini-2.0-flash-lite:free)",
    )


class GenerateAnalyticsRequest(BaseModel):
    req: PollResultsResponse
    answers_list: list[str]
