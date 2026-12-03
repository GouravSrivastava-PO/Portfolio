from datetime import date

from cosmic.modules.numerology.compute import expression, life_path, personal_year, reduce, soul_urge


def test_reduce_keeps_masters():
    assert reduce(29) == 11 and reduce(38) == 11 and reduce(22) == 22 and reduce(99) == 9


def test_life_path_hand_worked():
    # 1990-08-15: month 8, day 15 -> 6, year 1990 -> 19 -> 10 -> 1; 8 + 6 + 1 = 15 -> 6
    assert life_path(date(1990, 8, 15)) == 6
    # 1985-11-29: 11 + 11 + (23 -> 5) = 27 -> 9
    assert life_path(date(1985, 11, 29)) == 9


def test_expression_and_soul_urge():
    # JOHN = 1+6+8+5 = 20 -> 2; SMITH = 1+4+9+2+8 = 24 -> 6; total 8
    assert expression("John Smith") == 8
    # vowels O (6) -> 6; I (9) -> 9; 15 -> 6
    assert soul_urge("John Smith") == 6


def test_accents_folded():
    assert expression("José") == expression("Jose")


def test_personal_year():
    # 8 + 6 + (2027 -> 11 -> 2) = 16 -> 7
    assert personal_year(date(1990, 8, 15), 2027) == 7
