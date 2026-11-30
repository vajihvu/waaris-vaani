"""Unit tests for the Hindu Succession Act rules engine (TESTING.md §2.1)."""

from fractions import Fraction

from app.services.domain import Person
from app.services.rules import class_ii_applicable, classify, indicative_shares


def _by_id(persons: list[Person]) -> dict[str, object]:
    return {c.person_id: c for c in classify(persons)}


def test_widow_alive_is_class_i() -> None:
    persons = [Person(local_id="p1", name="Savitri", relation_to_deceased="wife", alive=True)]
    res = classify(persons)
    assert res[0].heir_class == "I"
    assert not class_ii_applicable(res)


def test_son_alive_is_class_i() -> None:
    persons = [Person(local_id="p1", name="Suresh", relation_to_deceased="son", alive=True)]
    res = classify(persons)
    assert res[0].heir_class == "I"


def test_married_daughter_alive_is_class_i() -> None:
    persons = [
        Person(
            local_id="p1",
            name="Geeta",
            relation_to_deceased="daughter",
            alive=True,
            marital_status="married",
        )
    ]
    res = classify(persons)
    assert res[0].heir_class == "I"


def test_mother_alive_is_class_i() -> None:
    persons = [Person(local_id="p1", name="Kamla", relation_to_deceased="mother", alive=True)]
    res = classify(persons)
    assert res[0].heir_class == "I"


def test_predeceased_son_child_is_class_i() -> None:
    persons = [
        Person(local_id="p1", name="Dinesh", relation_to_deceased="son", alive=False),
        Person(
            local_id="p2",
            name="Raju",
            relation_to_deceased="grandson_via_son",
            via_person_id="p1",
            alive=True,
        ),
    ]
    res = classify(persons)
    by_id = {c.person_id: c for c in res}
    assert by_id["p1"].heir_class == "NOT_APPLICABLE"
    assert by_id["p2"].heir_class == "I"


def test_predeceased_son_widow_is_class_i() -> None:
    persons = [
        Person(local_id="p1", name="Dinesh", relation_to_deceased="son", alive=False),
        Person(
            local_id="p2",
            name="Sunita",
            relation_to_deceased="daughter_in_law_widow",
            via_person_id="p1",
            alive=True,
        ),
    ]
    res = classify(persons)
    by_id = {c.person_id: c for c in res}
    assert by_id["p1"].heir_class == "NOT_APPLICABLE"
    assert by_id["p2"].heir_class == "I"


def test_father_alive_with_class_i_present_excluded() -> None:
    persons = [
        Person(local_id="p1", name="Suresh", relation_to_deceased="son", alive=True),
        Person(local_id="p2", name="Mohan", relation_to_deceased="father", alive=True),
    ]
    res = classify(persons)
    by_id = {c.person_id: c for c in res}
    assert by_id["p2"].heir_class == "II"
    assert class_ii_applicable(res) is False


def test_father_alive_with_no_class_i_is_applicable() -> None:
    persons = [Person(local_id="p1", name="Mohan", relation_to_deceased="father", alive=True)]
    res = classify(persons)
    assert res[0].heir_class == "II"
    assert class_ii_applicable(res) is True


def test_brother_alive_with_class_i_present_excluded() -> None:
    persons = [
        Person(local_id="p1", name="Savitri", relation_to_deceased="wife", alive=True),
        Person(local_id="p2", name="Ramesh", relation_to_deceased="brother", alive=True),
    ]
    res = classify(persons)
    by_id = {c.person_id: c for c in res}
    assert by_id["p2"].heir_class == "II"
    assert class_ii_applicable(res) is False


def test_unknown_alive_status_is_unknown() -> None:
    persons = [Person(local_id="p1", name="Suresh", relation_to_deceased="son", alive=None)]
    res = classify(persons)
    assert res[0].heir_class == "UNKNOWN"


def test_deceased_with_no_descendants_is_not_applicable() -> None:
    persons = [Person(local_id="p1", name="Dinesh", relation_to_deceased="son", alive=False)]
    res = classify(persons)
    assert res[0].heir_class == "NOT_APPLICABLE"


def test_other_relation() -> None:
    persons = [Person(local_id="p1", name="Gopal", relation_to_deceased="other", alive=True)]
    res = classify(persons)
    assert res[0].heir_class == "OTHER"
    assert "operator" in res[0].reason_en.lower()


def test_indicative_shares_five_equal_heirs() -> None:
    # widow, 2 sons, 1 daughter, mother -> 5 equal shares of 1/5
    persons = [
        Person(local_id="p1", name="Savitri", relation_to_deceased="wife", alive=True),
        Person(local_id="p2", name="Suresh", relation_to_deceased="son", alive=True),
        Person(local_id="p3", name="Mahesh", relation_to_deceased="son", alive=True),
        Person(local_id="p4", name="Geeta", relation_to_deceased="daughter", alive=True),
        Person(local_id="p5", name="Kamla", relation_to_deceased="mother", alive=True),
    ]
    shares = indicative_shares(persons)
    assert shares == {
        "p1": Fraction(1, 5),
        "p2": Fraction(1, 5),
        "p3": Fraction(1, 5),
        "p4": Fraction(1, 5),
        "p5": Fraction(1, 5),
    }
    assert sum(shares.values()) == Fraction(1, 1)


def test_indicative_shares_predeceased_son_two_children() -> None:
    # widow, 1 living son, 1 predeceased son with 2 living children
    # -> widow 1/3, son 1/3, 2 children 1/6 each
    persons = [
        Person(local_id="p1", name="Savitri", relation_to_deceased="wife", alive=True),
        Person(local_id="p2", name="Rakesh", relation_to_deceased="son", alive=True),
        Person(local_id="p3", name="Dinesh", relation_to_deceased="son", alive=False),
        Person(
            local_id="p4",
            name="Pota",
            relation_to_deceased="grandson_via_son",
            via_person_id="p3",
            alive=True,
        ),
        Person(
            local_id="p5",
            name="Poti",
            relation_to_deceased="granddaughter_via_son",
            via_person_id="p3",
            alive=True,
        ),
    ]
    shares = indicative_shares(persons)
    assert shares == {
        "p1": Fraction(1, 3),
        "p2": Fraction(1, 3),
        "p4": Fraction(1, 6),
        "p5": Fraction(1, 6),
    }
    assert sum(shares.values()) == Fraction(1, 1)
