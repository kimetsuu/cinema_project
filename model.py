import datetime
import enum
from typing import List, Optional
from sqlalchemy import Integer, Float, Date, String, Enum, ForeignKey, Time, LargeBinary, Text
from sqlalchemy.orm import relationship, mapped_column, Mapped
from sqlalchemy.dialects.mysql import MEDIUMBLOB
from flask_login import UserMixin
from . import Model

class UserRole(enum.Enum):
    CUSTOMER = "customer"
    MANAGER = "manager"

class User(Model, UserMixin):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(primary_key = True)
    email: Mapped[str] = mapped_column(String(128), unique = True)
    name: Mapped[str] = mapped_column(String(64))
    password: Mapped[str] = mapped_column(String(512))
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default = UserRole.CUSTOMER)

    bookings: Mapped[List['Booking']] = relationship(back_populates = 'user')

    @property
    def is_manager(self) -> bool:
        return self.role == UserRole.MANAGER    


BinaryColumn = LargeBinary().with_variant(MEDIUMBLOB, 'mysql').with_variant(MEDIUMBLOB, 'mariadb')

class MovieStatus(enum.Enum):
    NOW_SHOWING = 'Now Showing'
    UPCOMING = 'Upcoming'
    ARCHIVED = 'Archived'

class Movie(Model):
    __tablename__ = 'movies'

    MAX_POSTER_SIZE = 5 * 1024 * 1024 # 5MB
    MAX_SYNOPSIS_LENGTH = 2000
    MAX_DIRECTOR_LENGTH = 128
    MAX_CAST_LENGTH = 512
    MAX_GENRE_LENGTH = 64

    id: Mapped[int] = mapped_column(primary_key = True)
    title: Mapped[str] = mapped_column(String(128))
    duration: Mapped[int] = mapped_column(Integer)
    age_rating: Mapped[str] = mapped_column(String(16))
    showtimes: Mapped[List['Showtime']] = relationship(back_populates = 'movie')
    poster_data: Mapped[Optional[bytes]] = mapped_column(BinaryColumn, nullable = True)
    poster_mime_type: Mapped[Optional[str]] = mapped_column(String(64), nullable = True)
    status: Mapped[MovieStatus] = mapped_column(Enum(MovieStatus), default = MovieStatus.NOW_SHOWING)
    synopsis: Mapped[Optional[str]] = mapped_column(Text, nullable = True)
    director: Mapped[Optional[str]] = mapped_column(String(MAX_DIRECTOR_LENGTH), nullable = True)
    cast_members: Mapped[Optional[str]] = mapped_column(String(MAX_CAST_LENGTH), nullable = True)
    genre: Mapped[Optional[str]] = mapped_column(String(MAX_GENRE_LENGTH), nullable = True)

class Screen(Model):
    __tablename__ = 'screens'   

    id: Mapped[int] = mapped_column(primary_key = True)
    rows: Mapped[int] = mapped_column(Integer)
    cols: Mapped[int] = mapped_column(Integer)
    
    showtimes: Mapped[List['Showtime']] = relationship(back_populates = 'screen')

    @property
    def capacity(self) -> int:
        return self.rows * self.cols

class FoodDrink(Model):
    __tablename__ = 'food_drinks'

    id: Mapped[int] = mapped_column(primary_key = True)
    name: Mapped[str] = mapped_column(String(64))
    price: Mapped[float] = mapped_column(Float)
    image_data: Mapped[Optional[bytes]] = mapped_column(BinaryColumn, nullable = True)
    image_mime_type: Mapped[Optional[str]] = mapped_column(String(64), nullable = True)

    showtimes: Mapped[List['Showtime']] = relationship(secondary = 'showtime_food', back_populates = 'food_drinks')

class ShowtimeFood(Model):
    __tablename__ = 'showtime_food'

    showtime_id: Mapped[int] = mapped_column(ForeignKey('showtimes.id'), primary_key = True)
    food_id: Mapped[int] = mapped_column(ForeignKey('food_drinks.id'), primary_key = True)

