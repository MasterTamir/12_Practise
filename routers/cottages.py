from fastapi import APIRouter, HTTPException, status, Request, Depends, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from typing import List
from beanie import PydanticObjectId
from database import cottage_db
from models import Cottage, CottageCreate
from dependencies import get_current_user_async, require_admin

router = APIRouter(
    prefix="/cottages",
    tags=["cottages"]
)

templates = Jinja2Templates(directory="templates")


# HTML: Получить все коттеджи
@router.get("/", response_class=HTMLResponse)
async def get_cottages_html(request: Request):
    cottages = await cottage_db.get_all()
    return templates.TemplateResponse(
        "cottages.html",
        {
            "request": request,
            "cottages": cottages,
            "title": "Каталог коттеджей - Аренда коттеджей"
        }
    )


# HTML: Получить коттедж по ID
@router.get("/{cottage_id}", response_class=HTMLResponse)
async def get_cottage_html(request: Request, cottage_id: PydanticObjectId):
    cottage = await cottage_db.get(cottage_id)
    if not cottage:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "title": "Ошибка 404",
                "error": "Коттедж с указанным ID не найден"
            },
            status_code=404
        )

    return templates.TemplateResponse(
        "cottage.html",
        {
            "request": request,
            "cottage": cottage,
            "title": f"{cottage.title} - Аренда коттеджей"
        }
    )


# HTML: Форма создания коттеджа
@router.get("/create", response_class=HTMLResponse)
async def create_cottage_form(
        request: Request,
        current_user=Depends(get_current_user_async)
):
    if not current_user or not current_user.is_admin:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "title": "Доступ запрещен",
                "error": "Только администраторы могут добавлять коттеджи"
            },
            status_code=403
        )

    return templates.TemplateResponse(
        "create_cottage.html",
        {
            "request": request,
            "title": "Добавить коттедж - Аренда коттеджей"
        }
    )


# HTML: Создание коттеджа через форму
@router.post("/create")
async def create_cottage_form_submit(
        request: Request,
        title: str = Form(...),
        description: str = Form(...),
        location: str = Form(...),
        price_per_night: float = Form(...),
        max_guests: int = Form(...),
        amenities: str = Form(""),  # Список через запятую
        photos: str = Form(""),  # URL через запятую
        current_user=Depends(get_current_user_async)
):
    if not current_user or not current_user.is_admin:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "title": "Доступ запрещен",
                "error": "Только администраторы могут добавлять коттеджи"
            },
            status_code=403
        )

    # Преобразуем amenities и photos в списки
    amenities_list = [a.strip() for a in amenities.split(",") if a.strip()]
    photos_list = [p.strip() for p in photos.split(",") if p.strip()]

    # Создаем коттедж
    cottage = Cottage(
        title=title,
        description=description,
        location=location,
        price_per_night=price_per_night,
        max_guests=max_guests,
        amenities=amenities_list,
        photos=photos_list
    )

    await cottage_db.save(cottage)

    return RedirectResponse(url=f"/cottages/{cottage.id}", status_code=303)


# HTML: Форма редактирования коттеджа
@router.get("/{cottage_id}/edit", response_class=HTMLResponse)
async def edit_cottage_form(
        request: Request,
        cottage_id: PydanticObjectId,
        current_user=Depends(get_current_user_async)
):
    if not current_user or not current_user.is_admin:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "title": "Доступ запрещен",
                "error": "Только администраторы могут редактировать коттеджи"
            },
            status_code=403
        )

    cottage = await cottage_db.get(cottage_id)
    if not cottage:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "title": "Ошибка 404",
                "error": "Коттедж с указанным ID не найден"
            },
            status_code=404
        )

    # Преобразуем списки в строки для формы
    amenities_str = ", ".join(cottage.amenities)
    photos_str = ", ".join(cottage.photos)

    return templates.TemplateResponse(
        "edit_cottage.html",
        {
            "request": request,
            "cottage": cottage,
            "amenities_str": amenities_str,
            "photos_str": photos_str,
            "title": f"Редактировать {cottage.title} - Аренда коттеджей"
        }
    )


