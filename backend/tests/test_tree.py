"""Unit tests for family tree builder."""

from app.services.domain import Person
from app.services.tree import build_tree


def test_tree_layout_positions_and_edges() -> None:
    persons = [
        Person(local_id="p1", name="Savitri", relation_to_deceased="wife", alive=True),
        Person(local_id="p2", name="Kamla", relation_to_deceased="mother", alive=True),
        Person(local_id="p3", name="Dinesh", relation_to_deceased="son", alive=False),
        Person(local_id="p4", name="Rakesh", relation_to_deceased="son", alive=True),
        Person(
            local_id="p5",
            name="Raju",
            relation_to_deceased="grandson_via_son",
            via_person_id="p3",
            alive=True,
        ),
    ]
    tree = build_tree("Harprasad", persons)
    by_id = {n["id"]: n for n in tree["nodes"]}

    assert by_id["deceased"]["y"] == 1
    assert by_id["p2"]["y"] == 0  # mother on row 0
    assert by_id["p1"]["y"] == 1  # wife on row 1
    assert by_id["p3"]["y"] == 2  # children on row 2
    assert by_id["p4"]["y"] == 2
    assert by_id["p5"]["y"] == 3  # grandchild on row 3
    assert {"from": "p3", "to": "p5", "type": "parent"} in tree["edges"]
    assert {"from": "deceased", "to": "p1", "type": "spouse"} in tree["edges"]
