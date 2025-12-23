from typing import List, Optional
from datetime import date
import hashlib
from beanie import Document
from pydantic import BaseModel, Field, EmailStr


# Базовые модели Pydantic (для валидации)
class UserRegister(BaseModel):
    email: EmailStr
    first_name: str
    last_name: str
    phone: str
    password: str
    confirm_password: str

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "first_name": "Иван",
                "last_name": "Иванов",
                "phone": "+79991234567",
                "password": "secret123",
                "confirm_password": "secret123"
            }
        }


class UserLogin(BaseModel):
    email: EmailStr
    password: str

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "secret123"
            }
        }


class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None


class CottageCreate(BaseModel):
    title: str
    description: str
    location: str
    price_per_night: float
    max_guests: int
    amenities: List[str] = []
    photos: List[str] = []
    is_available: bool = True

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Уютный коттедж в лесу",
                "description": "Прекрасный коттедж с камином и видом на озеро",
                "location": "Карелия, Петрозаводский район",
                "price_per_night": 5000.0,
                "max_guests": 4,
                "amenities": ["Wi-Fi", "Камин", "Сауна", "Барбекю"],
                "photos": ["cottage1.jpg", "cottage2.jpg"],
                "is_available": True
            }
        }


class BookingCreate(BaseModel):
    cottage_id: str
    check_in: date
    check_out: date
    total_price: float

    class Config:
        json_schema_extra = {
            "example": {
                "cottage_id": "657a1b2c3d4e5f6a7b8c9d0e",
                "check_in": "2024-12-20",
                "check_out": "2024-12-25",
                "total_price": 25000.0
            }
        }


# Документы Beanie для MongoDB
class User(Document):
    email: EmailStr
    first_name: str
    last_name: str
    phone: str
    password_hash: Optional[str] = None  # Сделать опциональным
    is_active: bool = True
    is_admin: bool = False

    class Settings:
        name = "users"
        use_state_management = True

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "first_name": "Иван",
                "last_name": "Иванов",
                "phone": "+79991234567",
                "is_active": True,
                "is_admin": False
            }
        }

    @staticmethod
    def hash_password(password: str) -> str:
        """Хэширование пароля"""
        return hashlib.sha256(password.encode()).hexdigest()

    def set_password(self, password: str):
        """Установка хэшированного пароля"""
        self.password_hash = self.hash_password(password)

    def check_password(self, password: str) -> bool:
        """Проверка пароля"""
        if not self.password_hash:
            return False
        return self.password_hash == self.hash_password(password)


class Cottage(Document):
    title: str
    description: str
    location: str
    price_per_night: float
    max_guests: int
    amenities: List[str] = []
    photos: List[str] = []
    is_available: bool = True

    class Settings:
        name = "cottages"
        use_state_management = True

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Уютный коттедж в лесу",
                "description": "Прекрасный коттедж с камином и видом на озеро",
                "location": "Карелия, Петрозаводский район",
                "price_per_night": 5000.0,
                "max_guests": 4,
                "amenities": ["Wi-Fi", "Камин", "Сауна", "Барбекю"],
                "photos": ["cottage1.jpg", "cottage2.jpg"],
                "is_available": True
            }
        }


class Booking(Document):
    cottage_id: str  # ID коттеджа как строка (ObjectId)
    user_id: str     # ID пользователя как строка (ObjectId)
    check_in: date
    check_out: date
    total_price: float
    status: str = "pending"  # pending, confirmed, cancelled

    class Settings:
        name = "bookings"
        use_state_management = True

    class Config:
        json_schema_extra = {
            "example": {
                "cottage_id": "657a1b2c3d4e5f6a7b8c9d0e",
                "user_id": "657a1b2c3d4e5f6a7b8c9d0f",
                "check_in": "2024-12-20",
                "check_out": "2024-12-25",
                "total_price": 25000.0,
                "status": "pending"
            }
        }