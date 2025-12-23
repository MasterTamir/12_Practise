from fastapi import APIRouter, HTTPException, status, Request, Form, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse, HTMLResponse, JSONResponse
from typing import List
from beanie import PydanticObjectId
import secrets
from database import user_db
from models import User, UserRegister, UserLogin, UserUpdate
from dependencies import user_sessions, get_current_user_async, require_auth

router = APIRouter(
    prefix="/users",
    tags=["users"]
)

templates = Jinja2Templates(directory="templates")


# Страница регистрации
@router.get("/register")
async def register_page(request: Request):
    return templates.TemplateResponse(
        "register.html",
        {
            "request": request,
            "title": "Регистрация - Аренда коттеджей"
        }
    )


# Регистрация пользователя
@router.post("/register")
async def register_user(
        request: Request,
        email: str = Form(...),
        first_name: str = Form(...),
        last_name: str = Form(...),
        phone: str = Form(...),
        password: str = Form(...),
        confirm_password: str = Form(...)
):
    # Проверяем совпадение паролей
    if password != confirm_password:
        return templates.TemplateResponse(
            "register.html",
            {
                "request": request,
                "title": "Регистрация - Аренда коттеджей",
                "error": "Пароли не совпадают"
            },
            status_code=400
        )

    # Проверяем, есть ли уже пользователь с таким email
    existing_user = await user_db.find_one(email=email)
    if existing_user:
        return templates.TemplateResponse(
            "register.html",
            {
                "request": request,
                "title": "Регистрация - Аренда коттеджей",
                "error": "Пользователь с таким email уже существует"
            },
            status_code=400
        )

    # Создаем нового пользователя
    new_user = User(
        email=email,
        first_name=first_name,
        last_name=last_name,
        phone=phone
    )
    new_user.set_password(password)

    # Сохраняем в базу данных
    await user_db.save(new_user)

    # Создаем сессию
    session_token = secrets.token_hex(32)
    user_sessions[session_token] = str(new_user.id)

    # Перенаправляем в личный кабинет
    response = RedirectResponse(
        url=f"/users/dashboard/{new_user.id}",
        status_code=303
    )
    response.set_cookie(key="session_token", value=session_token, httponly=True)

    return response


# Страница входа
@router.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse(
        "login.html",
        {
            "request": request,
            "title": "Вход - Аренда коттеджей"
        }
    )


# Вход в систему
@router.post("/login")
async def login_user(
        request: Request,
        email: str = Form(...),
        password: str = Form(...)
):
    # Ищем пользователя по email
    user = await user_db.find_one(email=email)

    if not user:
        return templates.TemplateResponse(
            "login.html",
            {
                "request": request,
                "title": "Вход - Аренда коттеджей",
                "error": "Неверный email или пароль"
            },
            status_code=401
        )

    # Проверяем пароль
    if not user.check_password(password):
        return templates.TemplateResponse(
            "login.html",
            {
                "request": request,
                "title": "Вход - Аренда коттеджей",
                "error": "Неверный email или пароль"
            },
            status_code=401
        )

    # Проверяем активность
    if not user.is_active:
        return templates.TemplateResponse(
            "login.html",
            {
                "request": request,
                "title": "Вход - Аренда коттеджей",
                "error": "Пользователь заблокирован"
            },
            status_code=403
        )

    # Создаем сессию
    session_token = secrets.token_hex(32)
    user_sessions[session_token] = str(user.id)

    # Перенаправляем в личный кабинет
    response = RedirectResponse(
        url=f"/users/dashboard/{user.id}",
        status_code=303
    )
    response.set_cookie(key="session_token", value=session_token, httponly=True)

    return response


# ============ МАРШРУТЫ БЕЗ ID (для текущего пользователя) ============

# Профиль текущего пользователя (без ID)
@router.get("/profile")
async def current_user_profile(
        request: Request,
        current_user: User = Depends(get_current_user_async)
):
    """Профиль текущего пользователя"""
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)

    # Перенаправляем на профиль с ID
    return RedirectResponse(url=f"/users/profile/{current_user.id}", status_code=303)


# Дашборд текущего пользователя (без ID)
@router.get("/dashboard")
async def current_user_dashboard(
        request: Request,
        current_user: User = Depends(get_current_user_async)
):
    """Дашборд текущего пользователя"""
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)

    # Перенаправляем на дашборд с ID
    return RedirectResponse(url=f"/users/dashboard/{current_user.id}", status_code=303)