# HTML: Обновление коттеджа через форму
@router.post("/{cottage_id}/edit")
async def edit_cottage_form_submit(
        request: Request,
        cottage_id: PydanticObjectId,
        title: str = Form(...),
        description: str = Form(...),
        location: str = Form(...),
        price_per_night: float = Form(...),
        max_guests: int = Form(...),
        amenities: str = Form(""),
        photos: str = Form(""),
        is_available: bool = Form(True),
        current_user=Depends(get_current_user_async)
):
    if not current_user or not current_user.is_admin:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "title": "Доступ запрещен",
                "error": "Только администраторы могут редактировать коттеджи"
            },
            status_code=403
        )

    # Преобразуем amenities и photos в списки
    amenities_list = [a.strip() for a in amenities.split(",") if a.strip()]
    photos_list = [p.strip() for p in photos.split(",") if p.strip()]

    # Создаем данные для обновления
    update_data = {
        "title": title,
        "description": description,
        "location": location,
        "price_per_night": price_per_night,
        "max_guests": max_guests,
        "amenities": amenities_list,
        "photos": photos_list,
        "is_available": is_available
    }

    await cottage_db.update(cottage_id, CottageCreate(**update_data))

    return RedirectResponse(url=f"/cottages/{cottage_id}", status_code=303)


# ============ API МАРШРУТЫ ============

# API: Получить все коттеджи
@router.get("/api/all")
async def get_cottages_api():
    cottages = await cottage_db.get_all()

    # Преобразуем все ID в строки
    cottages_list = []
    for cottage in cottages:
        cottage_dict = cottage.dict()
        cottage_dict["id"] = str(cottage_dict["id"])  # Преобразуем в строку
        cottages_list.append(cottage_dict)

    return JSONResponse(
        status_code=200,
        content={
            "message": "Коттеджи успешно получены",
            "cottages": cottages_list,  # Используем преобразованный список
            "count": len(cottages)
        }
    )


# API: Получить коттедж по ID
@router.get("/api/{cottage_id}")
async def get_cottage_api(cottage_id: PydanticObjectId):
    cottage = await cottage_db.get(cottage_id)
    if not cottage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Коттедж не найден"
        )

    cottage_dict = cottage.dict()
    cottage_dict["id"] = str(cottage_dict["id"])  # Преобразуем в строку

    return JSONResponse(
        status_code=200,
        content={
            "message": "Коттедж успешно получен",
            "cottage": cottage_dict
        }
    )


# API: Создать коттедж
@router.post("/api/", status_code=status.HTTP_201_CREATED)
async def create_cottage_api(
        cottage: CottageCreate,
        current_user=Depends(get_current_user_async)
):
    if not current_user or not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Только администраторы могут создавать коттеджи"
        )

    new_cottage = Cottage(**cottage.dict())
    await cottage_db.save(new_cottage)

    # Преобразуем cottage в dict и ID в строку
    cottage_dict = new_cottage.dict()
    cottage_dict["id"] = str(cottage_dict["id"])  # Преобразуем ObjectId в строку

    return JSONResponse(
        status_code=201,
        content={
            "message": "Коттедж успешно создан",
            "cottage_id": str(new_cottage.id),  # Преобразуем в строку
            "cottage": cottage_dict
        }
    )


# API: Обновить коттедж
@router.put("/api/{cottage_id}")
async def update_cottage_api(
        cottage_id: PydanticObjectId,
        cottage_data: CottageCreate,
        current_user=Depends(get_current_user_async)
):
    if not current_user or not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Только администраторы могут обновлять коттеджи"
        )

    updated_cottage = await cottage_db.update(cottage_id, cottage_data)
    if not updated_cottage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Коттедж не найден"
        )

    cottage_dict = updated_cottage.dict()
    cottage_dict["id"] = str(cottage_dict["id"])  # Преобразуем в строку

    return JSONResponse(
        status_code=200,
        content={
            "message": "Коттедж успешно обновлен",
            "cottage": cottage_dict
        }
    )


# API: Удалить коттедж
@router.delete("/api/{cottage_id}")
async def delete_cottage_api(
        cottage_id: PydanticObjectId,
        current_user=Depends(get_current_user_async)
):
    if not current_user or not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Только администраторы могут удалять коттеджи"
        )

    # Проверяем, есть ли активные бронирования
    from database import booking_db

    # Используем обычный метод find и фильтруем вручную
    all_bookings = await booking_db.find(cottage_id=str(cottage_id))

    # Фильтруем активные бронирования
    active_bookings = [
        booking for booking in all_bookings
        if booking.status in ["pending", "confirmed"]
    ]

    if active_bookings:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Невозможно удалить коттедж с активными бронированиями"
        )

    deleted = await cottage_db.delete(cottage_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Коттедж не найден"
        )

    return JSONResponse(
        status_code=200,
        content={"message": "Коттедж успешно удален"}
    )