import pytest

from app.utils.interpolate import remove_outliers


class TestRemoveOutliers:
    '''Тесты для функции remove_outliers'''

    @pytest.mark.parametrize('input_values, region_mean, expected_values, expected_flags', [
        ([10., 10.5, 9.5], None, [10., 10.5, 9.5], [False, False, False]),
        ([5., 10., 15.], None, [5., 10., 15.], [False, False, False]),
        ([5., 10., 15.], 10., [None, 10., None], [True, False, True]),
        ([9., 10., 11.], 10., [9., 10., 11.], [False, False, False]),
        ([8.9, 10., 11.1], 10., [None, 10., None], [True, False, True]),
        ([-11., -10., -9.], -10., [-11., -10., -9.], [False, False, False]),
        ([-12., -10., -8.], -10., [None, -10., None], [True, False, True]),
    ])
    def test_basic_cases(self, input_values, region_mean, expected_values, expected_flags):
        '''Тестирование базовых случаев с параметризацией'''
        result_values, result_flags = remove_outliers(input_values, region_mean)
        assert result_values == expected_values
        assert result_flags == expected_flags

    @pytest.mark.parametrize('input_values, expected_values, expected_flags', [
        ([None, 10., None], [None, 10., None], [False, False, False]),
        ([None, 5., 10.], [None, 5., 10.], [False, False, False]),
        ([None, None, None], [None, None, None], [False, False, False]),
    ])
    def test_none_values(self, input_values, expected_values, expected_flags):
        '''Тестирование обработки None значений'''
        result_values, result_flags = remove_outliers(input_values)
        assert result_values == expected_values
        assert result_flags == expected_flags

    def test_empty_sequence(self):
        '''Тестирование пустой последовательности'''
        result_values, result_flags = remove_outliers([])
        assert result_values == []
        assert result_flags == []

    def test_all_none_sequence(self):
        '''Тестирование последовательности только с None'''
        result_values, result_flags = remove_outliers([None, None, None])
        assert result_values == [None, None, None]
        assert result_flags == [False, False, False]

    def test_single_value(self):
        '''Тестирование одиночного значения'''
        result_values, result_flags = remove_outliers([10.])
        assert result_values == [10.]
        assert result_flags == [False]

    def test_single_none_value(self):
        '''Тестирование одиночного None значения'''
        result_values, result_flags = remove_outliers([None])
        assert result_values == [None]
        assert result_flags == [False]

    def test_no_region_mean_all_values_pass(self):
        '''Без region_mean все числовые значения проходят'''
        values = [1., 1000., -500., 0.0001]
        result_values, result_flags = remove_outliers(values)
        assert result_values == values
        assert all(flag is False for flag in result_flags)

    def test_external_mean_filters_values(self):
        '''С region_mean значения фильтруются'''
        values = [8., 10., 12.]
        result_values, result_flags = remove_outliers(values, region_mean=10.)
        assert result_values == [None, 10., None]
        assert result_flags == [True, False, True]

    @pytest.mark.parametrize('region_mean, values, expected_flags', [
        (1e10, [1e10 * 0.95, 1e10, 1e10 * 1.05], [False, False, False]),
        (1e-10, [1e-10 * 0.95, 1e-10, 1e-10 * 1.05], [False, False, False]),
        (-10.0, [-11.0, -10.0, -9.0], [False, False, False]),
        (-10.0, [-12.0, -10.0, -8.0], [True, False, True]),
    ])
    def test_extreme_region_mean(self, region_mean, values, expected_flags):
        '''Тестирование с экстремальными значениями region_mean'''
        result_values, result_flags = remove_outliers(values, region_mean)
        assert result_flags == expected_flags

    def test_negative_values_with_region_mean(self):
        '''Тестирование с отрицательными значениями и region_mean'''
        values = [-12., -10., -8.]
        result_values, result_flags = remove_outliers(values, region_mean=-10.)
        assert result_values == [None, -10., None]
        assert result_flags == [True, False, True]

    def test_float_precision(self):
        '''Тестирование точности вычислений с плавающей точкой'''
        values = [9.000000001, 10., 10.9999999999]
        result_values, result_flags = remove_outliers(values, region_mean=10.)
        assert result_values == values
        assert result_flags == [False, False, False]

    def test_large_dataset_with_region_mean(self):
        '''Тестирование с большим набором данных и region_mean'''
        large_values = [10.] * 1000 + [5.] * 10 + [15.] * 10
        result_values, result_flags = remove_outliers(large_values, region_mean=10.)
        outliers_count = sum(result_flags)
        assert outliers_count == 20

    def test_large_dataset_without_region_mean(self):
        '''Тестирование с большим набором данных без region_mean'''
        large_values = [10.] * 1000 + [5.] * 10 + [15.] * 10
        result_values, result_flags = remove_outliers(large_values)
        assert result_values == large_values
        assert sum(result_flags) == 0

    def test_different_sequence_types(self):
        '''Тестирование с разными типами последовательностей'''
        values_list = [10., 5., 15.]
        values_tuple = (10., 5., 15.)

        result_list = remove_outliers(values_list, region_mean=10.)
        result_tuple = remove_outliers(values_tuple, region_mean=10.)
        assert result_list == result_tuple

    def test_change_flags_correctness(self):
        '''Тестирование корректности флагов изменений'''
        values = [None, 5., 10., 15., None]
        result_values, result_flags = remove_outliers(values, region_mean=10.)
        expected_flags = [False, True, False, True, False]
        assert result_flags == expected_flags


class TestRemoveOutliersEdgeCases:
    '''Тесты для крайних случаев'''

    def test_all_values_outliers_with_region_mean(self):
        '''Все значения - выбросы при заданном region_mean'''
        values = [1., 2., 3.]
        result_values, result_flags = remove_outliers(values, region_mean=10.)
        assert result_values == [None, None, None]
        assert result_flags == [True, True, True]

    def test_all_values_outliers_without_region_mean(self):
        '''Без region_mean нет выбросов'''
        values = [1., 2., 3.]
        result_values, result_flags = remove_outliers(values)
        assert result_values == values
        assert result_flags == [False, False, False]

    def test_no_outliers_with_region_mean(self):
        '''Нет выбросов с region_mean'''
        values = [9.5, 10., 10.5]
        result_values, result_flags = remove_outliers(values, region_mean=10.)
        assert result_values == values
        assert all(flag is False for flag in result_flags)

    def test_no_outliers_without_region_mean(self):
        '''Нет выбросов без region_mean'''
        values = [9.5, 10., 10.5]
        result_values, result_flags = remove_outliers(values)
        assert result_values == values
        assert all(flag is False for flag in result_flags)

    def test_region_mean_zero(self):
        '''region_mean = 0'''
        values = [-1., 0., 1.]
        result_values, result_flags = remove_outliers(values, region_mean=0.)
        assert result_values == [None, 0., None]
        assert result_flags == [True, False, True]

    def test_very_small_values_without_region_mean(self):
        '''Очень маленькие значения без region_mean'''
        values = [1e-15, 2e-15, 3e-15]
        result_values, result_flags = remove_outliers(values)
        assert result_values == values
        assert result_flags == [False, False, False]

    def test_very_small_values_with_region_mean(self):
        '''Очень маленькие значения с region_mean'''
        values = [1e-15, 2e-15, 3e-15]
        result_values, result_flags = remove_outliers(values, region_mean=2e-15)
        assert result_values == [None, 2e-15, None]
        assert result_flags == [True, False, True]