# ============ МАРШРУТЫ С ID ============

# Личный кабинет пользователя
@router.get("/dashboard/{user_id}")
async def user_dashboard(
        request: Request,
        user_id: PydanticObjectId,
        current_user: User = Depends(get_current_user_async)
):
    # Проверяем права доступа
    if not current_user or (str(current_user.id) != str(user_id) and not current_user.is_admin):
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "title": "Доступ запрещен",
                "error": "У вас нет прав для просмотра этой страницы"
            },
            status_code=403
        )

    # Получаем пользователя
    user = await user_db.get(user_id)
    if not user:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "title": "Ошибка 404",
                "error": "Пользователь не найден"
            },
            status_code=404
        )

    # Получаем бронирования пользователя
    from database import booking_db
    bookings = await booking_db.find(user_id=str(user_id))

    return templates.TemplateResponse(
        "user_dashboard.html",
        {
            "request": request,
            "title": f"Личный кабинет - {user.first_name} {user.last_name}",
            "user": user,
            "bookings": bookings
        }
    )


# Профиль пользователя
@router.get("/profile/{user_id}")
async def user_profile(
        request: Request,
        user_id: PydanticObjectId,
        current_user: User = Depends(get_current_user_async)
):
    if not current_user or (str(current_user.id) != str(user_id) and not current_user.is_admin):
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "title": "Доступ запрещен",
                "error": "У вас нет прав для просмотра этой страницы"
            },
            status_code=403
        )

    # Получаем информацию о пользователе
    if str(current_user.id) == str(user_id):
        user = current_user
    else:
        user = await user_db.get(user_id)

    if not user:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "title": "Ошибка 404",
                "error": "Пользователь не найден"
            },
            status_code=404
        )

    # Получаем бронирования пользователя
    from database import booking_db
    bookings = await booking_db.find(user_id=str(user_id))

    return templates.TemplateResponse(
        "profile.html",
        {
            "request": request,
            "title": f"Профиль - {user.first_name} {user.last_name}",
            "user": user,
            "bookings": bookings
        }
    )


# Выход из системы
@router.get("/logout")
async def logout_user(request: Request):
    session_token = request.cookies.get("session_token")
    if session_token and session_token in user_sessions:
        del user_sessions[session_token]

    response = RedirectResponse(url="/users/login", status_code=303)
    response.delete_cookie(key="session_token")
    return response


# ============ API МАРШРУТЫ ============

# API: Получить всех пользователей (только для админов)
@router.get("/api/all")
async def get_users_api(current_user: User = Depends(get_current_user_async)):
    if not current_user or not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав"
        )

    users = await user_db.get_all()
    return JSONResponse(
        status_code=200,
        content={
            "message": "Пользователи успешно получены",
            "users": [user.dict() for user in users],
            "count": len(users)
        }
    )


# API: Получить пользователя по ID
@router.get("/api/{user_id}")
async def get_user_api(
        user_id: PydanticObjectId,
        current_user: User = Depends(get_current_user_async)
):
    if not current_user or (str(current_user.id) != str(user_id) and not current_user.is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав"
        )

    user = await user_db.get(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    user_dict = user.dict()
    user_dict["id"] = str(user_dict["id"])  # Преобразуем в строку

    return JSONResponse(
        status_code=200,
        content={
            "message": "Пользователь успешно получен",
            "user": user_dict
        }
    )


# API: Обновить пользователя
@router.put("/api/{user_id}")
async def update_user_api(
        user_id: PydanticObjectId,
        user_data: UserUpdate,
        current_user: User = Depends(get_current_user_async)
):
    if not current_user or (str(current_user.id) != str(user_id) and not current_user.is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав"
        )

    updated_user = await user_db.update(user_id, user_data)
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    return JSONResponse(
        status_code=200,
        content={
            "message": "Пользователь успешно обновлен",
            "user": updated_user.dict()
        }
    )


# API: Удалить пользователя
@router.delete("/api/{user_id}")
async def delete_user_api(
        user_id: PydanticObjectId,
        current_user: User = Depends(get_current_user_async)
):
    if not current_user or not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав"
        )

    # Проверяем, есть ли активные бронирования
    from database import booking_db
    active_bookings = await booking_db.find(user_id=str(user_id), status="confirmed")

    if active_bookings:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Невозможно удалить пользователя с активными бронированиями"
        )

    deleted = await user_db.delete(user_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    return JSONResponse(
        status_code=200,
        content={"message": "Пользователь успешно удален"}
    )