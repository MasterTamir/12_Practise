from fastapi import FastAPI, Request, Depends
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
from database import settings, initialize_sample_data
from routers import cottages, users, bookings


# Lifespan для управления жизненным циклом приложения
@asynccontextmanager
async def lifespan(app: FastAPI):
    # При запуске
    await settings.initialize_database()
    await initialize_sample_data()
    yield
    # При завершении (опционально)
    print("Приложение завершает работу")


# Инициализируем приложение с lifespan
app = FastAPI(
    title="Аренда коттеджей",
    description="Веб-приложение для аренды коттеджных помещений",
    version="1.0.0",
    lifespan=lifespan
)

# Подключаем статические файлы
app.mount("/static", StaticFiles(directory="static"), name="static")

# Инициализируем шаблоны
templates = Jinja2Templates(directory="templates")

# Подключаем маршрутизаторы
app.include_router(cottages.router)
app.include_router(users.router)
app.include_router(bookings.router)


# Главная страница
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    from database import cottage_db
    cottages = await cottage_db.get_all()
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "cottages": cottages[:3],  # Показываем 3 последних коттеджа
            "title": "Главная - Аренда коттеджей"
        }
    )


# Пользовательская обработка ошибок
@app.exception_handler(404)
async def not_found_exception_handler(request: Request, exc):
    return templates.TemplateResponse(
        "errors/404.html",
        {
            "request": request,
            "title": "Страница не найдена"
        },
        status_code=404
    )


@app.exception_handler(500)
async def internal_error_exception_handler(request: Request, exc):
    return templates.TemplateResponse(
        "errors/500.html",
        {
            "request": request,
            "title": "Внутренняя ошибка сервера"
        },
        status_code=500
    )


# Информация о приложении
@app.get("/about")
async def about():
    from database import user_db, cottage_db, booking_db
    users_count = len(await user_db.get_all())
    cottages_count = len(await cottage_db.get_all())
    bookings_count = len(await booking_db.get_all())

    return {
        "app": "Аренда коттеджей",
        "developer": "Гадиев Т.И. Группа ИВТ-430Б",
        "university": "Уфимский Университет Науки и Технологий",
        "department": "Кафедра ТК",
        "database_stats": {
            "users": users_count,
            "cottages": cottages_count,
            "bookings": bookings_count
        }
    }


# Проверка здоровья приложения
@app.get("/health")
async def health_check():
    from database import user_db, cottage_db, booking_db
    try:
        users = await user_db.get_all()
        cottages = await cottage_db.get_all()
        bookings = await booking_db.get_all()

        return {
            "status": "healthy",
            "database": {
                "users": len(users),
                "cottages": len(cottages),
                "bookings": len(bookings)
            }
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )