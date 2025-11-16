import uuid

from sqlalchemy import String, event
from sqlalchemy.orm import mapped_column, Mapped

from control.app.db import Base
from control.app.models.utils import hash_password


class User(Base):
    __tablename__ = 'api_user'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    username: Mapped[str | None] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(256), unique=True)
    password: Mapped[str] = mapped_column(String(64))

    def set_password(self, password: str) -> None:
        '''Устанавливает пароль в виде хэша sha256.'''
        self.password = hash_password(password)

    def check_password(self, password: str) -> bool:
        '''Сравнивает хэшированное значение пароля с текущим установленным значением.'''
        return hash_password(password) == self.password


@event.listens_for(User, 'before_insert')
def create_user(mapper, connection, target: User):
    '''Хэширует пароль перед созданием записи в бд.'''
    target.password = hash_password(target.password)


@event.listens_for(User, 'before_update')
def update_user(mapper, connection, target: User):
    '''Хэширует пароль при обновлении пароля пользователя.'''
    if not target.check_password(target.password):
        target.set_password(target.password)
