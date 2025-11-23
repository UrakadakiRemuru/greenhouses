import datetime
import logging
import os
import uuid
from asyncio import gather

from aiohttp import ClientConnectionError, ServerTimeoutError
from dotenv import load_dotenv
from fastapi.security import HTTPBasicCredentials
from sqlalchemy import update

from app.db import MetricType, async_session
from app.db.models import Measurement, Greenhouse
from app.db.utils import Source
from app.routers.dtos import RefreshGreenhouseBody
from app.routers.queries import get_region_means
from app.utils import get_greenhouse_provider, smooth_values

load_dotenv()

GREENHOUSE_SERVICE_URL = f'http://{os.getenv("GREENHOUSE_HOST")}:{os.getenv("GREENHOUSE_PORT")}'


async def process_data(credentials: HTTPBasicCredentials, greenhouse_id: uuid.UUID, dates: RefreshGreenhouseBody):
    provider = get_greenhouse_provider(
        GREENHOUSE_SERVICE_URL,
        credentials,
        5
    )
    async with async_session() as session:
        region_means = await get_region_means(session, greenhouse_id, dates)
        await session.commit()

    async with provider as gh_provider:
        try:
            data = await gather(
                *[
                    getattr(gh_provider, f'get_{attr.name.lower()}')(
                        [str(greenhouse_id)],
                        **dates.model_dump(mode='json')
                    )
                    for attr in MetricType
                ]
            )
        except (ClientConnectionError, ServerTimeoutError) as e:
            logging.getLogger('communication').error('Сервис предоставляющий данные в текущий момент не доступен.')
            return

    to_create = []
    for region_mean_data, metric_data in zip(region_means, data):
        timestamps, values = zip(*metric_data[0]['data'])
        values, is_corrected = smooth_values(values, region_mean_data.mean)
        for ts, value, corrected in zip(timestamps, values, is_corrected):
            to_create.append(
                Measurement(
                    greenhouse_id=greenhouse_id,
                    metric_type=MetricType(region_mean_data.metric_type).value,
                    ts=ts,
                    value=value,
                    corrected=corrected,
                    source=Source.manual
                )
            )
    if to_create:
        async with async_session() as session:
            async with session.begin():
                session.add_all(to_create)
                await session.execute(
                    update(Greenhouse).where(
                        Greenhouse.id == greenhouse_id
                    ).values(
                        last_sync=datetime.datetime.now(datetime.UTC)
                    )
                )
