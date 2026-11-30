"""Unit tests for Hindi/Roman read-back template generator (TESTING.md §2.5)."""

from app.services.domain import Person
from app.services.readback import generate_readback


def test_singular_and_plural_forms() -> None:
    one_son = [Person(local_id="p1", name="Suresh", relation_to_deceased="son", alive=True)]
    rb1 = generate_readback("Ramlal", one_son)
    assert any("1 बेटा: Suresh" in s for s in rb1["sentences_hi"])
    assert any("1 beta: Suresh" in s for s in rb1["sentences_roman"])

    three_sons = [
        Person(local_id="p1", name="Suresh", relation_to_deceased="son", alive=True),
        Person(local_id="p2", name="Mahesh", relation_to_deceased="son", alive=True),
        Person(local_id="p3", name="Dinesh", relation_to_deceased="son", alive=True),
    ]
    rb3 = generate_readback("Ramlal", three_sons)
    assert any("3 बेटे: Suresh, Mahesh और Dinesh" in s for s in rb3["sentences_hi"])
    assert any("3 bete: Suresh, Mahesh aur Dinesh" in s for s in rb3["sentences_roman"])


def test_deceased_member_phrasing() -> None:
    persons = [Person(local_id="p1", name="Dinesh", relation_to_deceased="son", alive=False)]
    rb = generate_readback("Harprasad", persons)
    assert any("Dinesh अब नहीं रहे।" in s for s in rb["sentences_hi"])
    assert any("Dinesh ab nahi rahe." in s for s in rb["sentences_roman"])


def test_always_ends_with_confirmation_question() -> None:
    rb = generate_readback("Ramlal", [])
    assert rb["sentences_hi"][-1] == "क्या यह सही है? कुछ बदलना है?"
    assert rb["sentences_roman"][-1] == "Kya yeh sahi hai? Kuch badalna hai?"
