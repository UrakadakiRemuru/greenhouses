from fastapi import FastAPI, Depends

from greenhouse_emulator.greenhouse.api import generate_metric_data
from greenhouse_emulator.greenhouse.auth import authenticate
from greenhouse_emulator.greenhouse.data_generator import metric_value_generator
from greenhouse_emulator.greenhouse.models import MetricData

app = FastAPI(dependencies=[Depends(authenticate)])


@app.post('/temperature')
async def temperature(model: MetricData):
    '''Возвращает данные температуры по часам с пропусками и аномалиями.'''
    return await generate_metric_data(
        model,
        value_generator=lambda: metric_value_generator(normal_range=(15, 35), anomaly_range=(0, 50))
    )


@app.post('/humidity')
async def humidity(model: MetricData):
    '''Возвращает данные влажности по часам с пропусками и аномалиями.'''
    return await generate_metric_data(
        model,
        value_generator=lambda: metric_value_generator(normal_range=(30, 90), anomaly_range=(0, 100))
    )


@app.post('/pH')
async def ph(model: MetricData):
    '''Возвращает данные pH по часам с пропусками и аномалиями.'''
    return await generate_metric_data(
        model,
        value_generator=lambda: metric_value_generator(normal_range=(5.5, 7.5), anomaly_range=(0, 14))
    )
