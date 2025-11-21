from datetime import timedelta
from typing import Callable, List, Dict, Any

from fastapi import HTTPException

from greenhouse_emulator.greenhouse.models import MetricData


async def generate_metric_data(model: MetricData, value_generator: Callable[[], float | int]) -> List[Dict[str, Any]]:
    dt_from = model.dt_from
    dt_to = model.dt_to

    if dt_from and dt_to and dt_from >= dt_to:
        raise HTTPException(status_code=400, detail="dt_from must be < dt_to")

    if dt_to and dt_from is None:
        dt_from = dt_to - timedelta(hours=24)

    if dt_from is None or dt_to is None:
        raise HTTPException(
            status_code=400,
            detail="Either dt_from and dt_to or dt_to alone must be provided.",
        )

    current = dt_from
    timestamps = []
    while current <= dt_to:
        timestamps.append(current)
        current += timedelta(hours=1)

    result: List[Dict[str, Any]] = []

    for gh_id in model.greenhouses:
        result.append(
            {
                "id": gh_id,
                "data": [
                    [ts.isoformat(), value_generator()]
                    for ts in timestamps
                ],
            }
        )

    return result
