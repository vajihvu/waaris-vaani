from fractions import Fraction

from app.services.domain import Person
from app.services.rules import class_ii_applicable, classify, indicative_shares


def P(pid, rel, alive=True, via=None, flagged=False):
    return Person(local_id=pid, relation_to_deceased=rel, alive=alive, via=via, flagged=flagged)


def klass(persons):
    return {c.person_id: c.heir_class for c in classify(persons)}


def test_widow_son_mother_are_class_i():
    k = klass([P("p1", "wife"), P("p2", "son"), P("p3", "mother")])
    assert k == {"p1": "I", "p2": "I", "p3": "I"}


def test_married_daughter_is_still_class_i():
    p = P("p1", "daughter")
    p.marital_status = "married"
    assert klass([p])["p1"] == "I"


def test_child_of_predeceased_son_is_class_i():
    k = klass([P("p1", "son", alive=False), P("p2", "grandson_via_son", via="p1")])
    assert k == {"p1": "NOT_APPLICABLE", "p2": "I"}


def test_grandchild_with_living_parent_has_no_direct_claim():
    k = klass([P("p1", "son"), P("p2", "grandson_via_son", via="p1")])
    assert k["p2"] == "NOT_APPLICABLE"


def test_generic_grandchild_of_predeceased_daughter():
    k = klass([P("p1", "daughter", alive=False), P("p2", "grandchild_via_daughter", via="p1")])
    assert k["p2"] == "I"


def test_widow_of_predeceased_son_is_class_i():
    k = klass([P("p1", "son", alive=False), P("p2", "daughter_in_law_widow", via="p1")])
    assert k["p2"] == "I"


def test_daughter_in_law_of_living_son_is_not_an_heir():
    k = klass([P("p1", "son"), P("p2", "daughter_in_law_widow", via="p1")])
    assert k["p2"] == "NOT_APPLICABLE"


def test_missing_parent_link_is_unknown():
    assert klass([P("p1", "grandson_via_son", via=None)])["p1"] == "UNKNOWN"
    assert klass([P("p1", "grandson_via_son", via="zzz")])["p1"] == "UNKNOWN"


def test_father_is_class_ii_and_excluded_when_class_i_exists():
    persons = [P("p1", "father"), P("p2", "son")]
    cls = classify(persons)
    assert [c.heir_class for c in cls] == ["II", "I"]
    assert class_ii_applicable(cls) is False


def test_father_applies_when_no_class_i():
    cls = classify([P("p1", "father")])
    assert class_ii_applicable(cls) is True


def test_siblings_are_class_ii():
    assert klass([P("p1", "brother"), P("p2", "sister")]) == {"p1": "II", "p2": "II"}


def test_unknown_alive_status_blocks_class_ii_and_is_unknown():
    cls = classify([P("p1", "son", alive=None)])
    assert cls[0].heir_class == "UNKNOWN"
    assert class_ii_applicable(cls) is False


def test_dead_person_not_applicable():
    assert klass([P("p1", "wife", alive=False)])["p1"] == "NOT_APPLICABLE"


def test_other_relation_is_other():
    assert klass([P("p1", "other"), P("p2", "son_in_law")]) == {"p1": "OTHER", "p2": "OTHER"}


def test_reasons_are_filled_in_both_languages():
    c = classify([P("p1", "wife")])[0]
    assert c.reason_hi and c.reason_en


def test_shares_widow_two_sons_daughter_mother_are_one_fifth_each():
    persons = [P("p1", "wife"), P("p2", "son"), P("p3", "son"), P("p4", "daughter"), P("p5", "mother")]
    shares = indicative_shares(persons)
    assert shares == {pid: Fraction(1, 5) for pid in ("p1", "p2", "p3", "p4", "p5")}


def test_shares_predeceased_son_branch_splits_one_share():
    persons = [
        P("p1", "wife"),
        P("p2", "son"),
        P("p3", "son", alive=False),
        P("p4", "grandson_via_son", via="p3"),
        P("p5", "granddaughter_via_son", via="p3"),
    ]
    shares = indicative_shares(persons)
    assert shares["p1"] == Fraction(1, 3)
    assert shares["p2"] == Fraction(1, 3)
    assert shares["p4"] == shares["p5"] == Fraction(1, 6)
    assert sum(shares.values()) == 1


def test_two_widows_share_one_unit():
    shares = indicative_shares([P("p1", "wife"), P("p2", "wife"), P("p3", "son")])
    assert shares == {"p1": Fraction(1, 4), "p2": Fraction(1, 4), "p3": Fraction(1, 2)}


def test_shares_hidden_when_unsafe():
    assert indicative_shares([P("p1", "son", alive=None)]) is None
    assert indicative_shares([P("p1", "son", flagged=True)]) is None
    assert indicative_shares([P("p1", "father")]) is None
