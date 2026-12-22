"""Explainable ordering of shop listings. Scores do not represent stock probabilities."""
import re

PARTS = re.compile(r"\b(?:electronic(?:s)? (?:parts|components?)|composants? électroniques?|arduino|raspberry pi|esp32|robotics?|robotique|microcontrollers?|breadboards?|soldering|maker supplies)\b")
REPAIR = re.compile(r"\b(?:smartphones?|mobile phones?|phone repair|iphone|téléphonie|tv repair)\b")


def relevance(shop):
    """Use category evidence first. Treat shop names as weaker clues."""
    kind = shop.get("kind")
    if not kind and not shop.get("source"):
        return 3, "Component supplier in the curated Paris directory"
    if kind == "Electronic parts":
        return 3, "Listed under electronic parts on OpenStreetMap"
    if kind == "Radio electronics":
        return 2, "Listed under radio electronics on OpenStreetMap"
    name = re.sub(r"[^\w]+", " ", shop["name"].casefold())
    if PARTS.search(name):
        return 2, "Shop name suggests components or maker supplies"
    if REPAIR.search(name):
        return 0, "Shop name suggests phones or repairs"
    return 1, "General electronics listing with no specific parts evidence"


def rank_shops(shops, order="Component relevance", hide_general=False):
    ranked = []
    for shop in shops:
        score, reason = relevance(shop)
        if hide_general and score < 2:
            continue
        ranked.append({**shop, "score": score, "reason": reason})
    if order == "Nearest first":
        return sorted(ranked, key=lambda s: (s["km"], s["name"].casefold()))
    return sorted(ranked, key=lambda s: (-s["score"], s["km"], s["name"].casefold()))
