"""Сервис интеграции с LLM через OpenRouter (OpenAI-совместимый API).

Отличия от прежней версии:
- конфигурация из src.core.config (без os.getenv на уровне модуля);
- logging вместо print;
- типизированные исключения openai вместо разбора текста ошибки;
- создание сервиса через FastAPI-зависимость (Depends), а не при импорте.
"""

import json
import logging
from typing import Any

import httpx
from fastapi import HTTPException
from openai import APIError, APITimeoutError, AsyncOpenAI, AuthenticationError

from src.api_schemas.ai import LLMRequestParams, LLMResponse
from src.core.config import settings

logger = logging.getLogger(__name__)

# Модель-роутер: может переключиться на модель без поддержки tools,
# поэтому для неё tool calling не используем.
MODELS_WITHOUT_TOOLS = frozenset({"openrouter/free"})


class ApiLLMService:
    """Сервис для интеграции с API LLM."""

    def __init__(self, api_key: str, base_url: str = settings.OPENROUTER_BASE_URL) -> None:
        """
        Args:
            api_key: API-ключ OpenRouter.
            base_url: базовый URL API.
        """
        self.base_url = base_url
        self.client = AsyncOpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=60.0,
            default_headers={
                "HTTP-Referer": settings.PUBLIC_API_URL,
                "X-Title": "Poll App",
            },
        )
        # Кэш проверки поддержки tool calling по моделям
        self._tools_cache: dict[str, bool] = {}

    async def _supports_tool_calling(self, model: str) -> bool:
        """Проверяет, поддерживает ли модель tool calling (с кэшем)."""
        if model in self._tools_cache:
            return self._tools_cache[model]

        if model in MODELS_WITHOUT_TOOLS:
            self._tools_cache[model] = False
            return False

        supports = False
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.get(f"{self.base_url}/models")
                if response.status_code == 200:
                    for m in response.json().get("data", []):
                        if m.get("id") == model:
                            params = m.get("supported_parameters", [])
                            supports = "tools" in params and "tool_choice" in params
                            break
        except httpx.HTTPError:
            logger.exception("Не удалось проверить поддержку tool calling для %s", model)

        # По умолчанию False — безопасный вариант
        self._tools_cache[model] = supports
        return supports

    async def generate_response(
        self,
        params: LLMRequestParams,
        system_prompt: str | None = None,
        timeout: int = 60,
    ) -> LLMResponse:
        """Отправка запроса к LLM.

        Args:
            params: параметры запроса.
            system_prompt: системный промпт.
            timeout: таймаут запроса в секундах.

        Returns:
            Ответ модели (текст или структурированные данные).

        Raises:
            HTTPException: 504 при таймауте, 401 при ошибке аутентификации,
                503 при прочих ошибках LLM API.
        """
        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": params.prompt})

        request_body: dict[str, Any] = {
            "model": params.model,
            "messages": messages,
            "temperature": params.temperature,
            "max_tokens": params.max_tokens,
            "top_p": params.top_p,
            "frequency_penalty": params.frequency_penalty,
            "presence_penalty": params.presence_penalty,
        }

        # Опциональные параметры добавляем только если заданы
        for name in ("stop", "response_format", "seed", "top_k", "repetition_penalty"):
            value = getattr(params, name, None)
            if value is not None:
                request_body[name] = value

        use_tools = params.response_model is not None and await self._supports_tool_calling(
            params.model
        )

        if use_tools:
            request_body["tools"] = [
                {
                    "type": "function",
                    "function": params.response_model.model_json_schema(),
                }
            ]
            request_body["tool_choice"] = {
                "type": "function",
                "function": {"name": params.response_model.__name__},
            }

        try:
            response = await self.client.chat.completions.create(**request_body, timeout=timeout)
        except APITimeoutError as e:
            logger.warning("Таймаут запроса к LLM (%s c)", timeout)
            raise HTTPException(
                status_code=504,
                detail=f"LLM request timeout after {timeout} seconds",
            ) from e
        except AuthenticationError as e:
            logger.error("Ошибка аутентификации OpenRouter")
            raise HTTPException(
                status_code=401,
                detail="OpenRouter authentication failed",
            ) from e
        except APIError as e:
            logger.exception("Ошибка LLM API")
            raise HTTPException(
                status_code=503,
                detail=f"LLM request failed: {e.message}",
            ) from e

        usage = response.usage.model_dump() if response.usage else {}

        if use_tools:
            tool_call = response.choices[0].message.tool_calls[0]
            arguments = json.loads(tool_call.function.arguments)
            structured_obj = params.response_model(**arguments)
            return LLMResponse(
                content=None,
                model=response.model,
                finish_reason=response.choices[0].finish_reason,
                usage=usage,
                structured_data=structured_obj,
            )

        return LLMResponse(
            content=response.choices[0].message.content,
            model=response.model,
            finish_reason=response.choices[0].finish_reason,
            usage=usage,
        )

    async def generate_ai(
        self,
        params: LLMRequestParams,
        system_prompt: str | None = None,
        timeout: int = 60,
    ) -> dict[str, Any] | str | None:
        """Генерация ответа; при response_format=json_object возвращает распарсенный JSON."""
        response = await self.generate_response(params, system_prompt, timeout)

        if params.response_format != {"type": "json_object"}:
            return response.content

        content = (response.content or "").strip()
        # Убираем markdown-обёртку ```json ... ```, если модель её добавила
        if content.startswith("```json"):
            content = content[7:]
        elif content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]

        try:
            return json.loads(content.strip())
        except json.JSONDecodeError as e:
            logger.warning("LLM вернула невалидный JSON: %s", response.content)
            raise HTTPException(
                status_code=500,
                detail=(f"Ошибка парсинга ответа как JSON: {e}. Получено: {response.content}"),
            ) from e


def get_llm_service() -> ApiLLMService:
    """FastAPI-зависимость: создаёт экземпляр сервиса.

    Использование в роутере:
        @router.post("/...")
        async def handler(llm: ApiLLMService = Depends(get_llm_service)):
            ...
    """
    return ApiLLMService(api_key=settings.OPENROUTER_API_KEY)
