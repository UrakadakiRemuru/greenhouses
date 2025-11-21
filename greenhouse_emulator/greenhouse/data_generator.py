import random


def metric_value_generator(
    normal_range: tuple[float, float],
    anomaly_range: tuple[float, float] | None = None,
    p_missing: float = 0.05,
    p_anomaly: float = 0.02
) -> float | None:
    '''
    Генерирует значение метрики с пропусками и аномалиями.

    Args:
        normal_range (tuple[float, float]): диапазон нормальных значений.
        anomaly_range (tuple[float, float] | None): диапазон аномальных значений.
        p_missing (float): вероятность пропуска значения (None).
        p_anomaly (float): вероятность аномального значения.

    Returns:
        Сгенерированное значение метрики.
    '''
    rnd = random.random()

    if rnd < p_missing:
        return None
    elif anomaly_range and rnd < p_missing + p_anomaly:
        return round(random.uniform(*anomaly_range), 2)
    else:
        return round(random.uniform(*normal_range), 2)