from beanie import init_beanie, PydanticObjectId  # Правильный импорт
from motor.motor_asyncio import AsyncIOMotorClient
from typing import Optional, List, Any
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from models import User, Cottage, Booking


class Settings(BaseSettings):
    DATABASE_URL: Optional[str] = None
    DATABASE_NAME: str = "cottage_rental"

    async def initialize_database(self):
        """Инициализация базы данных"""
        client = AsyncIOMotorClient(self.DATABASE_URL)
        await init_beanie(
            database=client[self.DATABASE_NAME],
            document_models=[User, Cottage, Booking]
        )
        print(f"База данных {self.DATABASE_NAME} инициализирована")

    class Config:
        env_file = ".env"


# Класс для работы с коллекциями
class Database:
    def __init__(self, model):
        self.model = model

    # CREATE
    async def save(self, document) -> Any:
        """Создание записи"""
        await document.insert()
        return document

    # READ
    async def get(self, id: PydanticObjectId) -> Any:
        """Получение записи по ID"""
        doc = await self.model.get(id)
        if doc:
            return doc
        return None

    async def get_all(self) -> List[Any]:
        """Получение всех записей"""
        docs = await self.model.find_all().to_list()
        return docs

    async def find_one(self, **kwargs) -> Any:
        """Поиск одной записи по условиям"""
        query = {}
        for key, value in kwargs.items():
            query[key] = value

        doc = await self.model.find_one(query)
        return doc

    async def find(self, **kwargs) -> List[Any]:
        """Поиск записей по условиям"""
        query = {}
        for key, value in kwargs.items():
            query[key] = value

        docs = await self.model.find(query).to_list()
        return docs

    # UPDATE
    async def update(self, id: PydanticObjectId, body: BaseModel) -> Any:
        """Обновление записи"""
        doc = await self.get(id)
        if not doc:
            return None

        # Получаем словарь с данными для обновления
        update_data = body.dict(exclude_unset=True)

        # Обновляем поля документа
        for field, value in update_data.items():
            if value is not None:
                setattr(doc, field, value)

        await doc.save()
        return doc

    # DELETE
    async def delete(self, id: PydanticObjectId) -> bool:
        """Удаление записи"""
        doc = await self.get(id)
        if not doc:
            return False

        await doc.delete()
        return True


# Создаем экземпляры для каждой коллекции
settings = Settings()
user_db = Database(User)
cottage_db = Database(Cottage)
booking_db = Database(Booking)


async def initialize_sample_data():
    """Инициализация тестовых данных"""
    # Проверяем, есть ли уже данные
    existing_users = await user_db.get_all()
    existing_cottages = await cottage_db.get_all()

    if existing_users:
        print(f"В базе уже есть {len(existing_users)} пользователей")
        return

    print("Создание тестовых данных...")

    # Создаем администратора
    try:
        admin = User(
            email="admin@cottage.ru",
            first_name="Администратор",
            last_name="Системы",
            phone="+79990001122",
            is_admin=True
        )
        admin.set_password("admin123")  # Устанавливаем пароль
        await user_db.save(admin)
        print("Администратор создан")
    except Exception as e:
        print(f"Ошибка при создании администратора: {e}")
        # Создаем с явным указанием password_hash
        admin = User(
            email="admin@cottage.ru",
            first_name="Администратор",
            last_name="Системы",
            phone="+79990001122",
            password_hash=User.hash_password("admin123"),  # Хэш пароля
            is_admin=True
        )
        await user_db.save(admin)
        print("Администратор создан (альтернативный способ)")

    # Создаем тестовые коттеджи
    cottage1 = Cottage(
        title="Лесной домик у озера",
        description="Уютный деревянный дом в сосновом лесу с выходом к озера.",
        location="Карелия",
        price_per_night=4500.0,
        max_guests=6,
        amenities=["Wi-Fi", "Камин", "Баня", "Мангал", "Лодка"],
        photos=[
            "https://уютный-свет.рф/upload/medialibrary/eb9/eb96508e93f710ee25ac2140d8a18fb5.jpg",
            "https://via.placeholder.com/800x600/4A90E2/FFFFFF?text=Интерьер+1",
            "https://via.placeholder.com/800x600/36BD5E/FFFFFF?text=Интерьер+2"
        ]
    )

    cottage2 = Cottage(
        title="Горный шале с панорамным видом",
        description="Современный шале с панорамными окнами и видом на горы.",
        location="Альпы",
        price_per_night=8500.0,
        max_guests=8,
        amenities=["Wi-Fi", "Джакузи", "Сауна", "Камин", "Терраса"],
        photos=[
            "https://thumbs.dreamstime.com/b/%D0%B3%D0%BE%D1%80%D0%BD%D1%8B%D0%B9-%D0%B4%D0%BE%D0%BC%D0%B8%D0%BA-%D1%81-%D0%BF%D0%B0%D0%BD%D0%BE%D1%80%D0%B0%D0%BC%D0%BD%D1%8B%D0%BC-%D0%B2%D0%B8%D0%B4%D0%BE%D0%BC-%D1%88%D0%B8%D0%BA%D0%B0%D1%80%D0%BD%D1%8B%D0%BC-%D0%B8%D0%BD%D1%82%D0%B5%D1%80%D1%8C%D0%B5%D1%80%D0%BE%D0%BC-%D0%B8-%D1%8D%D0%BB%D0%B5%D0%B3%D0%B0%D0%BD%D1%82%D0%BD%D1%8B%D0%BC-321486205.jpg",
            "https://via.placeholder.com/800x600/4ECDC4/FFFFFF?text=Терраса",
            "https://via.placeholder.com/800x600/45B7D1/FFFFFF?text=Джакузи"
        ]
    )

    cottage3 = Cottage(
        title="Домик у моря",
        description="Уютный коттедж в 100 метрах от моря с собственным пляжем.",
        location="Сочи",
        price_per_night=7500.0,
        max_guests=4,
        amenities=["Кондиционер", "Бассейн", "Барбекю", "Парковка"],
        photos=[
            "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSuO-_5S5moMFRKLF61WCf0rJCrUPHU-eFC1Q&s",
            "https://via.placeholder.com/800x600/FECA57/FFFFFF?text=Пляж",
            "https://via.placeholder.com/800x600/FF9FF3/FFFFFF?text=Бассейн"
        ]
    )

    await cottage_db.save(cottage1)
    await cottage_db.save(cottage2)
    await cottage_db.save(cottage3)

    print(f"Создано {3} тестовых коттеджа")
    print("Данные инициализированы")