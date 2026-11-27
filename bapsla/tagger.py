"""Caption-based tagging with era awareness ("Swamishri" = guru of that era)."""
from __future__ import annotations

from bapsla import config

GURU_IDS = ("mahant-swami", "pramukh-swami")


def tag_caption(caption: str, page_title: str = "", page_guru: str = "mahant-swami") -> list[str]:
    rules = config.tags()
    text = f"{caption} {page_title}".lower()
    cap = caption.lower()
    out: set[str] = set()
    for subject, words in rules["subjects"].items():
        # "swamishri" is era-dependent; resolve it to the page's guru below.
        words = [w for w in words if w not in ("swamishri",)]
        if any(w in cap for w in words):
            out.add(f"subject:{subject}")
    if "swamishri" in cap:
        out.add(f"subject:{page_guru}")
        if page_guru != "mahant-swami":
            out.discard("subject:mahant-swami")
    for scene, words in rules["scenes"].items():
        if any(w in text for w in words):
            out.add(f"scene:{scene}")
    for fest, spec in config.festivals().items():
        if any(k in text for k in spec.get("keywords", [])):
            out.add(f"festival:{fest}")
    if any(w in cap for w in rules["negative"]["words"]):
        out.add("quality:low-hero")
    if not caption.strip():
        out.add("caption:none")
    return sorted(out)


def primary_subject(tags: list[str]) -> str | None:
    order = ["bhagwan-swaminarayan", "mahant-swami", "pramukh-swami", "yogiji-maharaj",
             "shastriji-maharaj", "bhagatji-maharaj", "gunatitanand-swami"]
    present = {t.split(":", 1)[1] for t in tags if t.startswith("subject:")}
    return next((s for s in order if s in present), None)
