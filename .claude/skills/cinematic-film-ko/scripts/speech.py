"""How long text takes to say, in Latin-letter units, so English and Korean lines share one clock.

The original scripts counted only a-z, which makes a Korean line zero letters long: every word lands
at the start of its line and takes cannot be split. English reads at about 14.5 letters per second and
Korean at about 5.8 syllables per second, so one Hangul syllable counts as 2.5 letters.
"""
import re

HANGUL_UNITS = 2.5
_LATIN = re.compile(r"[A-Za-z]")
_HANGUL = re.compile(r"[\uac00-\ud7a3]")


def units(text):
    """Speaking length of `text`: 1 per Latin letter, 2.5 per Hangul syllable."""
    return len(_LATIN.findall(text)) + HANGUL_UNITS * len(_HANGUL.findall(text))


def has_hangul(text):
    return bool(_HANGUL.search(text))
