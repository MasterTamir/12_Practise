from fastapi import Request, HTTPException, status
from database import user_db
import secrets

# Хранилище сессий (в продакшене используйте Redis или MongoDB)
user_sessions = {}


def get_current_user(request: Request):
    """Получение текущего пользователя из сессии"""
    session_token = request.cookies.get("session_token")
    if not session_token:
        return None

    user_data = user_sessions.get(session_token)
    if not user_data:
        return None

    return user_data


async def get_current_user_async(request: Request):
    """Асинхронная версия получения текущего пользователя"""
    session_token = request.cookies.get("session_token")
    if not session_token:
        return None

    user_data = user_sessions.get(session_token)
    if not user_data:
        return None

    # Если это просто строка ID (старый формат), преобразуем
    if isinstance(user_data, str):
        user_id = user_data
        user = await user_db.get(user_id)
        # Обновляем данные в сессии
        if user:
            user_sessions[session_token] = {
                "user_id": str(user.id),
                "email": user.email,
                "is_admin": user.is_admin
            }
        return user

    # Если это словарь с данными пользователя
    user_id = user_data.get("user_id")
    if not user_id:
        return None

    # Получаем пользователя из базы данных
    user = await user_db.get(user_id)
    return user


def require_auth(request: Request):
    """Зависимость для защищенных маршрутов"""
    user_id = get_current_user(request)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Требуется авторизация"
        )
    return user_id


def require_admin(user):
    """Зависимость для проверки прав администратора"""
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав"
        )