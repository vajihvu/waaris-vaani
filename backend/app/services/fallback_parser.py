"""Offline, rule-based narration parser: the "no API key" extractor.

Input: a spoken narration (Hindi / Hinglish, Devanagari or Roman), who the
speaker is, and optionally the deceased's name. Output: persons, questions and
unsupported-case flags in the same shape the LLM extractor returns.

Design notes
- Kinship words are resolved relative to the SPEAKER (see glossary.resolve).
- It never guesses: unknown relations become "other" plus a question.
- Roman-script names must start with a capital letter to be recognised as
  names; Devanagari words that are not vocabulary are treated as names.
- Punctuation (. , ।) helps a lot. Browser speech recognition often drops it,
  so the parser also copes without it, but with less accuracy.
- Every person gets confidence 0.6 (fallback quality), lower when unsure.
- Limits: long rambling or heavily dialectal speech will be partly missed.
  That is why the app reads the tree back and lets the user correct it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from . import glossary as G
from .domain import FLAGS, SPEAKER_RELATIONS, AudioUnclear, Person, Question
from .numbers_hi import parse_count

FALLBACK_CONFIDENCE = 0.6
UNSURE_CONFIDENCE = 0.4
MIN_WORDS = 5

# Devanagari block, minus the danda characters (they are sentence ends).
_WORD = r"[ऀ-ॣ०-ॿ]+"
TOKEN_RE = re.compile(rf"{_WORD}|[A-Za-z]+|\d+|[.,;।॥?!]")
SIBLING_SUMMARY_RE = re.compile(
    r"(?:bhai|भाई)[\s\-]*(?:behen|bahan|bahen|बहन)", re.IGNORECASE
)
_DEVANAGARI_RE = re.compile(r"[ऀ-ॿ]")

# --- unsupported-case detection ---------------------------------------------
_FLAG_PHRASES: dict[str, tuple[str, ...]] = {
    "adopted": ("god liya", "godh liya", "goad liya", "dattak", "adopted", "adopt kiya",
                "गोद लिया", "गोद ली", "गोद लिए", "गोद लिये", "दत्तक"),
    "second_marriage": ("dusri shaadi", "doosri shaadi", "dusri shadi", "dusri patni",
                        "doosri patni", "pehli patni", "pehli biwi", "second marriage",
                        "दूसरी शादी", "दूसरी पत्नी", "पहली पत्नी"),
    "other_religion": ("musalman", "muslim", "isai", "christian", "parsi",
                       "मुसलमान", "मुस्लिम", "ईसाई", "पारसी"),
    "will": ("vasiyat", "wasiyat", "vasiyatnama", "will", "वसीयत"),
    "dispute": ("jhagda", "jhagra", "vivad", "court case", "case chal", "mukadma",
                "झगड़ा", "विवाद", "मुकदमा"),
    "missing_person": ("laapata", "lapata", "pata nahi kahan", "लापता"),
}
_FLAG_PATTERNS: dict[str, list[re.Pattern[str]]] = {}
for _flag, _phrases in _FLAG_PHRASES.items():
    _FLAG_PATTERNS[_flag] = [
        re.compile(rf"\b{re.escape(G.fold(p))}\b") if p.isascii() else re.compile(re.escape(G.fold(p)))
        for p in _phrases
    ]
assert set(_FLAG_PATTERNS) <= set(FLAGS)


def detect_flags(text: str) -> list[str]:
    """Unsupported-case flags found in the text (the case should be escalated)."""
    folded = G.fold(text)
    return [flag for flag, pats in _FLAG_PATTERNS.items() if any(p.search(folded) for p in pats)]


# --- tokens -------------------------------------------------------------------
@dataclass(frozen=True)
class Tok:
    kind: str
    norm: str
    orig: str
    value: Any = None


def _classify(orig: str) -> Tok:
    if orig in ".?!।॥":
        return Tok("end", orig, orig)
    if orig in ",;":
        return Tok("soft", orig, orig)
    norm = G.fold(orig)
    if norm == G.SIBLING_SUMMARY:
        return Tok("sibsum", norm, orig)
    count = parse_count(norm)
    if count is not None:
        return Tok("count", norm, orig, count)
    if norm.isdigit():  # years and big numbers are not counts
        return Tok("stop", norm, orig)
    for kind, table in (("kin", G.KIN), ("age", G.AGE)):
        if norm in table:
            return Tok(kind, norm, orig, table[norm])
    for kind, words in (
        ("dead", G.DEAD), ("neg", G.NEGATION), ("rahe", G.RAHE), ("alive", G.ALIVE),
        ("marriage", G.MARRIAGE), ("in", G.IN_WORDS), ("main", G.MAIN_WORDS),
        ("and", G.AND_WORDS), ("stop", G.STOP),
    ):
        if norm in words:
            return Tok(kind, norm, orig)
    if _DEVANAGARI_RE.search(orig) or orig[:1].isupper():
        return Tok("name", norm, orig)
    return Tok("unknown", norm, orig)


# --- result -------------------------------------------------------------------
@dataclass
class ParseResult:
    persons: list[Person]
    questions: list[Question]
    flags: list[str]
    deceased_name: str | None
    provider: str = "fallback"

    def to_llm_json(self) -> dict[str, Any]:
        """Same shape as the LLM extraction schema in AI_VOICE_DESIGN.md."""
        return {
            "persons": [p.to_dict() for p in self.persons],
            "questions": [q.to_dict() for q in self.questions],
            "flags": list(self.flags),
        }


class _Group:
    """One run of people introduced by a kin word ("do bete", "ek beti")."""

    def __init__(self, concept: str, relation: str, count: int | None) -> None:
        self.concept = concept
        self.relation = relation
        self.count = count
        self.persons: list[Person] = []
        self.ask = False            # parser should ask "who is this?"
        self.gender_unknown = False  # speaker/sibling whose sex we do not know
        self.parent_unknown = False  # grandchild/daughter-in-law with no parent link
        self.age_hint: str | None = None
        self.age_applied = False
        self.owner: Person | None = None  # for generic "bachche"
        self.generic = False         # generic "bachche" group, may be replaced by specifics


_OPPOSITE = {"elder": "younger", "younger": "elder"}


class _Parser:
    def __init__(self, speaker: str, deceased_name: str | None, speaker_gender: str | None) -> None:
        self.speaker = speaker
        self.gender = speaker_gender
        self.deceased_fold = {G.fold(w) for w in TOKEN_RE.findall(deceased_name or "")}
        self.detected_deceased: str | None = None

        self.persons: list[Person] = []
        self.via_of: dict[int, Person] = {}
        self.groups: list[_Group] = []
        self.generic_group: _Group | None = None
        self.speaker_made = False
        self.sibling_hint: int | None = None
        self.dead_ids: set[int] = set()

        self.group: _Group | None = None
        self.pending_count: int | None = None
        self.pending_age: str | None = None
        self.run: list[Person] = []
        self.run_open = False
        self.last_person: Person | None = None

    # ---- helpers -----------------------------------------------------------
    def _new_person(self, group: _Group, *, via: Person | None = None,
                    confidence: float = FALLBACK_CONFIDENCE, flagged: bool = False) -> Person:
        p = Person(relation_to_deceased=group.relation, alive=True,
                   confidence=confidence, flagged=flagged)
        self.persons.append(p)
        group.persons.append(p)
        if via is not None:
            self.via_of[id(p)] = via
        return p

    def _latest(self, relation: str) -> Person | None:
        return next((p for p in reversed(self.persons) if p.relation_to_deceased == relation), None)

    def _find_by_name(self, folded: str) -> Person | None:
        return next((p for p in self.persons if p.name and G.fold(p.name) == folded), None)

    def _set_age(self, p: Person, order: str) -> None:
        p.age_order = order
        sibs = [q for q in self.persons
                if q is not p and q.relation_to_deceased == p.relation_to_deceased
                and self.via_of.get(id(q)) is self.via_of.get(id(p))]
        if len(sibs) == 1:
            sibs[0].age_order = _OPPOSITE[order]
        else:  # the last statement wins; clear a clashing earlier one
            for q in sibs:
                if q.age_order == order:
                    q.age_order = None

    def _extend_run(self, p: Person) -> None:
        if self.run_open:
            self.run.append(p)
        else:
            self.run = [p]
        self.run_open = True

    def _targets(self) -> list[Person]:
        """Who a status word like "guzar gaye" or "hain" refers to."""
        if self.group is None or self.group.relation == "self":
            return []
        return self.run if self.run else self.group.persons

    # ---- token handlers ----------------------------------------------------
    def _end_sentence(self) -> None:
        self.group = None
        self.pending_count = None
        self.pending_age = None
        self.run = []
        self.run_open = False

    def _on_age(self, tok: Tok, toks: list[Tok], i: int) -> None:
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        if nxt is not None and nxt.kind in ("name", "kin"):  # "chhota Sunil", "chhota beta"
            self.pending_age = tok.value
            return
        target = self.run[-1] if self.run else self.last_person  # "Mahesh chhota hai"
        if target is not None:
            self._set_age(target, tok.value)
        else:
            self.pending_age = tok.value

    def _open_group(self, tok: Tok, prev_norm: str | None) -> None:
        res = G.resolve(self.speaker, tok.value, prev_norm)
        count, self.pending_count = self.pending_count, None
        age_hint, self.pending_age = self.pending_age, None
        self.run, self.run_open = [], False
        owner = self.last_person

        if res.relation == "self":  # the deceased himself: "mere pati ..."
            self.group = _Group(tok.value, "self", 1)
            return

        relation, ask, via = res.relation, res.ask, None
        generic = False
        parent_unknown = False

        if relation == "child_of_owner":  # "uske do bachche"
            if owner is not None and owner.relation_to_deceased in ("son", "daughter"):
                relation = f"grandchild_via_{owner.relation_to_deceased}"
                via, generic = owner, True
            else:
                relation, ask = "other", True
        elif tok.value in ("pota", "poti", "bahu"):
            via = owner if owner is not None and owner.relation_to_deceased == "son" else self._latest("son")
            parent_unknown = via is None
        elif tok.value in ("nati", "natin"):
            via = owner if owner is not None and owner.relation_to_deceased == "daughter" else self._latest("daughter")
            parent_unknown = via is None

        plural = tok.norm in G.PLURAL_FORMS
        n = count if count else (None if plural else 1)
        g = _Group(tok.value, relation, n)
        g.ask, g.parent_unknown, g.age_hint = ask, parent_unknown, age_hint
        flagged = ask or parent_unknown
        for _ in range(n or 0):
            self._new_person(g, via=via, flagged=flagged,
                             confidence=UNSURE_CONFIDENCE if flagged else FALLBACK_CONFIDENCE)
        if age_hint and n == 1:
            self._set_age(g.persons[0], age_hint)
            g.age_applied = True
        if generic:
            g.generic, g.owner = True, owner
        elif (self.generic_group is not None and via is not None
              and via is self.generic_group.owner and relation in G_GRANDCHILD_SPECIFIC):
            self._drop_group(self.generic_group)  # "do bachche ... ek pota ek poti"
            self.generic_group = None
        if generic:
            self.generic_group = g
        self.groups.append(g)
        self.group = g

    def _drop_group(self, g: _Group) -> None:
        for p in g.persons:
            if p in self.persons:
                self.persons.remove(p)
            self.via_of.pop(id(p), None)
        if g in self.groups:
            self.groups.remove(g)

    def _open_speaker_group(self) -> None:
        """"main Anil": the speaker names themself."""
        if self.speaker == "patni":
            relation = "wife"
        elif self.speaker == "beta_beti":
            relation = {"male": "son", "female": "daughter"}.get(self.gender or "", "other")
        else:
            return
        self.run, self.run_open = [], False
        g = _Group("speaker", relation, 1)
        g.gender_unknown = relation == "other"
        self._new_person(g, flagged=g.gender_unknown,
                         confidence=UNSURE_CONFIDENCE if g.gender_unknown else 0.9)
        self.groups.append(g)
        self.group = g
        self.speaker_made = True
        self.pending_count = None

    def _add_name(self, tok: Tok) -> None:
        self.pending_count = None
        name = tok.orig
        folded = G.fold(name)
        if folded in self.deceased_fold:
            return
        g = self.group
        if g is not None and g.relation == "self":
            self.detected_deceased = self.detected_deceased or name
            return

        placeholder = next((p for p in g.persons if p.name is None), None) if g else None
        existing = self._find_by_name(folded)
        in_this_group = existing is not None and g is not None and existing in g.persons
        if existing is not None and not (in_this_group and placeholder is not None):
            self.last_person = existing  # a name we already know: "Mahesh chhota hai"
            self._extend_run(existing)
            return

        if placeholder is not None:
            p = placeholder
        else:
            base = g
            if base is None:  # a bare name with no group is ignored unless "chhota Sunil"
                if self.pending_age is None:
                    return
                base = self.groups[-1] if self.groups else None
                if base is None:
                    return
            first = base.persons[0] if base.persons else None
            p = self._new_person(
                base, via=self.via_of.get(id(first)) if first else None,
                flagged=base.gender_unknown,
                confidence=UNSURE_CONFIDENCE if base.gender_unknown else FALLBACK_CONFIDENCE,
            )
            self.group = base
            g = base
        p.name = name
        self.last_person = p
        self._extend_run(p)
        if self.pending_age:
            self._set_age(p, self.pending_age)
            self.pending_age = None
        elif g is not None and g.age_hint and not g.age_applied:
            self._set_age(p, g.age_hint)
            g.age_applied = True

    def _set_residence(self, tok: Tok) -> None:
        if self.last_person is not None and G.fold(tok.orig) not in self.deceased_fold:
            self.last_person.residence = tok.orig

    def _on_marriage(self, toks: list[Tok], i: int) -> None:
        if self.last_person is None:
            return
        negated = False
        for t in toks[i + 1:i + 4]:
            if t.kind in ("end", "soft"):
                break
            if t.kind == "neg":
                negated = True
        self.last_person.marital_status = "unmarried" if negated else "married"

    def _mark(self, alive: bool) -> None:
        for p in self._targets():
            if alive:
                if id(p) not in self.dead_ids:  # "guzar gaye hain" must not flip back
                    p.alive = True
            else:
                p.alive = False
                self.dead_ids.add(id(p))

    # ---- main loop ---------------------------------------------------------
    def run_tokens(self, toks: list[Tok]) -> None:
        i, n = 0, len(toks)
        while i < n:
            t = toks[i]
            nxt = toks[i + 1] if i + 1 < n else None
            if t.kind not in ("name", "soft", "and"):
                self.run_open = False
            if t.kind == "end":
                self._end_sentence()
            elif t.kind == "count":
                self.pending_count = t.value
            elif t.kind == "age":
                self._on_age(t, toks, i)
            elif t.kind == "kin":
                self._open_group(t, toks[i - 1].norm if i else None)
            elif t.kind == "main":
                if nxt is not None and nxt.kind == "name":
                    self._open_speaker_group()
            elif t.kind == "sibsum":
                self.sibling_hint, self.pending_count = self.pending_count, None
            elif t.kind == "neg":
                if nxt is not None and nxt.kind in ("rahe", "alive"):  # "nahi rahe", "nahi hain"
                    self._mark(False)
                    i += 1
            elif t.kind == "dead":
                self._mark(False)
            elif t.kind == "alive":
                self._mark(True)
            elif t.kind == "marriage":
                self._on_marriage(toks, i)
            elif t.kind == "name":
                if nxt is not None and nxt.kind == "in":  # "Kanpur mein"
                    self._set_residence(t)
                else:
                    self._add_name(t)
            i += 1

    # ---- finish ------------------------------------------------------------
    def _ensure_speaker(self) -> tuple[Person, bool] | None:
        """The speaker is an heir too (widow, or the child speaking). Add them if unnamed."""
        if self.speaker == "patni":
            if any(p.relation_to_deceased == "wife" for p in self.persons):
                return None
            g = _Group("speaker", "wife", 1)
            p = self._new_person(g, confidence=0.9)
            self.groups.append(g)
            return p, False
        if self.speaker == "beta_beti" and not self.speaker_made:
            relation = {"male": "son", "female": "daughter"}.get(self.gender or "", "other")
            g = _Group("speaker", relation, 1)
            g.gender_unknown = relation == "other"
            p = self._new_person(g, flagged=g.gender_unknown,
                                 confidence=UNSURE_CONFIDENCE if g.gender_unknown else 0.9)
            self.groups.append(g)
            return p, g.gender_unknown
        return None

    def finish(self, text: str) -> ParseResult:
        qspecs: list[tuple[str, str, str, Person | None, list[dict[str, str]]]] = []

        def ask(kind: str, hi: str, ro: str, person: Person | None = None,
                options: list[dict[str, str]] | None = None) -> None:
            qspecs.append((kind, hi, ro, person, options or []))

        # plural with no number and no names: one unnamed placeholder + a question
        for g in self.groups:
            if g.count is None and not g.persons:
                p = self._new_person(g, flagged=True, confidence=UNSURE_CONFIDENCE)
                ask("missing",
                    f"{G.label(g.relation, plural=True)} कितने हैं और उनके नाम क्या हैं?",
                    f"{G.label(g.relation, plural=True, roman=True)} kitne hain aur unke naam kya hain?", p)

        speaker_added = self._ensure_speaker()

        sex_options = [{"value": "son", "label_hi": "बेटा"}, {"value": "daughter", "label_hi": "बेटी"}]

        def display(p: Person) -> tuple[str, str]:
            if p.name:
                return p.name, p.name
            return "ये", "ye"

        for g in self.groups:
            if g.gender_unknown:
                for p in g.persons:
                    hi, ro = display(p)
                    ask("relation", f"{hi} बेटा हैं या बेटी?", f"{ro} beta hain ya beti?", p, sex_options)
            elif g.ask:
                for p in g.persons:
                    hi, ro = display(p)
                    ask("relation", f"{hi} आपके कौन हैं?", f"{ro} aapke kaun hain?", p)
            elif g.parent_unknown and g.persons:
                ask("missing", f"{G.label(g.relation)} किसके बच्चे/पत्नी हैं?",
                    f"{G.label(g.relation, roman=True)} kiske hain?", g.persons[0])

        for g in self.groups:
            if g.ask or g.gender_unknown:
                continue
            unnamed = [p for p in g.persons if p.name is None and p.alive is not False]
            if len(unnamed) == 1:
                ask("missing", f"{G.label(g.relation)} का नाम क्या है?",
                    f"{G.label(g.relation, roman=True)} ka naam kya hai?", unnamed[0])
            elif len(unnamed) > 1:
                ask("missing",
                    f"{len(unnamed)} {G.label(g.relation, plural=True)} हैं। उनके नाम क्या हैं?",
                    f"{len(unnamed)} {G.label(g.relation, plural=True, roman=True)} hain. Unke naam kya hain?",
                    unnamed[0])

        if speaker_added is not None:
            p, needs_sex = speaker_added
            if needs_sex:
                ask("relation", "आप बेटा हैं या बेटी? आपका नाम क्या है?",
                    "Aap beta hain ya beti? Aapka naam kya hai?", p, sex_options)
            else:
                ask("missing", "आपका नाम क्या है?", "Aapka naam kya hai?", p)

        seen: dict[tuple[str, str], Person] = {}
        for p in self.persons:
            if p.name:
                key = (G.fold(p.name), p.relation_to_deceased)
                if key in seen:
                    ask("disambiguate", f"दो {p.name} हैं। बड़ा या छोटा?",
                        f"Do {p.name} hain. Bada ya chhota?", p,
                        [{"value": "elder", "label_hi": "बड़ा"}, {"value": "younger", "label_hi": "छोटा"}])
                seen.setdefault(key, p)

        if self.sibling_hint:
            kids = sum(1 for p in self.persons if p.relation_to_deceased in ("son", "daughter", "other"))
            if kids < self.sibling_hint:
                ask("missing", f"आप {self.sibling_hint} भाई-बहन हैं। बाकी कौन हैं?",
                    f"Aap {self.sibling_hint} bhai-behen hain. Baaki kaun hain?")

        for idx, p in enumerate(self.persons, 1):
            p.local_id = f"p{idx}"
        for p in self.persons:
            parent = self.via_of.get(id(p))
            p.via = parent.local_id if parent is not None else None

        questions = [
            Question(kind, hi, ro, person.local_id if person is not None else None, options)
            for kind, hi, ro, person, options in qspecs
        ]
        return ParseResult(
            persons=self.persons,
            questions=questions,
            flags=detect_flags(text),
            deceased_name=self.detected_deceased,
        )


G_GRANDCHILD_SPECIFIC = frozenset(
    {"grandson_via_son", "granddaughter_via_son", "grandson_via_daughter", "granddaughter_via_daughter"}
)


def parse_narration(
    transcript: str,
    speaker_relation: str,
    deceased_name: str | None = None,
    speaker_gender: str | None = None,
) -> ParseResult:
    """Extract persons from a spoken narration without any network or AI.

    speaker_relation: "patni" | "beta_beti" | "anya"
    speaker_gender:   "male" | "female" | None (only used when a son/daughter speaks)
    Raises AudioUnclear when the transcript is too short to use.
    """
    if speaker_relation not in SPEAKER_RELATIONS:
        raise ValueError(f"speaker_relation must be one of {SPEAKER_RELATIONS}")
    text = SIBLING_SUMMARY_RE.sub(f" {G.SIBLING_SUMMARY} ", transcript or "")
    toks = [_classify(w) for w in TOKEN_RE.findall(text)]
    if sum(1 for t in toks if t.kind not in ("end", "soft")) < MIN_WORDS:
        raise AudioUnclear("Transcript too short")
    parser = _Parser(speaker_relation, deceased_name, speaker_gender)
    parser.run_tokens(toks)
    result = parser.finish(transcript)
    if result.deceased_name is None:
        result.deceased_name = deceased_name
    return result


_NON_NAME_WORDS = G.STOP


def extract_fallback(
    transcript: str,
    speaker_relation: str,
    deceased_name: str | None = None,
    speaker_gender: str | None = None,
) -> dict[str, Any]:
    """Compatibility wrapper returning the LLM-schema dict from parse_narration."""
    return parse_narration(
        transcript,
        speaker_relation,
        deceased_name=deceased_name,
        speaker_gender=speaker_gender,
    ).to_llm_json()
