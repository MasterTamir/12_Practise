from fastapi import APIRouter, HTTPException, status, Request, Form, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse, JSONResponse
from datetime import date, datetime, timedelta
from typing import List
from beanie import PydanticObjectId  # Правильный импорт
from database import booking_db, cottage_db, user_db
from models import Booking, BookingCreate
from dependencies import get_current_user_async

router = APIRouter(
    prefix="/bookings",
    tags=["bookings"]
)

templates = Jinja2Templates(directory="templates")


# Страница бронирования
@router.get("/new/{cottage_id}")
async def booking_page(
        request: Request,
        cottage_id: PydanticObjectId,  # Исправлено: PydanticObjectId вместо PyObjectId
        current_user=Depends(get_current_user_async)
):
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)

    cottage = await cottage_db.get(cottage_id)
    if not cottage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Коттедж не найден"
        )

    return templates.TemplateResponse(
        "booking.html",
        {
            "request": request,
            "cottage": cottage,
            "user": current_user,
            "title": f"Бронирование {cottage.title}",
            "min_date": (date.today() + timedelta(days=1)).isoformat(),
            "max_date": (date.today() + timedelta(days=365)).isoformat()
        }
    )


# Создание бронирования
@router.post("/create")
async def create_booking(
        request: Request,
        cottage_id: PydanticObjectId = Form(...),  # Исправлено
        check_in: str = Form(...),
        check_out: str = Form(...),
        current_user=Depends(get_current_user_async)
):
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)

    # Преобразуем даты
    check_in_date = datetime.strptime(check_in, "%Y-%m-%d").date()
    check_out_date = datetime.strptime(check_out, "%Y-%m-%d").date()

    # Валидация дат
    if check_in_date >= check_out_date:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"message": "Дата заезда должна быть раньше даты выезда"}
        )

    if check_in_date < date.today():
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"message": "Нельзя бронировать на прошедшие даты"}
        )

    # Проверяем доступность коттеджа
    cottage = await cottage_db.get(cottage_id)
    if not cottage:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"message": "Коттедж не найден"}
        )

    if not cottage.is_available:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"message": "Коттедж временно недоступен для бронирования"}
        )

    # Проверяем, нет ли пересекающихся бронирований
    existing_bookings = await booking_db.find(
        cottage_id=str(cottage_id),
        status__in=["pending", "confirmed"]
    )

    for booking in existing_bookings:
        if not (check_out_date <= booking.check_in or check_in_date >= booking.check_out):
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"message": "Коттедж уже забронирован на выбранные даты"}
            )

    # Рассчитываем стоимость
    nights = (check_out_date - check_in_date).days
    total_price = cottage.price_per_night * nights

    # Создаем бронирование
    new_booking = Booking(
        cottage_id=str(cottage_id),
        user_id=str(current_user.id),
        check_in=check_in_date,
        check_out=check_out_date,
        total_price=total_price,
        status="pending"
    )

    await booking_db.save(new_booking)

    return templates.TemplateResponse(
        "booking_success.html",
        {
            "request": request,
            "booking": new_booking,
            "cottage": cottage,
            "nights": nights,
            "title": "Бронирование успешно создано"
        }
    )


# API: Получить все бронирования пользователя
@router.get("/api/user/{user_id}")
async def get_user_bookings(
        user_id: PydanticObjectId,  # Исправлено
        current_user=Depends(get_current_user_async)
):
    if not current_user or (str(current_user.id) != str(user_id) and not current_user.is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав"
        )

    bookings = await booking_db.find(user_id=str(user_id))

    # Получаем информацию о коттеджах для каждого бронирования
    bookings_with_details = []
    for booking in bookings:
        cottage = await cottage_db.get(booking.cottage_id)
        user = await user_db.get(booking.user_id)
        booking_dict = booking.dict()
        booking_dict["cottage_title"] = cottage.title if cottage else "Неизвестный коттедж"
        booking_dict["user_name"] = f"{user.first_name} {user.last_name}" if user else "Неизвестный пользователь"
        bookings_with_details.append(booking_dict)

    return JSONResponse(
        status_code=200,
        content={
            "message": "Бронирования пользователя успешно получены",
            "bookings": bookings_with_details,
            "count": len(bookings)
        }
    )


# API: Получить все бронирования (для администраторов)
@router.get("/api/all")
async def get_all_bookings(current_user=Depends(get_current_user_async)):
    if not current_user or not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Только администраторы могут просматривать все бронирования"
        )

    bookings = await booking_db.get_all()

    # Получаем дополнительную информацию
    bookings_with_details = []
    for booking in bookings:
        cottage = await cottage_db.get(booking.cottage_id)
        user = await user_db.get(booking.user_id)
        booking_dict = booking.dict()
        booking_dict["cottage_title"] = cottage.title if cottage else "Неизвестный коттедж"
        booking_dict["user_name"] = f"{user.first_name} {user.last_name}" if user else "Неизвестный пользователь"
        bookings_with_details.append(booking_dict)

    return JSONResponse(
        status_code=200,
        content={
            "message": "Все бронирования успешно получены",
            "bookings": bookings_with_details,
            "count": len(bookings)
        }
    )


# API: Подтвердить бронирование (для администраторов)
@router.put("/api/{booking_id}/confirm")
async def confirm_booking(
        booking_id: PydanticObjectId,  # Исправлено
        current_user=Depends(get_current_user_async)
):
    if not current_user or not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Только администраторы могут подтверждать бронирования"
        )

    booking = await booking_db.get(booking_id)
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Бронирование не найдено"
        )

    if booking.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Можно подтверждать только ожидающие бронирования"
        )

    booking.status = "confirmed"
    await booking.save()

    return JSONResponse(
        status_code=200,
        content={"message": "Бронирование успешно подтверждено"}
    )


# API: Отменить бронирование
@router.put("/api/{booking_id}/cancel")
async def cancel_booking(
        booking_id: PydanticObjectId,  # Исправлено
        current_user=Depends(get_current_user_async)
):
    booking = await booking_db.get(booking_id)
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Бронирование не найдено"
        )

    # Проверяем права: либо пользователь отменяет свое бронирование, либо администратор
    if (str(current_user.id) != str(booking.user_id)) and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Вы можете отменять только свои бронирования"
        )

    if booking.status not in ["pending", "confirmed"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"message": "Невозможно отменить бронирование с текущим статусом"}
        )

    # Для подтвержденных бронирований проверяем сроки
    if booking.status == "confirmed":
        days_before_checkin = (booking.check_in - date.today()).days
        if days_before_checkin < 3:  # Нельзя отменять за 3 дня до заезда
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Нельзя отменять подтвержденное бронирование менее чем за 3 дня до заезда"
            )

    booking.status = "cancelled"
    await booking.save()

    return JSONResponse(
        status_code=200,
        content={"message": "Бронирование успешно отменено"}
    )