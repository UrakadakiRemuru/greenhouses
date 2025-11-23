import datetime
import logging
import os
from typing import Literal

from aiohttp import ClientTimeout, ClientSession, BasicAuth, ClientConnectionError, ServerTimeoutError
from fastapi.security import HTTPBasicCredentials

from app.db.utils import GreenhouseStatus
from app.utils import GreenhouseInfo, MetricData
from app.utils import retry


class Provider:
    '''Базовый контекстный менеджер для взаимодействия с внешними сервисами с BasicAuth.'''

    def __init__(
            self,
            base_url: str,
            credentials: HTTPBasicCredentials,
            timeout: int = 5
    ):
        self.base_url = base_url
        self.auth = BasicAuth(credentials.username, credentials.password)
        self.timeout = ClientTimeout(total=timeout)
        self.session: ClientSession | None = None

    async def __aenter__(self):
        self.session = ClientSession(self.base_url, auth=self.auth, timeout=self.timeout)
        return self

    async def __aexit__(self, exc_type, exc, tb):
        await self.session.close()


def get_provider(base_url: str, credentials: HTTPBasicCredentials, timeout: int) -> Provider:
    '''Инициализирует провайдера.'''
    return Provider(base_url=base_url, credentials=credentials, timeout=timeout)


logger = logging.getLogger('communication')


class GreenhouseProvider(Provider):

    @retry(3, 60, (ClientConnectionError, ServerTimeoutError))
    async def get_greenhouse_info(self, greenhouse_id: str) -> GreenhouseInfo:
        '''Предоставляет данные из запроса .../greenhouse-info/{greenhouse_id}.'''
        async with self.session.get(f'/greenhouse-info/{greenhouse_id}') as response:
            logger.info(f'Получаем данные о теплицах.')
            res = await response.json()
            return GreenhouseInfo(id=res['id'], name=res['name'], region=res['region'])

    async def get_temperature(self, greenhouses: list[str], dt_from: datetime.datetime | None,
                              dt_to: datetime.datetime | None):
        '''Предоставляет данные о температуре в заданных теплицах.'''
        return await self._get_metric('temperature', greenhouses, dt_from, dt_to)

    async def get_humidity(self, greenhouses: list[str], dt_from: datetime.datetime | None,
                           dt_to: datetime.datetime | None):
        '''Предоставляет данные о температуре в заданных теплицах.'''
        return await self._get_metric('humidity', greenhouses, dt_from, dt_to)

    async def get_ph(self, greenhouses: list[str], dt_from: datetime.datetime | None, dt_to: datetime.datetime | None):
        '''Предоставляет данные о температуре в заданных теплицах.'''
        return await self._get_metric('pH', greenhouses, dt_from, dt_to)

    @retry(3, 60, (ClientConnectionError, ServerTimeoutError))
    async def _get_metric(
            self,
            metric_name: Literal['temperature', 'humidity', 'pH'],
            greenhouses: list[str],
            dt_from: datetime.datetime | None = None,
            dt_to: datetime.datetime | None = None,
    ) -> list[MetricData]:
        logger.info(f'Получаем данные о измерениях {metric_name}.')
        async with self.session.post(
                f'/{metric_name}',
                json={'greenhouses': greenhouses, 'dt_from': dt_from, 'dt_to': dt_to}
        ) as response:
            return [
                MetricData(
                    id=data['id'],
                    data=[
                        (datetime.datetime.strptime(date, "%Y-%m-%dT%H:%M:%S.%f%z"),
                         float(value) if value is not None else value) for
                        date, value in data['data']
                    ]
                ) for data in await response.json()
            ]


def get_greenhouse_provider(base_url: str, credentials: HTTPBasicCredentials, timeout: int):
    return GreenhouseProvider(base_url=base_url, credentials=credentials, timeout=timeout)


class EvaluationProvider(Provider):
    __DEFAULT_TIMEOUT = 15 * 60 if not os.getenv('DEBUG') else 10

    def __init__(self, base_url: str, credentials: HTTPBasicCredentials, timeout: int = None):
        if timeout is None:
            timeout = self.__DEFAULT_TIMEOUT
        if timeout < self.__DEFAULT_TIMEOUT:
            raise ValueError(f'Работа сервиса занимает может занимать около {int(self.__DEFAULT_TIMEOUT // 60)} минут.')
        super().__init__(base_url, credentials, timeout + 1)

    @retry(3, 60, (ClientConnectionError, ServerTimeoutError))
    async def get_greenhouse_state(self, data: list[tuple[datetime.datetime, float, float, float]]) -> GreenhouseStatus:
        async with self.session.post(f'/greenhouse-state', json=data) as response:
            logger.info('Получаем данные о состоянии теплицы.')
            res = await response.json()
            return GreenhouseStatus(res['state'])


def get_evaluation_provider(base_url: str, credentials: HTTPBasicCredentials, timeout: int | None = None) -> EvaluationProvider:
    return EvaluationProvider(base_url, credentials, timeout)
