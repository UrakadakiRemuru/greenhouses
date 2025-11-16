from enum import Enum
from typing import Type, Annotated

from sqlalchemy import SmallInteger
from sqlalchemy.orm import mapped_column, MappedColumn


def generate_enum_annotated(cls: Type[Enum]) -> Type[Annotated[Type[Enum], MappedColumn]]:
    '''Генерирует тип для sqlalchemy.Mapped, который соответствует значениям энумератора, переданным в качестве
    аргумента cls. Тип данных в базе будет соответствовать типу данных в энумераторе.'''
    return Annotated[
        cls,
        mapped_column(SmallInteger, nullable=False),
    ]
