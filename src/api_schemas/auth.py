from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserRegister(BaseModel):
    """Данные для регистрации нового пользователя"""

    email: EmailStr = Field(..., description="E-mail пользователя")
    password: str = Field(..., min_length=6, max_length=30, description="Пароль пользователя")
    confirmed_password: str = Field(
        ..., min_length=6, max_length=30, description="Подтверждённый пароль"
    )
    first_name: str | None = Field(None, description="Имя")
    last_name: str | None = Field(None, description="Фамилия")
    company_name: str | None = Field(None, description="Компания")
    position: str | None = Field(None, description="Должность")
    phone: str | None = Field(None, description="Телефон")
    interface_language: str | None = Field("ru", description="Язык интерфейса")
    avatar_url: str | None = Field(None, description="Ссылка на аватар")

    @field_validator("password")
    @classmethod
    def password_not_null(cls, v: str) -> str:
        """Явная проверка: пароль не None и не пустая строка"""
        if not v or not v.strip():
            raise ValueError("Пароль не может быть пустым")
        if len(v.strip()) < 6:
            raise ValueError("Пароль должен содержать минимум 6 символов")
        if len(v) > 30:
            raise ValueError("Пароль не длиннее 30 символов")
        return v

    model_config = ConfigDict(from_attributes=True)


class UserLogin(BaseModel):
    """Данные для входа"""

    email: str = Field(..., description="E-mail пользователя")
    password: str = Field(..., min_length=6, max_length=30, description="Пароль")


class UserResponse(BaseModel):
    """Информация о текущем пользователе"""

    email: EmailStr = Field(..., description="E-mail пользователя")
    created_at: datetime = Field(..., description="Время регистрации пользователя")
    id: int | None = Field(..., description="ID пользователя")
    first_name: str | None = Field(None, description="Имя")
    last_name: str | None = Field(None, description="Фамилия")
    company_name: str | None = Field(None, description="Компания")
    position: str | None = Field(None, description="Должность")
    phone: str | None = Field(None, description="Телефон")
    avatar_url: str | None = Field(None, description="Ссылка на аватар")
    interface_language: str | None = Field("ru", description="Язык интерфейса")
    role: str | None

    class Config:
        from_attributes = True


class AccessToken(BaseModel):
    """Ответ с токеном доступа"""

    access_token: str = Field(..., description="JWT токен")
    token_type: str = Field(default="access", description="Тип токена")
    user_email: str = Field(..., description="E-mail владельца токена")


class RefreshToken(BaseModel):
    """Ответ с токеном обновления"""

    refresh_token: str = Field(..., description="JWT токен")
    token_type: str = Field(default="refresh", description="Тип токена")
    user_email: str = Field(..., description="E-mail владельца токена")


class AuthToken(BaseModel):
    """Ответ с токенами"""

    access_token: AccessToken = Field(..., description="Access токен")
    refresh_token: RefreshToken = Field(..., description="Refresh токен")


class ForgotPasswordRequest(BaseModel):
    """Запрос для восстановления пароля"""

    email: EmailStr = Field(..., description="E-mail пользователя")


class ResetPasswordLink(BaseModel):
    """Ответ со ссылкой для сброса пароля"""

    link: str | None = Field(..., description="Ссылка для восстановления пароля")


class ResetPasswordRequest(BaseModel):
    """Запрос с отправкой нового пароля"""

    new_password: str = Field(..., min_length=6, max_length=30, description="Новый пароль")


class UserChangedData(BaseModel):
    """Запрос с новыми данными пользователя"""

    email: EmailStr | None = Field(..., description="E-mail пользователя")
    first_name: str | None = Field(None, description="Имя")
    last_name: str | None = Field(None, description="Фамилия")
    company_name: str | None = Field(None, description="Компания")
    position: str | None = Field(None, description="Должность")
    phone: str | None = Field(None, description="Телефон")
    avatar_url: str | None = Field(None, description="Ссылка на аватар")
    interface_language: str | None = Field("ru", description="Язык интерфейса")

    class Config:
        from_attributes = True


class ChangedPassword(BaseModel):
    """Запрос с новым паролем"""

    password: str = Field(..., min_length=6, max_length=30, description="Пароль пользователя")
    confirmed_password: str = Field(
        ..., min_length=6, max_length=30, description="Подтверждённый пароль"
    )

    @field_validator("password")
    @classmethod
    def password_not_null(cls, v: str) -> str:
        """Явная проверка: пароль не None и не пустая строка"""
        if not v or not v.strip():
            raise ValueError("Пароль не может быть пустым")
        if len(v.strip()) < 6:
            raise ValueError("Пароль должен содержать минимум 6 символов")
        if len(v) > 30:
            raise ValueError("Пароль не длиннее 30 символов")
        return v

    model_config = ConfigDict(from_attributes=True)
