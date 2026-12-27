"""v5: analyytikko-otsikoiden tulkinta säännöillä.

Suositusotsikossa on kaksi yhtiötä: suosituksen antaja (pankki) ja kohde. Haku pankin nimellä liitti
uutisen pankkiin ("Danske Bank cuts price target for Vestas" -> Danske), ja kielimalli luki suunnan
väärin 17 %:ssa selvistä tapauksista ("Inderes cuts Evli to Reduce" -> +0,72). Tässä luetaan:
  antaja  – pankki, joka tekee suosituksen; uutinen ei koske sitä
  suunta  – suosituksen tai tavoitehinnan nosto (+) / lasku (−), myös luvuista ("to $50 From $52")
"""
from __future__ import annotations

import re

# Listatut suosituksen antajat: tunnus -> nimi otsikossa
ANTAJAT = {
    "DANSKE.CO": r"danske(?: bank)?", "NDA-FI.HE": r"nordea(?: bank)?", "SEB-A.ST": r"seb",
    "SHB-A.ST": r"(?:svenska )?handelsbanken", "SWED-A.ST": r"swedbank", "DNB.OL": r"dnb(?: carnegie| markets)?",
    "EVLI.HE": r"evli", "JPM": r"jp ?morgan(?: chase(?: & co\.?)?)?|j\.p\. ?morgan", "GS": r"goldman(?: sachs)?",
    "MS": r"morgan stanley", "C": r"citi(?:group)?", "BAC": r"bank of america|bofa(?: securities)?",
    "WFC": r"wells fargo", "RJF": r"raymond james", "TFC": r"truist(?: financial| securities)?",
    "KEY": r"keybanc|keycorp", "PNC": r"pnc", "USB": r"u\.?s\.? bancorp", "MCO": r"moody'?s", "SPGI": r"s&p global",
}
MUUT = (r"barclays|ubs|jefferies|bernstein|hsbc|deutsche bank|berenberg|kepler(?: cheuvreux)?|inderes|"
        r"carnegie|pareto|abg(?: sundal collier)?|oddo(?: bhf)?|rbc|bmo|td cowen|stifel|mizuho|evercore|"
        r"needham|piper sandler|wedbush|exane|societe generale|santander|op|redeye|arctic|fearnley")

SUOSITUS = re.compile(
    r"price target|target price|\bPT\b|\bupgrad|\bdowngrad|\brating\b|suositu|tavoitehin|riktkurs|"
    r"\b(overweight|underweight|outperform|underperform|equal-?weight)\b|(initiates?|resumes?|assumes?) coverage|coverage (of|on)|"
    r"\b(to|at|a) (buy|sell|hold|reduce|neutral|accumulate)\b|target to \W?\d|\brecomm|osta-|myy-", re.I)
_VERBI = (r"(?:raises?|cuts?|lowers?|trims?|hikes?|lifts?|boosts?|slashes|upgrades?|downgrades?|maintains?|keeps?|"
          r"reiterates?|reaffirms?|adjusts?|initiate[sd]?|resumes?|assumes?|starts?|sets?|gives?|remains?|sticks?|"
          r"turns?|sees?|rates?|recommends?|double[- ]downgrades?|nostaa|laskee|toistaa|aloittaa|höjer|sänker)")

_YLOS = re.compile(
    r"\bupgrad(e|es|ed)\b|(raises?|hikes?|lifts?|boosts?|increases?)\b.{0,70}?(target|\bPT\b|to (buy|hold|neutral|accumulate|"
    r"overweight|outperform)|view|rating)|(target|\bPT\b).{0,30}?(raised|lifted|hiked|increased|boosted)|"
    r"(nostaa|nosti|höjer).{0,70}?(suositu|tavoitehin|riktkurs|osta)|turns? bullish", re.I)
