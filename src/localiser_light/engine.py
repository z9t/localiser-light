from __future__ import annotations

import re
from dataclasses import dataclass, asdict

SUPPORTED_REGIONS = ("au", "us", "uk", "ca")

# Deliberately small and conservative. Full Regionaliser has richer datasets.
SPELLING_TO_COMMONWEALTH = {
    "color": "colour",
    "colors": "colours",
    "colored": "coloured",
    "coloring": "colouring",
    "favorite": "favourite",
    "favorites": "favourites",
    "honor": "honour",
    "honors": "honours",
    "honored": "honoured",
    "honoring": "honouring",
    "organize": "organise",
    "organizes": "organises",
    "organized": "organised",
    "organizing": "organising",
    "organization": "organisation",
    "organizations": "organisations",
    "analyze": "analyse",
    "analyzes": "analyses",
    "analyzed": "analysed",
    "analyzing": "analysing",
    "center": "centre",
    "centers": "centres",
    "meter": "metre",
    "meters": "metres",
    "theater": "theatre",
    "theaters": "theatres",
    "catalog": "catalogue",
    "catalogs": "catalogues",
    "traveled": "travelled",
    "traveling": "travelling",
    "traveler": "traveller",
    "travelers": "travellers",
    "license": "licence",
}
SPELLING_TO_US = {v: k for k, v in SPELLING_TO_COMMONWEALTH.items()}
# Avoid changing verb/noun ambiguous words globally.
for ambiguous in ("licence",):
    SPELLING_TO_US.pop(ambiguous, None)

VOCAB = {
    "au": {
        "sidewalk": "footpath",
        "gas station": "servo",
        "gasoline": "petrol",
        "candy": "lollies",
        "trash": "rubbish",
        "trash can": "bin",
        "cell phone": "mobile",
        "zip code": "postcode",
        "line": "queue",
    },
    "uk": {
        "sidewalk": "pavement",
        "gas station": "petrol station",
        "gasoline": "petrol",
        "candy": "sweets",
        "trash": "rubbish",
        "trash can": "bin",
        "cell phone": "mobile",
        "zip code": "postcode",
        "line": "queue",
    },
    "ca": {
        "sidewalk": "sidewalk",
        "gas station": "gas station",
        "zip code": "postal code",
        "cell phone": "cellphone",
    },
    "us": {
        "footpath": "sidewalk",
        "pavement": "sidewalk",
        "petrol station": "gas station",
        "petrol": "gas",
        "rubbish": "trash",
        "postcode": "zip code",
        "mobile phone": "cell phone",
        "mobile": "cell phone",
        "queue": "line",
        "lollies": "candy",
        "sweets": "candy",
    },
}

DETECT_MARKERS = {
    "au": {"opal card": 4, "woolies": 4, "centrelink": 4, "medicare card": 3, "servo": 3, "smoko": 3, "footpath": 2},
    "uk": {"nhs": 4, "postcode": 2, "pavement": 2, "queue": 1, "colour": 1, "favourite": 1},
    "ca": {"postal code": 3, "toque": 3, "loonie": 3, "hydro bill": 3, "colour": 1, "favourite": 1},
    "us": {"zip code": 3, "sidewalk": 2, "gas station": 2, "color": 1, "favorite": 1},
}

BASELINE_WORDS = set('''
a an and are as at be by for from has have he her his i in is it its liked near of on or our she that the their they this to was we were with you your weird walked went before after mentioned paid plans law group include includes criminal filing project text
'''.split())

@dataclass
class Result:
    text: str
    region: str | None = None
    changes: list[dict[str, str]] | None = None
    notes: list[str] | None = None

    def as_dict(self):
        return asdict(self)


def preserve_case(src: str, dst: str) -> str:
    if src.isupper():
        return dst.upper()
    if src[:1].isupper():
        return dst[:1].upper() + dst[1:]
    return dst


def replace_term(text: str, source: str, target: str, kind: str, changes: list[dict[str, str]]) -> str:
    pattern = re.compile(r"(?<![\w’'-])" + re.escape(source) + r"(?![\w’'-])", re.IGNORECASE)
    def repl(match: re.Match[str]) -> str:
        out = preserve_case(match.group(0), target)
        changes.append({"kind": kind, "from": match.group(0), "to": out})
        return out
    return pattern.sub(repl, text)


