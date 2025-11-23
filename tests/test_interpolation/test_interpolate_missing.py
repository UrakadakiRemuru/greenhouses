import pytest

from app.utils.interpolate import interpolate_missing


class TestInterpolateMissing:
    '''Тесты для функции interpolate_missing'''

    @pytest.mark.parametrize('values, fallback, expected_values, expected_flags', [
        ([1., None, 3.], 0., [1., 2., 3.], [False, True, False]),
        ([0., None, None, 3.], 0., [0., 1., 2., 3.], [False, True, True, False]),
        ([None, 2., 3.], 1., [1., 2., 3.], [True, False, False]),
        ([1., 2., None], 5., [1., 2., 5.], [False, False, True]),
        ([None, None, 3.], 0., [0., 0., 3.], [True, True, False]),
        ([1., None, None], 0., [1., 0., 0.], [False, True, True]),
        ([None, None, None], 10., [10., 10., 10.], [True, True, True]),
    ])
    def test_basic_interpolation(self, values, fallback, expected_values, expected_flags):
        '''Базовые случаи интерполяции и fallback'''
        result_values, result_flags = interpolate_missing(values, fallback)
        assert result_values == expected_values
        assert result_flags == expected_flags

    def test_no_missing_values(self):
        '''Нет пропущенных значений - ничего не меняется'''
        values = [1., 2., 3., 4.]
        fallback = 0.
        result_values, result_flags = interpolate_missing(values, fallback)

        assert result_values == values
        assert result_flags == [False, False, False, False]

    def test_single_none_in_middle(self):
        '''Одиночный None в середине'''
        values = [1., None, 5.]
        fallback = 0.
        result_values, result_flags = interpolate_missing(values, fallback)

        assert result_values == [1., 3., 5.]
        assert result_flags == [False, True, False]

    def test_multiple_consecutive_nones(self):
        '''Несколько подряд идущих None'''
        values = [1., None, None, None, 5.]
        fallback = 0.
        result_values, result_flags = interpolate_missing(values, fallback)

        assert result_values == [1., 2., 3., 4., 5.]
        assert result_flags == [False, True, True, True, False]

    def test_nones_at_both_ends(self):
        '''None в начале и конце с fallback'''
        values = [None, 2., 3., None]
        fallback = 10.
        result_values, result_flags = interpolate_missing(values, fallback)

        assert result_values == [10., 2., 3., 10.]
        assert result_flags == [True, False, False, True]

    def test_only_first_value_none(self):
        '''Только первое значение None'''
        values = [None, 2., 3., 4.]
        fallback = 1.
        result_values, result_flags = interpolate_missing(values, fallback)

        assert result_values == [1., 2., 3., 4.]
        assert result_flags == [True, False, False, False]

    def test_only_last_value_none(self):
        '''Только последнее значение None'''
        values = [1., 2., 3., None]
        fallback = 5.
        result_values, result_flags = interpolate_missing(values, fallback)

        assert result_values == [1., 2., 3., 5.]
        assert result_flags == [False, False, False, True]

    def test_all_nones_fallback(self):
        '''Все значения None - использует fallback для всех'''
        values = [None, None, None]
        fallback = 7.5
        result_values, result_flags = interpolate_missing(values, fallback)

        assert result_values == [7.5, 7.5, 7.5]
        assert result_flags == [True, True, True]

    def test_interpolation_with_negative_numbers(self):
        '''Интерполяция с отрицательными числами'''
        values = [-5., None, None, 10.]
        fallback = 0.
        result_values, result_flags = interpolate_missing(values, fallback)

        assert result_values == [-5., 0., 5., 10.]
        assert result_flags == [False, True, True, False]

    def test_single_value_sequence(self):
        '''Последовательность из одного элемента'''
        values = [None]
        fallback = 3.14
        result_values, result_flags = interpolate_missing(values, fallback)

        assert result_values == [3.14]
        assert result_flags == [True]

    def test_two_values_with_none(self):
        '''Два значения с None'''
        values = [None, 5.]
        fallback = 1.
        result_values, result_flags = interpolate_missing(values, fallback)

        assert result_values == [1., 5.]
        assert result_flags == [True, False]

    def test_complex_mixed_pattern(self):
        '''Сложный смешанный паттерн с несколькими группами None'''
        values = [None, 2., None, None, 6., None, 8., None]
        fallback = 0.
        result_values, result_flags = interpolate_missing(values, fallback)

        assert result_values[0] == 0.
        assert result_values[1] == 2.
        assert 3.3 < result_values[2] < 3.4
        assert 4.6 < result_values[3] < 4.7
        assert result_values[4] == 6.
        assert result_values[5] == 7.
        assert result_values[6] == 8.
        assert result_values[7] == 0.

        assert result_flags == [True, False, True, True, False, True, False, True]

    def test_empty_sequence(self):
        '''Пустая последовательность'''
        values = []
        fallback = 5.
        result_values, result_flags = interpolate_missing(values, fallback)

        assert result_values == []
        assert result_flags == []

    def test_interpolation_precision(self):
        '''Проверка точности интерполяции'''
        values = [1., None, None, None, 3.]
        fallback = 0.
        result_values, result_flags = interpolate_missing(values, fallback)

        expected = [1., 1.5, 2., 2.5, 3.]
        assert result_values == expected
        assert result_flags == [False, True, True, True, False]