_ALAS = re.compile(
    r"\bdowngrad(e|es|ed)\b|(cuts?|lowers?|trims?|slashes|reduces)\b.{0,70}?(target|\bPT\b|to (sell|hold|neutral|reduce|"
    r"underweight|underperform|equal)|recomm|rating)|(target|\bPT\b).{0,30}?(cut|lowered|trimmed|slashed|reduced)|"
    r"rating (cut|lowered)|(laskee|laski|sänker).{0,70}?(suositu|tavoitehin|riktkurs|myy)|turns? bearish", re.I)
_LUVUT = re.compile(r"(?:to|at)\s+[^\d\s]{0,4}\s?([\d,]+(?:\.\d+)?)\D{0,18}?\bfrom\s+[^\d\s]{0,4}\s?([\d,]+(?:\.\d+)?)", re.I)
_SULUT = re.compile(r"(?:to|at)\s+(?:[A-Za-z€$£]{1,9}\s?)?([\d,]+(?:\.\d+)?)(?:\s?[A-Za-z€$£ ]{0,20})?\s?\((?:[A-Za-z€$£]{1,4}\s?)?([\d,]+(?:\.\d+)?)\)", re.I)
_NOSTO_SUOSITUS = re.compile(r"\bupgrad", re.I)
_LASKU_SUOSITUS = re.compile(r"\bdowngrad|to (sell|reduce|underweight|underperform)\b", re.I)


def on_suositus(otsikko: str) -> bool:
    return bool(SUOSITUS.search(otsikko))


def antaja(otsikko: str) -> str | None:
    """Suosituksen antajan tunnus ("MUU" = listaamaton talo) tai None, jos antaja ei selviä."""
    talot = list(ANTAJAT.items()) + [("MUU", MUUT)]
    # 1) "... by/at/from Morgan Stanley", "at Wells Fargo" (viimeinen osuma ratkaisee)
    paras = None
    for t, nimi in talot:
        for m in re.finditer(rf"\b(?:by|at|from|as)\s+(?:{nimi})\b", otsikko, re.I):
            if paras is None or m.start() > paras[0]:
                paras = (m.start(), t)
    # 2) "Danske Bank cuts ...", "LVMH : Goldman Sachs keeps ..."  (tekijä + verbi) on vahvin merkki
    for t, nimi in talot:
        if re.search(rf"\b(?:{nimi})(?:'s)?(?: a/s| securities| analysts?)?:?\s+{_VERBI}\b", otsikko, re.I):
            return t
    if paras:
        return paras[1]
    for t, nimi in talot:       # 3) "Following Goldman Sachs Downgrade", "gets Morgan Stanley upgrade"
        if re.search(rf"\b(?:{nimi})\s+(?:upgrade|downgrade|raise|cut|price target|rating|equal|overweight|underweight|buy|sell)",
                     otsikko, re.I) and re.search(r"\b(following|after|gets?|on|receives?)\s+(?:\w+\s+)?" + f"(?:{nimi})", otsikko, re.I):
            return t
    return None


def _luku(x: str) -> float:
    return float(x.replace(",", ""))


def suunta(otsikko: str) -> float | None:
    """Tunnelma −0,7…+0,7 säännöistä, tai None jos suunta ei näy otsikosta."""
    tavoite = 0
    for r in (_LUVUT, _SULUT):
        m = r.search(otsikko)
        if m and re.search(r"target|\bPT\b|tavoitehin", otsikko, re.I):
            try:
                uusi, vanha = _luku(m.group(1)), _luku(m.group(2))
            except ValueError:
                continue
            if vanha > 0 and 0.2 < uusi / vanha < 5:
                tavoite = 1 if uusi > vanha * 1.005 else -1 if uusi < vanha * 0.995 else 0
                break
    if _NOSTO_SUOSITUS.search(otsikko) and not re.search(r"\bdowngrad", otsikko, re.I):
        return 0.7
    if _LASKU_SUOSITUS.search(otsikko) and not re.search(r"\bupgrad|reiterat|maintain|keeps|remains", otsikko, re.I):
        return -0.7
    if tavoite:
        return 0.4 * tavoite
    y, a = bool(_YLOS.search(otsikko)), bool(_ALAS.search(otsikko))
    if y != a:
        return 0.4 if y else -0.4
    return None