class Package(Model):
    __tablename__ = 'packages'

    id: Mapped[int] = mapped_column(primary_key = True)
    name: Mapped[str] = mapped_column(String(64))
    seats: Mapped[int] = mapped_column(Integer)
    price: Mapped[float] = mapped_column(Float)
    active: Mapped[bool] = mapped_column(default = True)

    foods: Mapped[List['PackageFood']] = relationship(cascade = 'all, delete-orphan')

    def separate_price(self, unit_price: float) -> float:
        """What the same tickets and food would cost bought separately."""
        food_total = sum(pf.food.price * pf.quantity for pf in self.foods)
        return round(self.seats * unit_price + food_total, 2)

class PackageFood(Model):
    __tablename__ = 'package_food'

    package_id: Mapped[int] = mapped_column(ForeignKey('packages.id'), primary_key = True)
    food_id: Mapped[int] = mapped_column(ForeignKey('food_drinks.id'), primary_key = True)
    quantity: Mapped[int] = mapped_column(Integer)

    food: Mapped['FoodDrink'] = relationship()

class Showtime(Model):
    __tablename__ = 'showtimes'

    id: Mapped[int] = mapped_column(primary_key = True)
    movie_id: Mapped[int] = mapped_column(Integer, ForeignKey('movies.id'))
    screen_id: Mapped[int] = mapped_column(Integer, ForeignKey('screens.id'))
    date: Mapped[datetime.date] = mapped_column(Date)
    time: Mapped[datetime.time] = mapped_column(Time)
   
    movie: Mapped['Movie'] = relationship(back_populates = 'showtimes')
    screen: Mapped['Screen'] = relationship(back_populates = 'showtimes')
    bookings: Mapped[List['Booking']] = relationship(back_populates = 'showtime')
    food_drinks: Mapped[List['FoodDrink']] = relationship(secondary = 'showtime_food', back_populates = 'showtimes')

class Booking(Model):
    __tablename__ = 'bookings'

    id: Mapped[int] = mapped_column(primary_key = True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    showtime_id: Mapped[int] = mapped_column(ForeignKey('showtimes.id'))
    number_of_seats: Mapped[int] = mapped_column(Integer)
    total_price: Mapped[float] = mapped_column(Float)
    seats: Mapped[str] = mapped_column(String(256))
    package_id: Mapped[Optional[int]] = mapped_column(ForeignKey('packages.id'), nullable = True)
    
    user: Mapped['User'] = relationship(back_populates = 'bookings')
    showtime: Mapped['Showtime'] = relationship(back_populates = 'bookings')
    food_orders: Mapped[List['BookingFood']] = relationship(back_populates = 'booking', cascade = 'all, delete-orphan')
    package: Mapped[Optional['Package']] = relationship()
    #To show everything in my bookings
    @property
    def food_total(self) -> float:
        """Extra food added to the booking. Package food is stored with unit_price 0, so it adds nothing here."""
        return round(sum(line.quantity * line.unit_price for line in self.food_orders), 2)

    @property
    def grand_total(self) -> float:
        """Tickets (or package) plus any extra food."""
        return round(self.total_price + self.food_total, 2)


class Ticket(Model):
    __tablename__ = 'tickets'

    id: Mapped[int] = mapped_column(primary_key = True)
    day: Mapped[str] = mapped_column(String(32))
    price: Mapped[float] = mapped_column(Float)

class BookingFood(Model):
    __tablename__ = 'booking_food'

    id: Mapped[int] = mapped_column(primary_key = True)
    booking_id: Mapped[int] = mapped_column(ForeignKey('bookings.id'))
    food_id: Mapped[int] = mapped_column(ForeignKey('food_drinks.id'))
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[float] = mapped_column(Float)

    booking: Mapped['Booking'] = relationship(back_populates = 'food_orders')
    food: Mapped['FoodDrink'] = relationship()