def contextual_rewrites(text: str, region: str, changes: list[dict[str, str]]) -> str:
    if region in {"au", "uk"}:
        text = re.sub(r"(?i)(\bpractice\b)(?=\s+(?:law|medicine|professionally|daily|regularly))", lambda m: _change(m, "practise", changes, "spelling"), text)
        text = re.sub(r"(?i)(\bbank\s+)check\b", lambda m: m.group(1) + _change_word("check", "cheque", changes, "spelling"), text)
        text = re.sub(r"(?im)^(\s{0,3}#{0,6}\s*)license(\s*[:#-]*\s*)$", lambda m: m.group(1) + _change_word("license", "licence", changes, "spelling") + m.group(2), text)
    return text


def _change(match: re.Match[str], target: str, changes: list[dict[str, str]], kind: str) -> str:
    return _change_word(match.group(0), target, changes, kind)


def _change_word(src: str, target: str, changes: list[dict[str, str]], kind: str) -> str:
    out = preserve_case(src, target)
    changes.append({"kind": kind, "from": src, "to": out})
    return out


def regionalise(text: str, region: str = "au", density: str = "light") -> Result:
    region = region.lower().strip()
    if region not in SUPPORTED_REGIONS:
        raise ValueError(f"Unsupported region {region!r}; expected one of {', '.join(SUPPORTED_REGIONS)}")
    changes: list[dict[str, str]] = []
    out = text
    vocab = VOCAB.get(region, {})
    for source, target in sorted(vocab.items(), key=lambda item: len(item[0]), reverse=True):
        if source != target:
            out = replace_term(out, source, target, "vocabulary", changes)
    spellings = SPELLING_TO_US if region == "us" else SPELLING_TO_COMMONWEALTH if region in {"au", "uk", "ca"} else {}
    for source, target in sorted(spellings.items(), key=lambda item: len(item[0]), reverse=True):
        out = replace_term(out, source, target, "spelling", changes)
    out = contextual_rewrites(out, region, changes)
    notes = [
        "Localiser Light is dependency-free and conservative.",
        "Use full Regionaliser/localiser for cultural context, richer data, and optional Stanza protection.",
    ]
    return Result(text=out, region=region, changes=changes, notes=notes)


def detect_region(text: str, regions: list[str] | None = None) -> dict:
    hay = text.lower()
    wanted = regions or list(SUPPORTED_REGIONS)
    candidates = []
    for region in wanted:
        score = 0
        evidence = []
        for marker, weight in DETECT_MARKERS.get(region, {}).items():
            if re.search(r"(?<![\w’'-])" + re.escape(marker) + r"(?![\w’'-])", hay):
                score += weight
                evidence.append({"marker": marker, "weight": weight})
        candidates.append({"region": region, "score": score, "evidence": evidence})
    candidates.sort(key=lambda c: c["score"], reverse=True)
    top = candidates[0]["score"] if candidates else 0
    confidence = "unknown" if top == 0 else "low" if top < 3 else "medium" if top < 6 else "high"
    return {
        "text": text,
        "candidates": candidates,
        "confidence": confidence,
        "notes": ["Evidence scoring only; this is not proof of writer identity, nationality, or location."],
    }


def analyse(text: str) -> dict:
    words = re.findall(r"[A-Za-z][A-Za-z’'-]*", text)
    counts: dict[str, int] = {}
    first: dict[str, str] = {}
    for word in words:
        key = word.lower().replace("’", "'")
        counts[key] = counts.get(key, 0) + 1
        first.setdefault(key, word)
    non_baseline = [
        {"term": first[word], "count": count, "reason": "not_in_tiny_baseline"}
        for word, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        if word not in BASELINE_WORDS and len(word) > 1
    ]
    return {
        "text": text,
        "non_baseline": non_baseline[:80],
        "known_evidence": detect_region(text),
        "notes": ["Tiny baseline is for quick triage only; names, brands, jargon, and typos are expected false positives."],
    }
