"""Unit tests for fallback_parser and patch/correction parser (TESTING.md §2.4)."""

import json
import pathlib

import pytest

from app.services.domain import Person
from app.services.fallback_parser import AudioUnclear, extract_fallback
from app.services.patch import apply_ops, parse_correction_fallback

SAMPLES_PATH = pathlib.Path(__file__).parent.parent / "app" / "data" / "samples.json"


def test_all_three_samples_extract_expected_persons() -> None:
    samples = json.loads(SAMPLES_PATH.read_text(encoding="utf-8"))
    # Sample 1: Ramlal -> Suresh (son), Mahesh (son), Geeta (daughter, Kanpur), mother
    s1 = extract_fallback(samples[0]["text"], samples[0]["speaker"], samples[0]["deceased"])
    rels1 = [p["relation_to_deceased"] for p in s1["persons"]]
    assert rels1 == ["son", "son", "daughter", "mother"]
    assert s1["persons"][2]["residence"] == "Kanpur"
    assert all(p["confidence"] == 0.6 for p in s1["persons"])

    # Sample 2: Harprasad -> Dinesh (dead), pota, poti, Rakesh, sasur (dead), saas (alive)
    s2 = extract_fallback(samples[1]["text"], samples[1]["speaker"], samples[1]["deceased"])
    rels2 = [p["relation_to_deceased"] for p in s2["persons"]]
    assert rels2 == ["son", "grandson_via_son", "granddaughter_via_son", "son", "father", "mother"]
    assert s2["persons"][0]["alive"] is False
    assert s2["persons"][1]["via"] == s2["persons"][0]["local_id"]

    # Sample 3: Shivnath (beta_beti) -> Kamla (wife), Anil, Sunil, Rekha (Lucknow)
    s3 = extract_fallback(samples[2]["text"], samples[2]["speaker"], samples[2]["deceased"])
    names3 = [p["name"] for p in s3["persons"]]
    assert names3 == ["Kamla", "Anil", "Sunil", "Rekha"]
    assert s3["persons"][0]["relation_to_deceased"] == "wife"


def test_do_bete_with_names() -> None:
    res = extract_fallback("Mere pati guzar gaye. Do bete, Suresh aur Mahesh hain.", "patni")
    assert len(res["persons"]) == 2
    assert [p["name"] for p in res["persons"]] == ["Suresh", "Mahesh"]
    assert all(p["relation_to_deceased"] == "son" for p in res["persons"])


def test_do_bete_without_names_generates_questions() -> None:
    res = extract_fallback("Mere pati guzar gaye. Do bete hain.", "patni")
    assert len(res["persons"]) == 2
    assert all(p["name"] is None for p in res["persons"])
    assert len(res["questions"]) >= 1


def test_self_correction_last_wins() -> None:
    res = extract_fallback(
        "Mere pati Mohan guzar gaye. Do bete, Suresh aur Mahesh. "
        "Mahesh chhota hai, nahi, Suresh chhota hai.",
        "patni",
        "Mohan",
    )
    by_name = {p["name"]: p for p in res["persons"]}
    assert by_name["Suresh"]["age_order"] == "younger"
    assert by_name["Mahesh"]["age_order"] == "elder"


def test_short_input_raises_audio_unclear() -> None:
    with pytest.raises(AudioUnclear):
        extract_fallback("Haan ji", "patni")


def test_mixed_devanagari_and_roman() -> None:
    res = extract_fallback(
        "मेरे पति Ramlal जी गुज़र गए। दो बेटे, Suresh और Mahesh हैं।",
        "patni",
        "Ramlal",
    )
    assert len(res["persons"]) == 2
    assert [p["name"] for p in res["persons"]] == ["Suresh", "Mahesh"]


def test_correction_parser_and_apply_ops_with_undo() -> None:
    persons = [
        Person(local_id="p1", name="Suresh", relation_to_deceased="son", alive=True),
        Person(local_id="p2", name="Mahesh", relation_to_deceased="son", alive=True),
        Person(local_id="p3", name="Geeta", relation_to_deceased="daughter", alive=True),
        Person(local_id="p4", name=None, relation_to_deceased="mother", alive=True),
    ]

    # 1. "Nahi, Mahesh chhota hai"
    c1 = parse_correction_fallback("Nahi, Mahesh chhota hai", persons, "patni")
    updated, snap = apply_ops(persons, c1["ops"])
    assert len(snap) == 4
    assert updated[1].age_order == "younger"
    assert updated[0].age_order == "elder"

    # 2. "Geeta ki shaadi Lucknow mein hui"
    c2 = parse_correction_fallback("Geeta ki shaadi Lucknow mein hui", updated, "patni")
    updated2, _ = apply_ops(updated, c2["ops"])
    assert updated2[2].residence == "Lucknow"
    assert updated2[2].marital_status == "married"

    # 3. "ek aur beti hai, Kavita"
    c3 = parse_correction_fallback("ek aur beti hai, Kavita", updated2, "patni")
    updated3, _ = apply_ops(updated2, c3["ops"])
    assert len(updated3) == 5
    assert updated3[4].name == "Kavita"
    assert updated3[4].relation_to_deceased == "daughter"

    # 4. "saas ka naam Kamla hai"
    c4 = parse_correction_fallback("saas ka naam Kamla hai", updated3, "patni")
    updated4, _ = apply_ops(updated3, c4["ops"])
    assert updated4[3].name == "Kamla"

    # 5. "Suresh guzar gaya"
    c5 = parse_correction_fallback("Suresh guzar gaya", updated4, "patni")
    updated5, _ = apply_ops(updated4, c5["ops"])
    assert updated5[0].alive is False

    # 6. remove & relink ops
    updated6, _ = apply_ops(
        updated5,
        [
            {"op": "relink", "target": "p5", "fields": {"via": "p1"}},
            {"op": "remove", "target": "p4"},
        ],
    )
    assert len(updated6) == 4
    assert updated6[-1].via_person_id == "p1"
