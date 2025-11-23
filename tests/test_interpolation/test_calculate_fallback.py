import pytest
import statistics
from typing import Sequence
from app.utils.interpolate import calculate_fallback


class TestCalculateFallback:
    '''Тесты для функции calculate_fallback'''

    @pytest.mark.parametrize('values, region_mean, expected', [
        ([1., 2., 3.], 10., 10.),
        ([1., 2., 3.], 0., 0.),
        ([1., 2., 3.], -5., -5.),
        ([1., 2., 3.], None, 2.),
        ([1., 3., 2.], None, 2.),
        ([1., 100., 2.], None, 2.),
    ])
    def test_basic_cases(self, values, region_mean, expected):
        '''Базовые случаи с параметризацией'''
        result = calculate_fallback(values, region_mean)
        assert result == expected

    @pytest.mark.parametrize('values, expected', [
        ([1., 2., 3., 4.], 2.5),
        ([5.], 5.),
        ([1., 3.], 2.),
    ])
    def test_median_calculation(self, values, expected):
        '''Тестирование вычисления медианы'''
        result = calculate_fallback(values)
        assert result == expected

    @pytest.mark.parametrize('values', [
        ([None, 1., 2., None]),
        ([1., None, 3.]),
        ([]),
        ([None, None]),
    ])
    def test_none_values(self, values):
        '''Тестирование обработки None значений'''
        result = calculate_fallback(values)

        numeric_values = [v for v in values if v is not None]
        if not numeric_values:
            assert result == 0.
        else:
            expected_median = statistics.median(numeric_values)
            assert result == expected_median

    def test_all_none_returns_zero(self):
        '''Все значения None -> возвращает 0.'''
        result = calculate_fallback([None, None, None])
        assert result == 0.

    def test_empty_sequence_returns_zero(self):
        '''Пустая последовательность -> возвращает 0.'''
        result = calculate_fallback([])
        assert result == 0.

    def test_region_mean_priority(self):
        '''region_mean имеет приоритет над вычислением медианы'''
        result = calculate_fallback([1., 2., 3.], region_mean=999.)
        assert result == 999.