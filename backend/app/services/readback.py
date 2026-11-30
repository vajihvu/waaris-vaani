"""
Template-based Hindi and Roman-Hindi read-back sentence generator (BACKEND.md §8).
Read-back text is ALWAYS generated from templates and structured data — never from an LLM.
"""

from __future__ import annotations

from app.services.domain import Person
from app.services.glossary import relation_label_hi


def _join_names(names: list[str], sep_last: str) -> str:
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} {sep_last} {names[1]}"
    return ", ".join(names[:-1]) + f" {sep_last} {names[-1]}"


def generate_readback(
    deceased_name: str | None,
    persons: list[Person],
) -> dict[str, list[str]]:
    """
    Generate short Hindi (Devanagari) and Roman-Hindi sentences from persons.
    Always ends with the confirmation question.
    """
    dec = deceased_name or "मृतक"
    dec_ro = deceased_name or "Mritak"

    hi_sentences: list[str] = [f"{dec} जी के परिवार में ये लोग हैं।"]
    ro_sentences: list[str] = [f"{dec_ro} ji ke parivar mein ye log hain."]

    # Wife
    for p in persons:
        if p.relation_to_deceased == "wife" and p.alive is not False:
            name_hi = p.name or "नाम अज्ञात"
            name_ro = p.name or "naam agyaat"
            hi_sentences.append(f"पत्नी, {name_hi}।")
            ro_sentences.append(f"Patni, {name_ro}.")

    # Living sons
    living_sons = [p for p in persons if p.relation_to_deceased == "son" and p.alive is not False]
    if len(living_sons) == 1:
        s = living_sons[0]
        hi_sentences.append(f"1 बेटा: {s.name or 'नाम अज्ञात'}।")
        ro_sentences.append(f"1 beta: {s.name or 'naam agyaat'}.")
    elif len(living_sons) > 1:
        names = [s.name or "नाम अज्ञात" for s in living_sons]
        names_ro = [s.name or "naam agyaat" for s in living_sons]
        hi_sentences.append(f"{len(living_sons)} बेटे: {_join_names(names, 'और')}।")
        ro_sentences.append(f"{len(living_sons)} bete: {_join_names(names_ro, 'aur')}.")

    # Living daughters
    living_daughters = [
        p for p in persons if p.relation_to_deceased == "daughter" and p.alive is not False
    ]
    if len(living_daughters) == 1:
        d = living_daughters[0]
        hi_sentences.append(f"1 बेटी: {d.name or 'नाम अज्ञात'}।")
        ro_sentences.append(f"1 beti: {d.name or 'naam agyaat'}.")
    elif len(living_daughters) > 1:
        names = [d.name or "नाम अज्ञात" for d in living_daughters]
        names_ro = [d.name or "naam agyaat" for d in living_daughters]
        hi_sentences.append(f"{len(living_daughters)} बेटियाँ: {_join_names(names, 'और')}।")
        ro_sentences.append(f"{len(living_daughters)} betiyan: {_join_names(names_ro, 'aur')}.")

    # Married daughters with residence
    for d in living_daughters:
        if d.marital_status == "married" and d.residence:
            dname = d.name or "बेटी"
            dname_ro = d.name or "Beti"
            hi_sentences.append(f"{dname} की शादी {d.residence} में हुई है।")
            ro_sentences.append(f"{dname_ro} ki shaadi {d.residence} mein hui hai.")

    # Living mother
    for p in persons:
        if p.relation_to_deceased == "mother" and p.alive is not False:
            if p.name:
                hi_sentences.append(f"उनकी माँ, {p.name}, अभी हैं।")
                ro_sentences.append(f"Unki maa, {p.name}, abhi hain.")
            else:
                hi_sentences.append("उनकी माँ अभी हैं।")
                ro_sentences.append("Unki maa abhi hain.")

    # Deceased family members
    for p in persons:
        if p.alive is False:
            label = p.name or relation_label_hi(p.relation_to_deceased)
            label_ro = p.name or p.relation_to_deceased
            hi_sentences.append(f"{label} अब नहीं रहे।")
            ro_sentences.append(f"{label_ro} ab nahi rahe.")

    # Grandchildren / others
    for p in persons:
        if (
            p.relation_to_deceased not in ("wife", "son", "daughter", "mother")
            and p.alive is not False
        ):
            label = relation_label_hi(p.relation_to_deceased)
            who = f"{label}, {p.name}" if p.name else label
            hi_sentences.append(f"{who}।")
            ro_sentences.append(f"{p.relation_to_deceased}{', ' + p.name if p.name else ''}.")

    # Always end with the confirmation question
    hi_sentences.append("क्या यह सही है? कुछ बदलना है?")
    ro_sentences.append("Kya yeh sahi hai? Kuch badalna hai?")

    return {"sentences_hi": hi_sentences, "sentences_roman": ro_sentences}
