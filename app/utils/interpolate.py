import logging
import statistics
from collections.abc import Sequence

logger = logging.getLogger('interpolation')


def remove_outliers(values: Sequence[float | None], region_mean: float | None = None) -> tuple[list[float], list[bool]]:
    '''Заменяет выбросы на None, если есть среднее значение. Возвращает значения и флаги изменений.'''
    clean_values: list[float | None] = []
    changed_flags: list[bool] = []

    numeric_values = [v for v in values if v is not None]
    if not numeric_values:
        # Если все значения None, просто возвращаем оригинал с флагами False
        return list(values), [False] * len(values)

    if region_mean is not None:
        ref_mean = region_mean
        lower_bound = ref_mean * 0.9 if ref_mean >= 0 else ref_mean * 1.1
        upper_bound = ref_mean * 1.1 if ref_mean >= 0 else ref_mean * 0.9
    else:
        lower_bound = float('-inf')
        upper_bound = float('inf')

    for v in values:
        if v is None or v < lower_bound or v > upper_bound:
            clean_values.append(None)
            changed_flags.append(v is not None)
        else:
            clean_values.append(v)
            changed_flags.append(False)

    return clean_values, changed_flags


def calculate_fallback(values: Sequence[float | None], region_mean: float | None = None) -> float:
    '''
    Вычисляет fallback значение:
    - Если есть среднее по региону — используем его.
    - Иначе берём медиану по значениям выборки (игнорируя None).
    '''
    if region_mean is not None:
        return region_mean

    numeric_values = [v for v in values if v is not None]
    if not numeric_values:
        return 0.

    return statistics.median(numeric_values)


def interpolate_missing(values: Sequence[float | None], fallback: float) -> tuple[
    list[float | None], list[bool | None]]:
    '''Линейно интерполирует пропущенные значения. Возвращает значения и флаги изменений.'''
    if not values:
        return [], []

    n = len(values)
    result = list(values)
    changed_flags = [v is None for v in values]

    i = 0
    while i < n:
        if result[i] is None:
            start = i - 1
            while i < n and result[i] is None:
                i += 1
            end = i

            left = result[start] if start >= 0 else None
            right = result[end] if end < n else None

            if left is not None and right is not None:
                step = (right - left) / (end - start)
                for k in range(1, end - start):
                    result[start + k] = left + step * k
                    changed_flags[start + k] = True
            else:
                for k in range(start + 1, end):
                    result[k] = fallback
                    changed_flags[k] = True
        else:
            i += 1

    if result[0] is None:
        result[0] = fallback
        changed_flags[0] = True
    if result[-1] is None:
        result[-1] = fallback
        changed_flags[-1] = True

    return result, changed_flags


def smooth_values(values: Sequence[float | None], region_mean: float | None = None) -> tuple[
    list[float | None], list[bool | None]]:
    '''Возвращает сглаженные значения и флаги изменений.'''
    logger.info(f'Получили последовательность данных: {values}.')
    cleaned, outlier_flags = remove_outliers(values, region_mean)
    fallback = calculate_fallback(cleaned, region_mean)
    smoothed, interp_flags = interpolate_missing(cleaned, fallback)
    logger.info(f'Сгладили последовательность данных: {smoothed}.')
    changed_flags = [o or i for o, i in zip(outlier_flags, interp_flags)]
    return smoothed, changed_flags
