from enum import Enum, IntEnum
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


class GreenhouseStatus(IntEnum):
    '''Статусы теплиц после оценивания.'''
    ok = 0
    warning = 1
    error = 2


class MetricType(IntEnum):
    '''Типы измерений в теплице.'''
    temperature = 0
    humidity = 1
    pH = 2


class Source(IntEnum):
    '''Типы источника обновления данных.'''
    auto = 0
    manual = 1
