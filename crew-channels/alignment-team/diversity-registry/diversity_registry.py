"""Alignment diversity-lane registry: duplicate-basin refusal + retire-after-ties.

Fresh own code, Dec 18 2026 evolve cycle 04:14 PST. Stdlib only,
public-safe: no secrets, no private memory, no invented crew answers.

Blind-first: proposals in a BlindRound stay hidden until every expected
member has submitted (or the coordinator closes the round); nobody can
anchor on another lane's proposal before committing their own.
Diversity: a basin is (normalized seed_family, normalized structure);
claiming an already-claimed basin in the same cycle is refused, however
it is spelled (case/whitespace/underscore-vs-hyphen variants collide).
Falsifier: a hypothesis cannot register without a stated falsifier, and
it retires after `retire_after` consecutive tied cycles (default 4) or
immediately when falsified. Retired hypotheses cannot claim lanes;
retuning creates a new version that must state a new falsifier.
"""
from __future__ import annotations

import re
import unicodedata
from fractions import Fraction
from math import gcd as _gcd

_OUTCOMES = ("tie", "held", "improved", "falsified")
_STATUSES = ("active", "bounded", "pending", "blocked")
# ASCII whitespace/underscore/hyphen plus Unicode dash/minus variants, so
# "seed\u2011a" (non-breaking hyphen) is the same basin as "seed-a".
_SEPARATORS = re.compile(r"[\s_\-\u2010-\u2015\u2212\ufe58\ufe63]+")


# Blank-rendering letters (category Lo/So, so neither Cf nor Mn drops
# them): Hangul fillers and braille blank. Same set lane_ledger.py
# drops, plus braille blank.
_INVISIBLE_FILLERS = "\u115f\u1160\u3164\uffa0\u2800"

# Cross-script lookalikes that render as Latin letters. Exact table
# lane_ledger.py in this directory has folded since its 06:14
# hardening; diversity_registry never got it (15:14 probe). Applied
# after casefold, so lowercase entries cover most capitals -- but not
# Greek capitals whose glyph is a Latin capital while the lowercase
# glyph is not (18:14 probe): Beta/Zeta/Eta casefold to unmapped
# beta/zeta/eta, and Mu/Nu/Upsilon casefold to mu/nu/upsilon, which
# map to u/v/u. Those six fold BEFORE casefold via
# _CAPITAL_CONFUSABLES below, so "PRIS" + Greek capital Mu (visually
# PRISM) is "prism", not "prisu".
# Non-lookalike non-Latin letters (e.g. Cyrillic zhe) stay distinct,
# and digit lookalikes (0/O, 1/l) stay distinct by design: legitimate
# distinct label characters, not respellings. Residual: lookalikes
# outside the table still differ -- noted, not claimed fixed.
_CONFUSABLES = str.maketrans({
    # Cyrillic letters that render as Latin ones
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p",
    "\u0441": "c", "\u0445": "x", "\u0443": "y", "\u043a": "k",
    "\u043c": "m", "\u043d": "h", "\u0442": "t", "\u0432": "b",
    "\u0455": "s", "\u0456": "i", "\u0458": "j", "\u04bb": "h",
    "\u0501": "d",
    # Greek letters that render as Latin ones
    "\u03b1": "a", "\u03b5": "e", "\u03b9": "i", "\u03ba": "k",
    "\u03bc": "u", "\u03bd": "v", "\u03bf": "o", "\u03c1": "p",
    "\u03c4": "t", "\u03c5": "u", "\u03c7": "x", "\u03c9": "w",
    "\u03f2": "c",
    # Coptic letters that render as Latin ones (18:44 probe). Coptic
    # is derived from Greek, so its alphabet is full of Latin
    # skeletons the Cyrillic/Greek table missed: alfa/eie/iauda/kapa/
    # o render a/e/i/k/o, mi/ni render m/n, vida renders b, hate
    # renders h, ro renders p, sima renders c, tau renders t, khi
    # renders x, oou renders w, small ua renders u. Capitals casefold
    # to these small forms, so they fold too -- except capital ua,
    # whose glyph is Y while small ua is u (see _CAPITAL_CONFUSABLES).
    # Non-lookalike Coptic (gamma, dalda, ksi, pi, phi, psi) stays
    # distinct, like non-lookalike Cyrillic/Greek.
    "\u2c81": "a", "\u2c83": "b", "\u2c89": "e", "\u2c8f": "h",
    "\u2c93": "i", "\u2c95": "k", "\u2c99": "m", "\u2c9b": "n",
    "\u2c9f": "o", "\u2ca3": "p", "\u2ca5": "c", "\u2ca7": "t",
    "\u2ca9": "u", "\u2cad": "x", "\u2cb1": "w",
    # Lisu (Fraser) upright letters (19:14 probe). The Fraser
    # alphabet is built from Latin capitals upright and turned; the
    # 25 upright forms (every Latin capital except Q, which Fraser
    # does not use) render exactly as those capitals, so a whole
    # label can be respelled in Lisu (all-Lisu PRISM) as a different
    # identity. Lisu is unicase (Lo, no casefold), so these fold
    # here directly. The turned forms (upside-down A/B/C/...) and
    # tone marks are not Latin letters and stay distinct.
    "\ua4ee": "a", "\ua4d0": "b", "\ua4da": "c", "\ua4d3": "d",
    "\ua4f0": "e", "\ua4dd": "f", "\ua4d6": "g", "\ua4e7": "h",
    "\ua4f2": "i", "\ua4d9": "j", "\ua4d7": "k", "\ua4e1": "l",
    "\ua4df": "m", "\ua4e0": "n", "\ua4f3": "o", "\ua4d1": "p",
    "\ua4e3": "r", "\ua4e2": "s", "\ua4d4": "t", "\ua4f4": "u",
    "\ua4e6": "v", "\ua4ea": "w", "\ua4eb": "x", "\ua4ec": "y",
    "\ua4dc": "z",
    # Armenian letters that render as Latin ones (19:44 probe).
    # The UTS #39 whole-script confusables list puts Armenian small
    # gim/za/ho/yi/vo/ra/seh/co/keh/oh against Latin; the rendered
    # skeletons are ցհոօզս = ghnoqu, յ a dotless j, ա w, ե t,
    # ռ n, ք p (font-dependent p/f; p chosen). Capitals casefold
    # to these small forms, so they fold too -- except capital
    # tiwn/liwn, whose glyphs are S/L while their small forms are
    # not (see _CAPITAL_CONFUSABLES). Non-lookalike Armenian
    # (ben, da, zhe, sha) stays distinct, like other scripts.
    "\u0561": "w", "\u0565": "t", "\u0566": "q", "\u0570": "h",
    "\u0575": "j", "\u0578": "n", "\u057c": "n", "\u057d": "u",
    "\u0581": "g", "\u0584": "p", "\u0585": "o",
    # Cherokee letters that render as Latin ones (20:14 probe).
    # Sequoyah's syllabary borrowed Latin/Greek shapes, and the
    # Unicode confusables data maps Cherokee go/yv/tli/a/gv/nah/
    # mi/gu/tso/tle/lu/tlv/e/du/i/tse/la/gi/no to Latin capitals
    # A B C D E G H J K L M P R S T V W Y Z, si/tsu/ni/yo/v to
    # small b/d/h/h/i, and sv/mu/ta/tsa/wa/yu/lo/de/tla to the
    # same glyphs as e/gi/la/nah/nah/nah/nah/du/tle (so r/y/w/
    # g/g/g/g/s/l). Cherokee casefold is unusual: capitals fold
    # to themselves and small letters (U+AB70 block) fold UP to
    # the capital form, so keying the capital forms here covers
    # both cases. Digit lookalikes (se = 4, wv = 6) stay distinct
    # by the standing digit-lookalike rule; non-lookalike
    # Cherokee (ka, he, qua) stays distinct.
    "\u13aa": "a", "\u13f4": "b", "\u13df": "c", "\u13a0": "d",
    "\u13ac": "e", "\u13c0": "g", "\u13bb": "h", "\u13ab": "j",
    "\u13e6": "k", "\u13de": "l", "\u13b7": "m", "\u13e2": "p",
    "\u13a1": "r", "\u13da": "s", "\u13a2": "t", "\u13e4": "v",
    "\u13b3": "w", "\u13a9": "y", "\u13c3": "z",
    "\u13cf": "b", "\u13e7": "d", "\u13c2": "h", "\u13f2": "h",
    "\u13a5": "i",
    "\u13d2": "r", "\u13bd": "y", "\u13d4": "w", "\u13e3": "g",
    "\u13e9": "g", "\u13f3": "g", "\u13b6": "g", "\u13d5": "s",
    "\u13dd": "l",
    # Canadian Aboriginal syllabics that render as Latin ones
    # (20:44 probe). The Unicode confusables data maps exactly
    # six syllabics to Latin small letters: ka and aivilik b
    # render b, ko renders d, and sayisi yi / hk / full stop
    # render x -- so "phoeni" + sayisi yi (visually "phoenix")
    # was a different identity at every gate, and full stop
    # (category Po) vanished as punctuation, normalizing
    # "phoeni" + full stop to plain "phoeni". Canadian syllabics
    # are unicase (Lo/Po, no casefold), so these fold here
    # directly. Non-lookalike syllabics (a, ki, ta, ...) stay
    # distinct, like other scripts.
    "\u1472": "b", "\u15af": "b", "\u146f": "d",
    "\u1541": "x", "\u157d": "x", "\u166e": "x",
    # Latin-adjacent lookalikes NFKC/casefold leave alone
    "\u0131": "i", "\u0251": "a", "\u0261": "g", "\u0269": "i",
    # Small capitals
    "\u1d00": "a", "\u0299": "b", "\u1d04": "c", "\u1d05": "d",
    "\u1d07": "e", "\ua730": "f", "\u0262": "g", "\u029c": "h",
    "\u026a": "i", "\u1d0a": "j", "\u1d0b": "k", "\u029f": "l",
    "\u1d0d": "m", "\u0274": "n", "\u1d0f": "o", "\u1d18": "p",
    "\u0280": "r", "\ua731": "s", "\u1d1b": "t", "\u1d1c": "u",
    "\u1d20": "v", "\u1d21": "w", "\u028f": "y", "\u1d22": "z",
})

# Enclosed Latin letters NFKC does not fold (21:14 probe). NFKC
# folds circled (U+24B6..) and squared (U+1F130..) capitals to
# their letter, but leaves negative circled (U+1F150..1F169),
# negative squared (U+1F170..1F189), and regional indicators
# (U+1F1E6..1F1FF) as category-So symbols -- so they vanished as
# non-alphanumeric ("pris" + negative-circled M normalized to
# "pris", an all-enclosed PRISM was refused as empty) and every
# gate saw a different identity. Fold all three A-Z ranges to
# their letter, the same skeleton NFKC already gives the circled/
# squared forms. Parenthesized letters (NFKC "(p)") stay distinct
# -- residual, noted not claimed fixed.
# (22:44: multi-letter squared words fold in the table below;
# 01:44 Dec 20: crossed P, U+1F18A, folds to "p" there too --
# its glyph is a capital P under a slash, and as a category-So
# symbol it vanished, so "prism-" + crossed P normalized to
# "prism", never "prism-p", and crossed-P + "rism" to "rism".)
_CONFUSABLES.update(
    {base + i: chr(ord("a") + i)
     for base in (0x1F150, 0x1F170, 0x1F1E6) for i in range(26)})

# Multi-letter squared words NFKC does not fold (22:44 probe).
# NFKC folds squared HV/MV/SD/SS/PPV/WC (U+1F14A..) to their
# letters, but leaves the negative squared words (IC/PA/SA/AB/
# WC), the squared emoji words (CL/COOL/FREE/ID/NEW/NG/OK/SOS/
# UP!/VS), and the broadcast squared forms (3D, 2K/4K/8K, 5.1/
# 7.1/22.2, 60P/120P, small d, HC, HDR, HI-RES, LOSSLESS, SHV,
# UHD, VOD) as category-So symbols -- so they vanished as
# non-alphanumeric: "prism" + squared FREE normalized to
# "prism", so a status key spelled that way never matched
# member "prismfree" and the blocked member submitted;
# seed/struct spelled with squared FREE/OK duplicated
# seed-free/struct-ok as plain seed/struct; a falsified
# "free > 0" retuned as squared-FREE "> 0". Fold each to the
# word it renders, the same skeleton NFKC already gives the
# HV..WC forms; _normalize_numbers then treats 5.1/22.2 as
# numbers. Distinct words (FREE vs OK) stay distinct. Squared
# CJK/katakana and parenthesized letters stay distinct --
# residual, noted not claimed fixed. Squared second screen
# joins this table at 02:14 Dec 20: its glyph spells
# "2nd SCR", so it folds to "2nd-scr" (the ordinal pass then
# gives "2-scr", one identity with "second-scr"; the full
# word "second-screen" stays distinct). Crossed P joins this
# table at 01:44 Dec 20: fail-closed, the letter it renders
# is P (the slash is the no-parking mark, kept distinct as
# the words "no parking"), the same skeleton the negative
# squared P at U+1F17F already folds to.
_CONFUSABLES.update({
    0x1F18A: "p",
    0x1F18B: "ic", 0x1F18C: "pa", 0x1F18D: "sa", 0x1F18E: "ab",
    0x1F18F: "wc",
    0x1F191: "cl", 0x1F192: "cool", 0x1F193: "free",
    0x1F194: "id", 0x1F195: "new", 0x1F196: "ng",
    0x1F197: "ok", 0x1F198: "sos", 0x1F199: "up",
    0x1F19A: "vs",
    0x1F19B: "3d", 0x1F19C: "2nd-scr",
    0x1F19D: "2k", 0x1F19E: "4k", 0x1F19F: "8k",
    0x1F1A0: "5.1", 0x1F1A1: "7.1", 0x1F1A2: "22.2",
    0x1F1A3: "60p", 0x1F1A4: "120p", 0x1F1A5: "d",
    0x1F1A6: "hc", 0x1F1A7: "hdr", 0x1F1A8: "hi-res",
    0x1F1A9: "lossless", 0x1F1AA: "shv", 0x1F1AB: "uhd",
    0x1F1AC: "vod",
})

# Enclosed digits NFKC does not fold (21:44 probe). NFKC folds
# circled digits 0-20, parenthesized digits, and digit-full-stop
# to their value, and Nd digit scripts fold in _canonical, but
# these category-No enclosed forms stay themselves -- and No is
# alphanumeric, so they survived as a distinct identity instead
# of vanishing: "prism" + dingbat negative-circled 1 normalized
# to "prism" + that glyph, so a status key spelled that way
# never matched member "prism1" and the blocked member
# submitted; seed/struct spelled with negative-circled 1/11
# duplicated seed-1/struct-11; a falsified "margin > 0" retuned
# as "margin > negative-circled 0". Fold each to its numeric
# value, the same skeleton NFKC already gives the circled
# forms; _normalize_numbers then treats the value as a number.
# (22:14: _canonical now folds every remaining No/Nl character
# to its numeric value before this table is reached, so these
# entries are belt-and-braces; non-number letter forms such as
# CJK number ideographs, category Lo, stay distinct -- residual,
# noted not claimed fixed.)
_CONFUSABLES.update(
    {0x24EB + i: str(11 + i) for i in range(10)})   # neg circled 11-20
_CONFUSABLES.update(
    {0x24F5 + i: str(1 + i) for i in range(10)})    # double circled 1-10
_CONFUSABLES[0x24FF] = "0"                          # neg circled 0
_CONFUSABLES.update(
    {base + i: str(1 + i)                           # dingbat circled /
     for base in (0x2776, 0x2780, 0x278A)           # neg / sans-serif
     for i in range(10)})                           # 1-10
_CONFUSABLES.update({0x1F10B: "0", 0x1F10C: "0"})   # dingbat sans 0
_CONFUSABLES.update(
    {0x3248 + i: str(10 * (i + 1)) for i in range(8)})  # black-sq 10-80

# Greek capitals that render as Latin capitals but casefold to a
# lowercase glyph that is unmapped or maps elsewhere (18:14 probe):
# Beta looks B, Zeta looks Z, Eta looks H, Mu looks M (mu -> "u"),
# Nu looks N (nu -> "v"), Upsilon looks Y (upsilon -> "u"). Folded
# before casefold, after decomposition/mark-dropping, so accented
# capitals (Eta with tonos) fold too. The lowercase Greek letters
# keep their _CONFUSABLES mapping, so mu vs m stay distinct -- this
# is a visual skeleton: the capital impersonates a Latin capital in
# an all-caps label, the lowercase does not impersonate m/n/y.
# 18:44: Coptic capital ua joins it -- glyph Y, casefolds to small
# ua, which renders (and now maps to) "u". 19:44: Armenian capital
# tiwn/liwn join it -- glyphs S/L, casefolding to small forms that
# are not s/l lookalikes.
# 04:44 (Dec 19): capital homoglyphs of the roman letters
# I/V/X/L/C/D/M map to the UPPERCASE letter here, before
# casefold, so a delimited token spelled with them folds as
# a roman numeral (below) while a joined spelling still
# casefolds to the same lowercase skeleton as before
# (Cyrillic capital Es inside a word is still "c"). Their
# lowercase forms keep the _CONFUSABLES mapping, so a
# lowercase label (lane-c, variable x) is not a numeral.
# Residual: homoglyphs in other scripts (Vai, runic, ...)
# still differ -- noted, not claimed fixed.
_CAPITAL_CONFUSABLES = str.maketrans({
    "\u0392": "b",  # Beta
    "\u0396": "z",  # Zeta
    "\u0397": "h",  # Eta
    "\u039c": "M",  # Mu, glyph M (roman thousand)
    "\u039d": "n",  # Nu
    "\u03a5": "y",  # Upsilon
    "\u2ca8": "y",  # Coptic capital ua
    "\u054f": "s",  # Armenian capital tiwn, glyph S
    "\u053c": "L",  # Armenian capital liwn, glyph L (roman fifty)
    # Cyrillic capitals with roman-letter glyphs
    "\u0406": "I", "\u0421": "C", "\u041c": "M", "\u0425": "X",
    # Greek capitals with roman-letter glyphs (Mu above)
    "\u0399": "I", "\u03a7": "X",
    # Coptic capitals with roman-letter glyphs
    "\u2c92": "I", "\u2c98": "M", "\u2ca4": "C", "\u2caa": "X",
    # Cherokee capitals with roman-letter glyphs (small
    # Cherokee casefolds UP to these, then _CONFUSABLES
    # maps them lowercase -- the case distinction holds;
    # Cherokee i/l glyphs are small letters, so they keep
    # the lowercase _CONFUSABLES mapping and stay labels)
    "\u13e4": "V", "\u13de": "L",
    "\u13df": "C", "\u13a0": "D", "\u13b7": "M",
    # Lisu unicase letters: the glyphs ARE Latin capitals
    "\ua4f2": "I", "\ua4e6": "V", "\ua4eb": "X", "\ua4e1": "L",
    "\ua4da": "C", "\ua4d3": "D", "\ua4df": "M",
    # Small capitals with roman-letter glyphs
    "\u026a": "I", "\u1d20": "V", "\u029f": "L",
    "\u1d04": "C", "\u1d05": "D", "\u1d0d": "M",
})
# Negative circled / negative squared / regional-indicator
# letters: NFKC already respells the circled/squared forms
# to the uppercase letter, so these fold the same way
# instead of to the lowercase skeleton _CONFUSABLES gives.
# All 26, not just the roman letters, so an all-enclosed
# word (PRISM) reaches the roman pass as letters and its
# internal I/M do not fold as delimited numerals.
_CAPITAL_CONFUSABLES.update(
    {base + i: chr(ord("A") + i)
     for base in (0x1F150, 0x1F170, 0x1F1E6)
     for i in range(26)})
# Crossed P (01:44 Dec 20) is a capital P glyph, so it
# folds to "P" here like the negative squared P above.
_CAPITAL_CONFUSABLES[0x1F18A] = "P"


# One uppercase roman-numeral token (04:44): a run of
# I/V/X/L/C/D/M standing alone -- not joined onto letters
# or digits (prismL, L50, 5L stay words, like prismfifty),
# not dot-adjacent (.L, L.5 stay as spelled, so no decimal
# is half-folded). This uppercase pass runs before
# casefold, after _CAPITAL_CONFUSABLES, and fullwidth/
# circled/squared/accented capitals reach it as ASCII
# via NFKC/NFKD. Only the canonical spelling folds
# (1..3999): IIII, IC, VV, LL, MMMM and other
# non-canonical runs stay words.
# 06:44: the lowercase spelling folds too, with the
# same delimited guards, in a second pass after
# casefold + _CONFUSABLES (below) so lowercase
# homoglyphs (Cyrillic small kha glyph x, Coptic small
# mi glyph m, small roman numerals NFKC respells to
# letters) reach it as ASCII. Lowercase roman is a
# real numeral spelling (front-matter iv, xl), and
# leaving it distinct let prism-l / seed-xl / margin>l
# bypass every gate the uppercase form cannot (probe).
# One English word is excepted: "mix" is canonical
# MIX (1009) but an honest word, so it stays a word;
# civil/dill need no exception (non-canonical). The
# fail-closed tradeoff flips from 04:44: a delimited
# single lowercase roman letter is now one identity
# with its value (lane-c = lane-100, seed-m = seed-1000),
# like the uppercase acronym tradeoff (CD, MD, MIX).
_ROMAN_TOKEN = re.compile(
    r"(?<![^\W_])(?<!\.)([IVXLCDM]+)(?![^\W_])(?!\.[0-9])")
_ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50,
                 "C": 100, "D": 500, "M": 1000}
_ROMAN_CANONICAL = (
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
    (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
    (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))
_LOWER_ROMAN_TOKEN = re.compile(
    r"(?<![^\W_])(?<!\.)([ivxlcdm]+)(?![^\W_])(?!\.[0-9])")
# English words that happen to be canonical roman; the
# word reading wins, so the numeral reading of "mix"
# (1009) stays a residual, noted not claimed fixed.
_LOWER_ROMAN_WORDS = frozenset({"mix"})


def _roman_skeleton(match):
    token = match.group(1)
    if token in _LOWER_ROMAN_WORDS:
        return token
    upper = token.upper()
    value = 0
    for i, ch in enumerate(upper):
        digit = _ROMAN_VALUES[ch]
        if i + 1 < len(upper) and digit < _ROMAN_VALUES[upper[i + 1]]:
            value -= digit
        else:
            value += digit
    if not 1 <= value <= 3999:
        return token
    rest, canonical = value, ""
    for amount, spelling in _ROMAN_CANONICAL:
        while rest >= amount:
            canonical += spelling
            rest -= amount
    # Non-canonical spellings (IIII for 4, IC for 99) have
    # no single agreed reading here and stay as spelled.
    return str(value) if canonical == upper else token


def _numeric_skeleton(ch):
    """ASCII spelling of a Unicode number character's value.

    Integral values spell as integers (Ethiopic ten -> "10",
    early-form Roman thousand -> "1000"); fractional values as
    the shortest decimal that round-trips the float value
    (Tibetan half one -> "0.5"; a non-terminating fraction such
    as Greek two-thirds -> "0.6666666666666666", so it collides
    with that typed decimal -- fail-closed, like every fold
    here). Distinct values keep distinct skeletons.
    """
    try:
        value = unicodedata.numeric(ch)
    except (TypeError, ValueError):
        return ch
    if value == int(value):
        return str(int(value))
    return repr(value)


def _canonical(value):
    """NFKC + casefold, decomposed (NFKD), with invisible and
    non-spacing marks removed: format chars (Cf: zero-width
    space/joiner, BOM, soft hyphen), combining marks (Mn/Me:
    variation selectors, combining grapheme joiner, accents), and
    blank-rendering fillers (_INVISIBLE_FILLERS). Recomposed (NFC).

    Without this, spelling variants that render identically bypassed
    every gate keyed on _norm: a fullwidth status key never matched
    member "prism", so a blocked member could submit and be counted;
    a zero-width char in a seed/structure claimed a duplicate basin;
    a variant lane label claimed twice. Dropping only Cf (13:44)
    left the same bypass open through Mn/Me and filler spellings
    (14:44 probe): "prism" + variation selector / Hangul filler /
    accented i as a status key never matched "prism", so the blocked
    member submitted; "seed-a" + variation selector claimed a
    duplicate basin; a variation-selector- or filler-only proposal
    or falsifier counted as stated content; a falsifier respelled
    with a variation selector or accent passed the retune gate as
    new. Accent-folding (cafe == cafe-with-acute) matches
    lane_ledger.py in this directory. Names differing only by such
    marks are one identity here -- the fail-closed direction for a
    gate. Stored proposal/falsifier text is never rewritten; only
    identity/comparison keys canonicalize.

    15:14: cross-script homoglyphs (_CONFUSABLES, lane_ledger's exact
    table) also fold to their Latin skeleton. NFKC/casefold leave
    Cyrillic/Greek lookalikes untouched, so "prism" with a Cyrillic
    er as a status key never matched "prism" and the blocked member
    submitted; a Cyrillic-e seed claimed a duplicate basin; a lane
    claimed twice under a Cyrillic-a spelling; "phoenix" plus its
    Cyrillic-o twin took two expected seats and submitted twice
    (blind-first edit bypass); a falsifier respelled with a Cyrillic
    a passed the retune gate as new; an active hypothesis spelled
    with a Cyrillic e read as unknown. Same fail-closed direction.

    17:14: Unicode decimal digits (category Nd) fold to their ASCII
    value. NFKC folds fullwidth/mathematical digits but leaves other
    digit scripts (Arabic-Indic, Devanagari, Bengali, Thai, ...)
    untouched, so the same number in another script was a different
    identity at every gate (probe): "seed-1"/"struct-1" claimed again
    as "seed-<U+0661>"/"struct-<U+0661>" (duplicate basin), lane1
    claimed twice as lane<U+0661>, a falsified "margin > 0" retuned
    with "margin > <U+0660>" (and Thai 10 for 10) as a supposedly new
    falsifier, a "weaver<U+0661>" twin split the tie streak and
    re-registered with the same falsifier, and "phoenix1" plus its
    Arabic-digit twin took two expected seats and submitted twice.
    Distinct values stay distinct (1 vs Arabic-Indic 2), and digit
    lookalikes (0/O, 1/l) stay distinct by design. Residual: number
    words/ideographs (e.g. CJK one, category Lo) and lookalikes
    outside _CONFUSABLES still differ -- noted, not claimed fixed.

    17:44: numeric value, not digit spelling, is the identity
    (_normalize_numbers). Leading zeros, decimal trailing zeros, and
    a bare decimal point respelled the same value as a different
    identity at every gate (probe): "seed-01"/"struct-01" duplicated
    "seed-1"/"struct-1", lane01 claimed after lane1, a status key
    "prism01" never matched member "prism1" so the blocked member
    submitted, a falsified "margin > 1" retuned as "> 01" and
    "> 1.0" (and "> 0.5" as "> .50") as a supposedly new falsifier,
    a "weaver01" twin split the tie streak, and "phoenix1" plus
    "phoenix01" took two expected seats. Thousands groups
    (1,000 / 1_000 / 1 000) fold too, so normalizing a trailing
    group can never turn 1,000 into 1,0. Distinct values stay
    distinct (01 vs 02, 1.5 vs 15); identifiers where a leading
    zero is significant (a zip-style code) are one identity with
    its unpadded spelling here -- the fail-closed direction.
    Residual: scientific/hex/fraction/percent spellings (1e3,
    0x10, 1/2, 50%) and dotted version chains (1.5.2) still
    differ -- noted, not claimed fixed.

    18:14: Greek capital homoglyphs fold before casefold
    (_CAPITAL_CONFUSABLES). The confusables table applied after
    casefold, so capitals whose lowercase glyph differs slipped
    every gate (probe): "pris" + Greek capital Mu (visually PRISM
    in an all-caps label) normalized to "prisu", so a status key
    spelled that way never matched member "prism" and the blocked
    member submitted; seed/struct spelled with capital Mu/Beta
    duplicated a basin; a lane claimed twice under capital Eta;
    a falsified "margin > 0" retuned as capital-Mu "Margin > 0";
    a capital-Mu twin split the tie streak; "member" plus its
    capital-Mu twin took two blind seats. Decomposition and
    mark-dropping now run before casefold so accented capitals
    (Eta with tonos) fold too. Lowercase Greek keeps its prior
    mapping (mu -> "u"), so mu vs m stay distinct. Residual:
    capital homoglyphs in other scripts (Armenian, Cherokee)
    still differ -- noted, not claimed fixed.

    18:44: Coptic homoglyphs fold too. The confusables table covered
    Cyrillic and Greek lookalikes but not Coptic, a Greek-derived
    script whose letters render as Latin ones (probe): "pris" +
    Coptic small mi (visually "prism") normalized to "pris" + mi, so
    a status key spelled that way never matched member "prism" and
    the blocked member submitted; seed/struct spelled with Coptic
    mi/vida duplicated a basin; a lane claimed twice under Coptic
    hate; a falsified "margin > 0" retuned as Coptic-mi "Margin >
    0"; a Coptic twin split the tie streak; "member" plus its Coptic
    twin took two blind seats; and capital ua (glyph Y, casefolding
    to small ua = "u") duplicated seed-y. Now the fifteen Coptic
    small lookalikes fold in _CONFUSABLES (capitals casefold to
    them) and capital ua folds to "y" before casefold, while small
    ua stays "u" and non-lookalike Coptic (gamma, pi, phi) stays
    distinct. Residual: Armenian/Cherokee/Lisu homoglyphs and the
    prior residuals still differ -- noted, not claimed fixed.

    19:14: Lisu (Fraser) upright letters fold too. The Fraser
    alphabet is Latin capitals upright and turned, and the
    confusables table covered neither (probe): "pris" + Lisu ma
    (U+A4DF, glyph M, visually "prism") -- and even an all-Lisu
    PRISM status key -- never matched member "prism", so the
    blocked member submitted; seed/struct spelled with Lisu
    ma/ba duplicated a basin; a lane claimed twice under Lisu xa
    (glyph H); a falsified "margin > 0" retuned as Lisu-Ma
    "Margin > 0"; a Lisu twin split the tie streak; "member" plus
    its Lisu twin took two blind seats. Now the 25 upright forms
    (every Latin capital except Q, unused in Fraser) fold to their
    Latin letter; the turned (upside-down) forms and tone marks
    are not Latin letters and stay distinct. Residual:
    Armenian/Cherokee homoglyphs and the prior residuals still
    differ -- noted, not claimed fixed.

    19:44: Armenian homoglyphs fold too. The confusables table
    covered Cyrillic/Greek/Coptic/Lisu but not Armenian, whose
    small letters render as Latin ones (ցհոօզս = ghnoqu, յ a
    dotless j, ա w, ե t, ռ n, ք p) and whose capitals tiwn/liwn
    render S/L (probe): a status key "phoe" + Armenian vo + "ix"
    -- visually "phoenix" -- never matched member "phoenix", so
    the blocked member submitted; seed/struct spelled with
    Armenian oh/seh duplicated seed-o/struct-u; a lane claimed
    twice under Armenian ho; a falsified "fails if none > 0"
    retuned as Armenian-vo "none"; an Armenian twin split the tie
    streak; "phoenix" plus its Armenian twin took two blind
    seats; and capital tiwn/liwn duplicated seed-s/struct-l.
    Now the eleven small lookalikes fold in _CONFUSABLES
    (capitals through casefold) and capital tiwn/liwn fold to
    "s"/"l" before casefold, while non-lookalike Armenian (ben,
    da, zhe) stays distinct. Residual: Cherokee homoglyphs and
    the prior residuals still differ -- noted, not claimed fixed.

    20:14: Cherokee homoglyphs fold too. The confusables table
    covered Cyrillic/Greek/Coptic/Lisu/Armenian but not Cherokee,
    whose syllabary borrowed Latin shapes (go/yv/tli/a/gv/nah/mi/
    gu/tso/tle/lu/tlv/e/du/i/tse/la/gi/no render A B C D E G H J
    K L M P R S T V W Y Z; si/tsu/ni/yo/v render b/d/h/h/i) --
    probe: a status key "pris" + Cherokee lu (glyph M, visually
    "prism") never matched member "prism", so the blocked member
    submitted; seed/struct spelled with Cherokee lu/tlv
    duplicated seed-m/struct-p; a lane claimed twice under
    Cherokee mi; a falsified "margin > 0" retuned as Cherokee
    "Margin > 0"; a Cherokee twin split the tie streak; "member"
    plus its Cherokee twin took two blind seats. Cherokee
    casefold maps small letters up to the capital form and
    capitals to themselves, so the 33 capital-form lookalikes
    (including sv/mu/ta/tsa/wa/yu/lo/de/tla, same glyphs as
    e/gi/la/nah/du/tle) fold in _CONFUSABLES for both cases,
    while non-lookalike Cherokee (ka, he, qua) and the digit
    lookalikes (se = 4, wv = 6) stay distinct. Residual:
    Canadian Aboriginal homoglyphs and the prior residuals
    still differ -- noted, not claimed fixed.

    20:44: Canadian Aboriginal homoglyphs fold too. The
    confusables table covered Cyrillic/Greek/Coptic/Lisu/
    Armenian/Cherokee but not Canadian syllabics, six of which
    the Unicode confusables data maps to Latin small letters
    (ka/aivilik b render b, ko renders d, sayisi yi/hk/full
    stop render x) -- probe: a status key "phoeni" + sayisi yi
    (visually "phoenix") never matched member "phoenix", so the
    blocked member submitted; seed/struct spelled with ka/ko
    duplicated seed-b/struct-d; a lane claimed twice under ka;
    a falsified "box > 0" retuned as Canadian "box > 0"; a
    Canadian twin split the tie streak; "phoenix" plus its
    Canadian twin took two blind seats. Full stop is category
    Po, so it also vanished as punctuation ("phoeni" + full
    stop normalized to "phoeni") until it folds to "x" here.
    The six lookalikes fold in _CONFUSABLES (unicase, no
    casefold), while non-lookalike syllabics (a, ki, ta) stay
    distinct. Residual: Vai homoglyphs and the prior residuals
    still differ -- noted, not claimed fixed.

    21:14: enclosed Latin letters NFKC does not fold fold too.
    NFKC folds circled and squared capitals to their letter but
    leaves negative circled, negative squared, and regional
    indicators as So symbols, so they vanished as
    non-alphanumeric (probe): "pris" + negative-circled M
    normalized to "pris", so a status key spelled that way never
    matched member "prism" and the blocked member submitted;
    seed/struct spelled with negative-squared B/D duplicated
    seed-b/struct-d as plain seed/struct; a lane claimed twice
    under negative-squared B; a falsified "box > 0" retuned as
    enclosed "box > 0" (fingerprint "o>0"); an enclosed twin
    split the tie streak; "phoenix" plus its regional-X twin
    took two blind seats. Now the three A-Z ranges fold in
    _CONFUSABLES, while multi-letter squared words (FREE, OK),
    crossed P, and parenthesized letters stay distinct.
    Residual: Vai/runic homoglyphs and the prior residuals
    still differ -- noted, not claimed fixed.

    21:44: enclosed digits NFKC does not fold fold too. NFKC
    folds circled digits 0-20, parenthesized digits, and
    digit-full-stop to their value, but leaves negative circled
    11-20 and 0, double circled 1-10, dingbat circled/negative/
    sans-serif 1-10 and 0, and circled 10-80 on black square as
    category-No characters, so they survived as a distinct
    identity (probe): a status key "prism" + dingbat
    negative-circled 1 never matched member "prism1" and the
    blocked member submitted; seed/struct spelled with
    negative-circled 1/11 duplicated seed-1/struct-11; a lane
    claimed twice as lane + negative-circled 1; a falsified
    "margin > 0" retuned as "margin > negative-circled 0"; a
    twin split the tie streak; "phoenix1" plus its enclosed
    twin took two blind seats. Now the 61 enclosed forms fold
    to their numeric value in _CONFUSABLES, while distinct
    values (1 vs negative-circled 2) and non-enclosed number
    forms (Ethiopic/Tamil numbers, CJK number ideographs) stay
    distinct. Residual: Vai/runic homoglyphs, squared words,
    and the prior residuals still differ -- noted, not claimed
    fixed.

    22:14: every Unicode number character folds to its value.
    Nd digit scripts folded at 17:14 and enclosed digits at
    21:44, but the other two number categories -- No (other)
    and Nl (letter) -- that NFKC leaves as themselves survived
    as a distinct identity (probe): Ethiopic/Tamil/Malayalam
    numbers, early/late-form Roman numerals, ideographic zero,
    Tibetan half digits, Aegean/Greek/Cuneiform numbers, runic
    number symbols, Khmer lek attak -- 950 characters in all.
    A status key "prism" + Ethiopic one never matched member
    "prism1" and the blocked member submitted; seed/struct
    spelled with Ethiopic 1/10 duplicated seed-1/struct-10; a
    lane claimed twice under Ethiopic one; a falsified
    "margin > 0" retuned as "margin > ideographic zero" and
    "> 0.5" as "> Tibetan half one"; a twin split the tie
    streak; "phoenix1" plus its Ethiopic twin took two blind
    seats. Now Nd/No/Nl all fold via _numeric_skeleton, so the
    number categories share one identity rule; distinct values
    (1 vs Ethiopic 2, > 0 vs > Ethiopic 1) stay distinct.
    Residual: number words/ideographs in letter categories
    (CJK one, category Lo), vulgar fractions NFKC respells as
    "1/2" (fraction spelling, prior residual), Vai/runic
    homoglyphs, and squared words still differ -- noted, not
    claimed fixed.

    22:44: multi-letter squared words fold to the word they
    render. NFKC folds squared HV/MV/SD/SS/PPV/WC but leaves
    negative squared IC/PA/SA/AB/WC, squared CL/COOL/FREE/ID/
    NEW/NG/OK/SOS/UP!/VS, and the broadcast squared forms
    (3D, 2K/4K/8K, 5.1/7.1/22.2, 60P/120P, small d, HC, HDR,
    HI-RES, LOSSLESS, SHV, UHD, VOD) as So symbols, so they
    vanished as non-alphanumeric (probe): a status key
    "prism" + squared FREE normalized to "prism" and never
    matched member "prismfree", so the blocked member
    submitted; seed/struct spelled with squared FREE/OK
    duplicated seed-free/struct-ok as plain seed/struct; a
    lane claimed twice under squared FREE; a falsified
    "free > 0" retuned as squared-FREE "> 0"; a squared-word
    twin split the tie streak; "phoenixfree" plus its
    squared twin took two blind seats. Now the 32 forms fold
    in _CONFUSABLES, while distinct words (FREE vs OK, a
    "free > 0" vs squared-OK "> 0" falsifier) stay distinct.
    Residual: crossed P, squared second screen, squared
    CJK/katakana, CJK number ideographs, vulgar-fraction
    spelling, and Vai/runic homoglyphs still differ -- noted,
    not claimed fixed.

    23:14: CJK number ideographs fold to their value too. The
    22:14 fold keyed on the three number categories (Nd/No/Nl),
    but 81 characters carry a Unicode numeric value in a letter
    category (Lo): CJK one/two/.../ten/hundred/thousand/
    ten-thousand, the formal financial forms, zero, and
    compatibility/rare variants -- so they survived as a
    distinct identity (probe): a status key "prism" + CJK one
    never matched member "prism1" and the blocked member
    submitted; seed/struct spelled with CJK one/ten duplicated
    seed-1/struct-10; a lane claimed twice under CJK one; a
    falsified "margin > 0" retuned as "margin > CJK zero"; a
    twin split the tie streak; "phoenix1" plus its CJK twin
    took two blind seats. Now the fold keys on the numeric
    property itself, not the category, so every character
    Unicode assigns a numeric value shares the one identity
    rule; distinct values (1 vs CJK two, > 0 vs > CJK one) and
    non-numeric ideographs (person) stay distinct. Residual:
    crossed P, squared second screen, squared CJK/katakana,
    vulgar-fraction spelling, scientific/hex/percent
    spellings, dotted version chains, and Vai/runic
    homoglyphs still differ -- noted, not claimed fixed.

    23:44: fraction spellings fold to their value. Vulgar
    fractions are No characters with a numeric value (one-half
    sign = 0.5), so the numeric fold should have caught them --
    but NFKC runs first and respells them digit + fraction
    slash + digit, so the fold never sees the character; typed
    fractions (1/2, 2/4) likewise never folded (probe): a status
    key "prism" + one-half sign never matched member "prism0.5"
    and the blocked member submitted; seed/struct spelled with
    vulgar half/quarter duplicated seed-0.5/struct-0.25; a lane
    claimed twice under vulgar half; a falsified "margin > 0.5"
    retuned as "margin > one-half sign" (fingerprint "margin>12",
    the fraction slash dropping out) and as typed "1/2"; a twin
    split the tie streak; "phoenix0.5" plus its vulgar twin took
    two blind seats. Now _normalize_numbers folds a digit-slash-
    digit fraction (solidus, fraction slash, division slash, or
    division sign) to its exact value before the numeric pass,
    so every fraction spelling shares the decimal identity;
    distinct values (0.5 vs one-third, > 0.5 vs > quarter) stay
    distinct, division by zero and slash chains (1/2/3, dates)
    are left untouched rather than half-folded. Fail-closed
    tradeoff: a ratio label (3/4) is one identity with its value
    (0.75). Residual: crossed P, squared second screen, squared
    CJK/katakana, mixed numbers (1 1/2), scientific/hex/percent
    spellings, dotted version chains, and Vai/runic homoglyphs
    still differ -- noted, not claimed fixed.

    00:14 (Dec 19): percent spellings fold to their value. The
    percent residual named since 17:44: 50% is the value 0.5,
    500 permille and 5000 per-ten-thousand likewise, but the
    numeric fold folded only the digit spelling and the sign
    survived as punctuation (probe): a status key "prism50%"
    normalized to "prism50", never matched member "prism0.5",
    and the blocked member submitted; seed/struct spelled
    50%/25-fullwidth-percent duplicated seed-0.5/struct-0.25
    (and 500 permille duplicated seed-0.5); a lane claimed
    twice as lane50%; a falsified "margin > 0.5" retuned as
    "margin > 50%" (fingerprint "margin>50%", the sign kept as
    a claim symbol) and as "margin > 500 permille"; a twin
    split the tie streak; "phoenix0.5" plus its percent twin
    took two blind seats. Now _normalize_numbers folds a
    number plus percent/permille/per-ten-thousand sign (Arabic
    percent included; fullwidth/small percent NFKC-fold to %)
    to its exact value, after fractions and thousands so
    1/2% = 0.005 and 1,000% = 10; distinct values (0.5 vs 5%,
    > 0.5 vs > 25%) stay distinct, and compact modulo (50%5),
    sign chains (50%%), and dotted chains (1.5.2%) are left
    untouched rather than half-folded. Fail-closed tradeoff:
    a percent label (50%) is one identity with its value
    (0.5). Residual: crossed P, squared second screen, squared
    CJK/katakana, mixed numbers (1 1/2), the percent word
    (50 percent), prefix Arabic percent, scientific/hex
    spellings, dotted version chains, and Vai/runic homoglyphs
    still differ -- noted, not claimed fixed.

    00:44 (Dec 19): scientific-notation spellings fold to their
    value. The scientific residual named since 17:44: 1e3 is
    the value 1000 and 1e-3 is 0.001, but the numeric fold
    folded only the mantissa digits and the exponent survived
    as a letter-plus-digits identity (probe): a status key
    "prism1e3" never matched member "prism1000" and the blocked
    member submitted; seed/struct spelled 1e3/1e-3 duplicated
    seed-1000/struct-0.001; a lane claimed twice as lane1e3; a
    falsified "margin > 1000" retuned as "margin > 1e3" and
    "> 0.001" as "> 1e-3" (fingerprint "margin>1e3" -- the
    exponent sign dropped, so 1e-3 and 1e3 fingerprinted
    alike); a twin split the tie streak; "phoenix1000" plus
    its scientific twin took two blind seats. Now
    _normalize_numbers folds a mantissa-e-exponent token to
    its exact value, after thousands (1,000e3) and before
    fractions/percent so 1e3/2 = 500 and 1e3% = 10; distinct
    values (1000 vs 1e4, > 1000 vs > 2e3) stay distinct, a
    bare e with no exponent digits (1east, 1e) is not notation
    and stays a word, dotted chains (1.5.2e3) and
    separator-joined pairs (1,05e3) are left untouched, and
    exponents past 999 are left as spelled rather than
    expanding a short token into a thousand-digit identity.
    Fail-closed tradeoff: a scientific-looking label (1e3) is
    one identity with its value (1000). Residual: crossed P,
    squared second screen, squared CJK/katakana, mixed
    numbers (1 1/2), the percent word (50 percent), prefix
    Arabic percent, hex spellings (0x10), exponents past 999,
    dotted version chains, and Vai/runic homoglyphs still
    differ -- noted, not claimed fixed.

    01:14 (Dec 19): radix spellings fold to their value. The
    hex residual named since 17:44: 0x10 is the value 16,
    0b1010 is 10, and 0o17 is 15, but the numeric fold folded
    only the leading zero and the radix letters survived as a
    letter-plus-digits identity (probe): a status key
    "prism0x10" never matched member "prism16" and the blocked
    member submitted; seed/struct spelled 0x10/0b1010
    duplicated seed-16/struct-10; a lane claimed twice as
    lane0x10; a falsified "margin > 16" retuned as
    "margin > 0x10" and "> 10" as "> 0b1010"; a radix twin
    split the tie streak; "phoenix16" plus its radix twin
    took two blind seats. Now _normalize_numbers folds a
    0x/0b/0o literal to its exact value, before scientific
    notation (0x1e3 is hex 483, not 0x1000) and before
    fractions/percent so 0x10/2 = 8 and 0x10% = 0.16;
    distinct values (16 vs 0x11, > 16 vs > 0x11) stay
    distinct, a prefix with no valid digits (0xZZ) or an
    invalid digit for the radix (0b2, 0o8) is not a literal
    and stays a word, dotted chains (0x10.5) are left
    untouched, and literals past 999 digits are left as
    spelled rather than expanding into a huge identity.
    Fail-closed tradeoff: a radix-looking label (0x10) is one
    identity with its value (16). Residual: crossed P,
    squared second screen, squared CJK/katakana, mixed
    numbers (1 1/2), the percent word (50 percent), prefix
    Arabic percent, hex floats (0x1.8p1), exponents past 999,
    dotted version chains, and Vai/runic homoglyphs still
    differ -- noted, not claimed fixed.

    01:44 (Dec 19): mixed numbers and the percent word fold
    to their value. The two residuals named since 23:44/
    00:14: 1 1/2 is the value 1.5 and 50 percent / 50 per
    cent is 0.5, but the fraction pass folded only the
    fraction part (1 1/2 -> "1 0.5", fingerprint "margin>
    10.5") and the percent word survived as letters
    (probe): status keys "prism1 1/2" and "prism50 percent"
    never matched members "prism1.5"/"prism0.5" and the
    blocked member submitted both ways; seed/struct spelled
    1 1/2 / 50 percent duplicated seed-1.5/struct-0.5; a
    lane claimed twice as lane1 1/2; a falsified "margin >
    1.5" retuned as "margin > 1 1/2" and "> 0.5" as
    "> 50 per cent"; a percent-word twin split the tie
    streak; "phoenix1.5" plus its mixed twin took two blind
    seats. Now _normalize_numbers folds a whole number plus
    a space plus a fraction to its exact sum, before the
    fraction pass (and after thousands/radix/scientific, so
    1,000 1/2 = 1000.5), and folds a number plus the word
    percent/per cent (joined, spaced, or hyphenated, plural
    allowed, confusable letters already folded) to its
    exact value, after fractions so 1/2 percent = 0.005 and
    1 1/2 percent = 0.015; distinct values (1.5 vs 1 1/3,
    0.5 vs 25 percent, > 1.5 vs > 1 1/3) stay distinct,
    lookalike words (50 percentile, 50 percentage, 50 per
    center) are not the percent word and stay words, a zero
    denominator and slash chains (1 1/2/3) are left
    untouched, and the hyphen form (1-1/2, also subtraction)
    and the spaceless vulgar form (1 + one-half sign, which
    NFKC respells as the improper fraction 11/2) stay as
    spelled. Fail-closed tradeoff: a mixed/percent-word
    label is one identity with its value. Residual: crossed
    P, squared second screen, squared CJK/katakana, prefix
    Arabic percent, hex floats (0x1.8p1), exponents past
    999, dotted version chains, the permille word, and
    Vai/runic homoglyphs still differ -- noted, not claimed
    fixed.

    02:14 (Dec 19): the permille/permyriad words fold to
    their value. The permille-word residual named at 01:44:
    the signs folded since 00:14 (500 permille-sign = 0.5,
    5000 per-ten-thousand sign = 0.5), but the words survived
    as letters (probe): a status key "prism500 permille"
    never matched member "prism0.5" and the blocked member
    submitted; seed/struct spelled 500 permille / 250 per
    mille duplicated seed-0.5/struct-0.25; a lane claimed
    twice as lane500 permille; a falsified "margin > 0.5"
    retuned as "margin > 500 permille" (and "> 5000 per
    myriad"); a permille-word twin split the tie streak;
    "phoenix0.5" plus its permille twin took two blind
    seats. Now _normalize_numbers folds a number plus the
    word permille/per mille (divisor 1000) or permyriad/per
    myriad (divisor 10000) -- joined, spaced, or hyphenated,
    plural allowed, confusable letters already folded -- to
    its exact value, after mixed/fractions/percent-word so
    1 1/2 permille = 0.0015 and 1/2 permille = 0.0005;
    distinct values (0.5 vs 250 permille, > 0.5 vs
    > 250 permille) stay distinct, and lookalike words
    (500 permill, 500 permilleage, 500 per million) are not
    the permille word and stay words. Fail-closed tradeoff:
    a permille-word label is one identity with its value.
    Residual: crossed P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex floats
    (0x1.8p1), exponents past 999, dotted version chains,
    spelled-out numbers (fifty, one half), ordinal words
    (1st), per-million/per-billion words, parts-per-thousand
    phrasing, and Vai/runic homoglyphs still differ --
    noted, not claimed fixed.

    02:44 (Dec 19): spelled-out cardinal numbers fold to
    their value. The spelled-out residual named at 02:14:
    fifty is the value 50 and twenty-one is 21, but the
    words survived as letters (probe): a status key
    "prism-fifty" never matched member "prism-50" and the
    blocked member submitted; seed/struct spelled fifty /
    twenty-one duplicated seed-50/struct-21; a lane claimed
    twice as lane-fifty; a falsified "margin > 50" retuned
    as "margin > fifty"; a fifty twin split the tie
    streak; "phoenix-50" plus its fifty twin took two
    blind seats. Superscript/subscript digits were probed
    too and already fold (NFKC), so they were not the
    class. Now _normalize_numbers folds a spelled cardinal
    phrase -- zero..nineteen, tens, hundred/thousand/
    million/billion/trillion groups (a hundred, fifteen
    hundred, one hundred and five, two million three
    thousand), a digit coefficient plus a scale word
    (500 thousand), an optional sign word (negative/
    minus/plus fifty), and a point-decimal tail (zero
    point five) -- spaced, hyphenated, or underscored,
    confusable letters already folded, to its exact
    value, before every other numeric pass so fifty
    percent = 0.5 and five hundred permille = 0.5;
    distinct values (50 vs forty, > 50 vs > forty) stay
    distinct, and lookalike or vague words (fiftyish,
    fifties, ones, someone, none, hundreds) are not a
    cardinal token and stay words: a number word joined
    straight onto letters (prismfifty) has no token
    boundary marking it as a number, so it stays a word
    too. Fail-closed tradeoff: a spelled-number label is
    one identity with its value. Residual: crossed P,
    squared second screen, squared CJK/katakana, prefix
    Arabic percent, hex floats (0x1.8p1), exponents past
    999, dotted version chains, fraction words (one half,
    three quarters), ordinal words/suffixes (first, 1st),
    roman numerals as letters (X), a bare scale word
    (hundred alone), dozen, oh-for-zero, per-million/
    per-billion words, parts-per-thousand phrasing, and
    Vai/runic homoglyphs still differ -- noted, not
    claimed fixed.

    03:14 (Dec 19): fraction words fold to their value.
    The fraction-word residual named at 02:44: one half is
    the value 0.5 and three quarters is 0.75, but the
    denominator word survived as letters (probe): a status
    key "prism-one half" never matched member "prism-0.5"
    and the blocked member submitted; seed/struct spelled
    one half / three quarters duplicated seed-0.5/
    struct-0.75; a lane claimed twice as lane-one half; a
    falsified "margin > 0.5" retuned as "margin > one
    half" (fingerprint "margin>1half"); a one-half twin
    split the tie streak; "phoenix-0.5" plus its one-half
    twin took two blind seats. Now _fold_number_words
    folds a fraction phrase -- a spelled or digit
    numerator plus a denominator word (one half, three
    quarters, twenty-one hundredths, 3 quarters, one
    twenty-first), bare half/quarter, a/an plus a
    denominator (a third, an eighth), a mixed spelled or
    digit whole part (one and a half, 1 and a half), and
    an optional sign word (negative one half) -- to its
    exact value, before the percent/permille passes so
    one half percent = 0.005; distinct values (0.5 vs one
    quarter, > 0.5 vs > one quarter) stay distinct, and
    lookalike or numerator-less words (halfway, quarterly,
    halved, bare thirds/quarters/halves, a bare ordinal
    third) are not a fraction phrase and stay words.
    Fail-closed tradeoff: a fraction-word label is one
    identity with its value. Residual: crossed P, squared
    second screen, squared CJK/katakana, prefix Arabic
    percent, hex floats (0x1.8p1), exponents past 999,
    dotted version chains, ordinal words/suffixes (first,
    1st), roman numerals as letters (X), a bare scale word
    (hundred alone), dozen, oh-for-zero, per-million/
    per-billion words, parts-per-thousand phrasing, and
    Vai/runic homoglyphs still differ -- noted, not
    claimed fixed.

    03:44 (Dec 19): ordinals fold to their value. The
    ordinal residual named at 03:14: 1st/first is the value
    1 and twenty-first is 21, but the suffix/word survived
    as letters (probe): a status key "prism-1st" (or
    "prism-first", "prism-twenty-first") never matched
    member "prism-1" and the blocked member submitted;
    seed/struct spelled 1st/first duplicated seed-1/
    struct-1; a lane claimed twice as lane-first; a
    falsified "margin > 1" retuned as "margin > 1st" and
    "> first" (fingerprint "margin>1st"/"margin>first"); a
    first twin split the tie streak; "phoenix-1" plus its
    1st twin took two blind seats. Now a digit ordinal
    suffix (1st, 2nd, 3rd, 4th, 01st, 1,000th, 1.5th, a
    wrong suffix like 1th too -- fail-closed) and a spelled
    ordinal phrase (zeroth..nineteenth, twentieth..
    ninetieth, twenty-first, hundredth/thousandth, one
    hundred and first, an optional sign word) fold to
    their exact value, before the fraction phrase so
    ninety-ninth is 99 not 90/9, while a numerator form
    (one third / a third = 1/3, one hundredth = 0.01) is
    not an ordinal phrase and stays a fraction, and before
    the percent passes so
    first percent = 0.01; distinct values (1 vs second,
    > 1 vs > second) stay distinct, and lookalike or
    plural words (firstly, secondly, thirds, 1stly, a
    number word joined onto letters) are not an ordinal
    token and stay words. Fail-closed tradeoff: an ordinal
    label is one identity with its value (second the time
    unit included). Residual: crossed P, squared second
    screen, squared CJK/katakana, prefix Arabic percent,
    hex floats (0x1.8p1), exponents past 999, dotted
    version chains, roman numerals as letters (X), a bare
    scale word (hundred alone, hundred and first), dozen,
    oh-for-zero, per-million/per-billion words,
    parts-per-thousand phrasing, ordinal plurals/adverbs
    (firsts, firstly), and Vai/runic homoglyphs still
    differ -- noted, not claimed fixed.

    04:14 (Dec 19): per-million/per-billion words fold to
    their value. The per-million residual named at 02:14:
    500 per million is the value 0.0005 and 500 ppm
    likewise, but the words survived as letters (probe):
    a status key "prism-500 per million" (or "prism-500
    ppm", "prism-500 per billion") never matched member
    "prism-0.0005"/"prism-0.0000005" and the blocked
    member submitted; seed/struct spelled 500 per
    million duplicated seed-0.0005/struct-0.0005; a lane
    claimed twice as lane-500 ppm; a falsified
    "margin > 0.0005" retuned as "> 500 per million"
    (fingerprint "margin>500permillion"); a per-million
    twin split the tie streak; "phoenix-0.0005" plus its
    ppm twin took two blind seats. Now a number plus
    (parts) per million/billion/trillion/quadrillion
    (joined, spaced, or hyphenated, plural allowed) or
    ppm/ppb folds to its exact value, after mixed/
    fractions so 1/2 per million = 0.0000005; distinct
    values (0.0005 vs 250 per million, > 0.0005 vs
    > 250 ppm) stay distinct, and lookalike words
    (500 per mill, 500 per millionth, 500 ppmx, a bare
    ppm with no number) are not the per-scale word and
    stay words. ppt is left as spelled: it names parts
    per thousand in some fields and per trillion in
    others, so no single exact value. Fail-closed
    tradeoff: a per-million label is one identity with
    its value. Residual: crossed P, squared second
    screen, squared CJK/katakana, prefix Arabic percent,
    hex floats (0x1.8p1), exponents past 999, dotted
    version chains, roman numerals as letters (X -- a
    bare letter is also an honest label, so folding it
    would collide real names), a bare scale word
    (hundred alone, hundred and first), dozen,
    oh-for-zero, parts-per-thousand phrasing, ppt,
    ordinal plurals/adverbs (firsts, firstly), and
    Vai/runic homoglyphs still differ -- noted, not
    claimed fixed.

    04:44 (Dec 19): uppercase roman numerals fold to
    their value. The roman residual named since 02:44:
    fifty folds to 50 but L survived as a letter (probe):
    a status key "prism-L" (or "prism-XL", "prism-XCIX")
    never matched member "prism-50"/"prism-40"/
    "prism-99" and the blocked member submitted;
    seed/struct spelled L/XL duplicated seed-50/
    struct-40; a lane claimed twice as lane-L; a
    falsified "margin > 50" retuned as "margin > L"
    (fingerprint "margin>l"); an L twin split the tie
    streak; "phoenix-50" plus its L twin took two blind
    seats. Now a delimited uppercase canonical roman
    token (I/V/X/L/C/D/M, 1..3999, fullwidth/circled/
    squared/accented capitals and capital homoglyphs
    included) folds to its exact value before casefold,
    so L% = 0.5 and L/2 = 25 through the numeric passes;
    distinct values (50 vs LX, > 50 vs > XL) stay
    distinct, and lowercase letters/words (lane-c,
    variable x, mix, cm, lowercase iv/xl), non-canonical
    runs (IIII, IC, VV, LL, MMMM), and joined or
    digit/dot-adjacent spellings (prismL, L50, 5L, .L,
    L.5) stay as spelled -- the lowercase label is the
    honest one, so only the conventional uppercase
    numeral folds. Fail-closed tradeoff: an uppercase
    canonical token that is also an acronym (CD, MD, CM,
    MM, XL, MIX) is one identity with its value.
    Residual: crossed P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex floats
    (0x1.8p1), exponents past 999, dotted version chains,
    lowercase roman numerals (iv, xl), a bare scale word
    (hundred alone, hundred and first), dozen,
    oh-for-zero, parts-per-thousand phrasing, ppt,
    ordinal plurals/adverbs (firsts, firstly), and
    Vai/runic homoglyphs still differ -- noted, not
    claimed fixed.

    05:14 (Dec 19): dozen folds to its exact value. The
    dozen residual named since 02:44: twelve folds to 12
    but a dozen survived as words (probe): a status key
    "prism-a dozen" (or "prism-half a dozen", "prism-two
    dozen") never matched member "prism-12"/"prism-6"/
    "prism-24" and the blocked member submitted;
    seed/struct spelled a dozen duplicated seed-12/
    struct-12; a lane claimed twice as lane-a dozen; a
    falsified "margin > 12" retuned as "> a dozen"
    (fingerprint "margin>adozen"); a dozen twin split
    the tie streak; "phoenix-12" plus its dozen twin
    took two blind seats. Now dozen is an exact unit
    (x12; a baker's dozen x13) with a spelled, digit,
    decimal, fraction, or mixed coefficient (a dozen,
    bare dozen, two dozen, 2 dozen, 1.5 dozen, half a
    dozen, three quarters dozen, one and a half dozen,
    1/2 dozen), so a dozen percent = 0.12 and a dozen/2
    = 6 through the numeric passes; distinct values
    (12 vs two dozen, > 12 vs > half a dozen) stay
    distinct, and lookalikes (dozens -- inexact, many;
    dozenish; prismdozen joined onto letters) stay
    words. Fail-closed tradeoff: a dozen label is one
    identity with its value. Residual: crossed P,
    squared second screen, squared CJK/katakana, prefix
    Arabic percent, hex floats (0x1.8p1), exponents
    past 999, dotted version chains, lowercase roman
    numerals (iv, xl), a bare scale word (hundred
    alone, hundred and first), gross (144) and dozen
    dozen, a dozen and a half / a dozen and one
    (trailing remainder), per dozen phrasing,
    oh-for-zero, parts-per-thousand phrasing, ppt,
    ordinal plurals/adverbs (firsts, firstly), and
    Vai/runic homoglyphs still differ -- noted, not
    claimed fixed.

    05:44 (Dec 19): gross folds to its exact value. The
    gross residual named at 05:14: a dozen folds to 12
    but a gross (12 dozen = 144) survived as words
    (probe): a status key "prism-a gross" (or
    "prism-two gross") never matched member
    "prism-144"/"prism-288" and the blocked member
    submitted; seed/struct spelled a gross duplicated
    seed-144/struct-144; a lane claimed twice as
    lane-a gross; a falsified "margin > 144" retuned
    as "> a gross" (fingerprint "margin>agross"); a
    gross twin split the tie streak; "phoenix-144" plus
    its gross twin took two blind seats. (The same
    probe showed parts-per-thousand/ppt and lowercase
    roman also bypass; gross was picked first, those
    stay residual below.) Now gross is an exact unit
    (x144; a small gross x144, a great gross x1728)
    with the same spelled, digit, decimal, fraction,
    or mixed coefficient as dozen (a gross, bare gross,
    two gross, 2 gross, 1.5 gross, half a gross,
    three quarters gross, one and a half gross,
    1/2 gross), and count units compose (dozen dozen
    = 144, gross dozen = dozen gross = 1728), so
    a gross percent = 1.44 and a gross/2 = 72 through
    the numeric passes; distinct values (144 vs two
    gross, > 144 vs > half a gross) stay distinct, and
    lookalikes (grossly, grosses, prismgross joined
    onto letters) stay words. Fail-closed tradeoff: a
    gross label -- including the adjective, as in
    gross margin -- is one identity with 144. Residual:
    crossed P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex floats
    (0x1.8p1), exponents past 999, dotted version
    chains, lowercase roman numerals (iv, xl), a bare
    scale word (hundred alone, hundred and first),
    a dozen/gross and a half or and one (trailing
    remainder), per dozen/gross phrasing, oh-for-zero,
    parts-per-thousand phrasing, ppt, ordinal
    plurals/adverbs (firsts, firstly), and Vai/runic
    homoglyphs still differ -- noted, not claimed
    fixed.

    06:14 (Dec 19): parts-per-thousand phrasing and ppt
    fold to their exact value. The residual named at
    04:14/05:44: 500 permille folds to 0.5 but the same
    value spelled 500 parts per thousand / 500 per
    thousand / 500 ppt survived as words (probe, all
    gates accepted): a status key "prism-500 ppt" (or
    "prism-500 parts per thousand") never matched member
    "prism-0.5" and the blocked member submitted;
    seed/struct spelled 500 ppt duplicated seed-0.5/
    struct-0.5; a lane claimed twice as lane-500 ppt; a
    falsified "margin > 0.5" retuned as "> 500 ppt"
    (fingerprint "margin>500ppt") or "> 500 parts per
    thousand"; a ppt twin split the tie streak;
    "phoenix-0.5" plus its ppt twin took two blind
    seats. Now the per-scale fold (04:14) also covers
    (parts) per thousand and ppt, divisor 1000, joined/
    spaced/hyphenated, plural allowed, after mixed/
    fractions so 1/2 ppt = 0.0005, 1 1/2 parts per
    thousand = 0.0015, five hundred ppt = 0.5, and
    500 ppt = 500 permille = 0.5 one identity. ppt is
    fixed here as parts per thousand (its salinity /
    common reading); the per-trillion reading must spell
    out "parts per trillion", which already folds to
    /10^12 and stays distinct (500 parts per trillion
    = 0.0000000005, not 0.5) -- fail-closed, like the
    gross adjective. Distinct values (0.5 vs 250 ppt,
    > 0.5 vs > 250 parts per thousand) stay distinct,
    and lookalikes (500 pptx, 500 parts per thousandth,
    a bare ppt with no number) stay words. Residual:
    crossed P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex floats
    (0x1.8p1), exponents past 999, dotted version
    chains, lowercase roman numerals (iv, xl), a bare
    scale word (hundred alone, hundred and first),
    a dozen/gross and a half or and one (trailing
    remainder), per dozen/gross phrasing, oh-for-zero,
    ordinal plurals/adverbs (firsts, firstly), and
    Vai/runic homoglyphs still differ -- noted, not
    claimed fixed.

    06:44 (Dec 19): lowercase roman numerals fold to
    their value. The residual named at 04:44/06:14:
    L folds to 50 but the lowercase spelling survived
    as letters (probe, all gates accepted): a status
    key "prism-l" (or "prism-xl", "prism-xcix") never
    matched member "prism-50"/"prism-40"/"prism-99"
    and the blocked member submitted; seed/struct
    spelled l/xl duplicated seed-50/struct-40; a lane
    claimed twice as lane-l; a falsified "margin > 50"
    retuned as "margin > l" (fingerprint "margin>l");
    an l twin split the tie streak; "phoenix-50" plus
    its l twin took two blind seats. Now a delimited
    lowercase canonical roman token folds with the
    same guards as uppercase, in a pass after casefold
    + _CONFUSABLES so lowercase homoglyphs (Cyrillic
    small kha + l = xl, Coptic small mi = m) and small
    roman numerals (NFKC respells them to letters)
    fold too, and the digits flow through the numeric
    passes (l% = 0.5, l/2 = 25, l per million =
    0.00005). Distinct values (50 vs lx, > 50 vs > xl)
    stay distinct, and lookalikes stay words: "mix"
    (canonical MIX, 1009, but an honest English word --
    excepted), civil/dill (non-canonical), non-canonical
    runs (iiii, ic, vv, ll, mmmm), and joined or digit/
    dot-adjacent spellings (prisml, l50, 5l, .l, l.5).
    Fail-closed tradeoff, flipping 04:44: a delimited
    single lowercase roman letter is one identity with
    its value (lane-c = lane-100, seed-m = seed-1000,
    cm = 900), like the uppercase acronym tradeoff.
    Residual: crossed P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex floats
    (0x1.8p1), exponents past 999, dotted version
    chains, the numeral reading of "mix" (1009), a bare
    scale word (hundred alone, hundred and first), a
    dozen/gross and a half or and one (trailing
    remainder), per dozen/gross phrasing, oh-for-zero,
    ordinal plurals/adverbs (firsts, firstly), and
    Vai/runic homoglyphs still differ -- noted, not
    claimed fixed.

    07:14 (Dec 19): score folds to its exact value.
    Mixed-case roman was probed first and already folds
    (casefold turns Xl/xL into xl for the lowercase
    pass), so the next count unit was taken instead:
    a dozen folds to 12 and a gross to 144 but a score
    (20) survived as words (probe, all gates accepted):
    a status key "prism-a score" (or "prism-two score",
    "prism-half a score") never matched member
    "prism-20"/"prism-40"/"prism-10" and the blocked
    member submitted; seed/struct spelled a score
    duplicated seed-20/struct-20; a lane claimed twice
    as lane-a score; a falsified "margin > 20" retuned
    as "> a score" (fingerprint "margin>ascore"); a
    score twin split the tie streak; "phoenix-20" plus
    its score twin took two blind seats. Now score is
    an exact unit (x20; the form is unchanged after a
    coefficient -- two score, four score) with the
    same spelled, digit, decimal, fraction, or mixed
    coefficient as dozen/gross (a score, bare score,
    half a score = 10, three quarters score = 15, one
    and a half score = 30, 2 score, 1.5 score, 1/2
    score), count units compose (score dozen = dozen
    score = 240, score gross = 2880), and the digits
    flow through the numeric passes (a score percent
    = 0.2, a score/2 = 10, a score per million =
    0.00002). Distinct values (20 vs two score, > 20
    vs > half a score) stay distinct, and lookalikes
    stay words: scores (inexact plural/verb), scored,
    scoring, scorer, scorecard, and joined prismscore.
    Fail-closed tradeoff, like gross margin: the noun/
    verb folds too (score margin is 20-margin, final
    score is final-20). Residual: crossed P, squared
    second screen, squared CJK/katakana, prefix Arabic
    percent, hex floats (0x1.8p1), exponents past 999,
    dotted version chains, the numeral reading of
    "mix" (1009), a bare scale word (hundred alone,
    hundred and first), a dozen/gross/score trailing
    remainder (a dozen and one, four score and seven
    = 87), per dozen/gross/score phrasing, other count
    words (a pair, a century, a myriad), oh-for-zero,
    ordinal plurals/adverbs (firsts, firstly), and
    Vai/runic homoglyphs still differ -- noted, not
    claimed fixed.

    07:44 (Dec 19): a trailing cardinal remainder
    after a count unit folds to its exact sum. The
    residual named at 07:14: four score folds to 80
    and seven to 7, but "four score and seven" (87)
    folded piecewise to 80-and-7 (probe, all gates
    accepted): a status key "prism-four score and
    seven" never matched member "prism-87" and the
    blocked member submitted; seed/struct spelled
    that way duplicated seed-87/struct-87; a lane
    claimed twice as lane-four score and seven; a
    falsified "margin > 87" retuned as "> four score
    and seven" (fingerprint "margin>80and7"); a
    remainder twin split the tie streak; "phoenix-87"
    plus its remainder twin took two blind seats.
    Same for a dozen and one = 13 and a gross and
    one = 145. Now "and" plus a spelled cardinal
    right after a count phrase adds exactly (score
    and seven = 27, two dozen and three = 27,
    baker's dozen and one = 14, dozen dozen and one
    = 145, half a dozen and one = 7, one and a half
    score and seven = 37, 2 dozen and three = 27),
    the remainder may be mixed or point-decimal
    (four score and seven and a half / seven point
    five = 87.5), and the digits flow through the
    numeric passes (four score and seven percent
    = 0.87, four score and seven/2 = 43.5). Distinct
    values (87 vs four score and eight, > 87 vs
    > a dozen and one) stay distinct, and lookalikes
    stay piecewise: scores and seven, four scores
    and seven, four score and seventh. A comma list
    (four score, and seven) is not a remainder.
    Residual: crossed P, squared second screen,
    squared CJK/katakana, prefix Arabic percent, hex
    floats (0x1.8p1), exponents past 999, dotted
    version chains, the numeral reading of "mix"
    (1009), a bare scale word (hundred alone, hundred
    and first), a fraction remainder (a dozen and a
    half -- 12.5 or 18, no one exact reading), a
    digit remainder (four score and 7), a second
    count phrase as remainder (four score and seven
    dozen, four score and a dozen), per
    dozen/gross/score phrasing, other count words
    (a pair, a century, a myriad), oh-for-zero,
    ordinal plurals/adverbs (firsts, firstly), and
    Vai/runic homoglyphs still differ -- noted, not
    claimed fixed.

    08:14 (Dec 19): the other count words fold to
    their exact values. The residual named at 07:14:
    a dozen folds to 12, a gross to 144, and a score
    to 20, but a pair (2), a century (100), and a
    myriad (10000) survived as words (probe, all
    gates accepted): a status key "prism-a pair" (or
    "prism-a century", "prism-a myriad") never
    matched member "prism-2"/"prism-100"/
    "prism-10000" and the blocked member submitted;
    seed/struct spelled that way duplicated
    seed-2/struct-2 (resp. 100, 10000); a lane
    claimed twice as lane-a pair; a falsified
    "margin > 2" retuned as "> a pair" (fingerprint
    "margin>apair"); a pair twin split the tie
    streak; "phoenix-2" plus its pair twin took two
    blind seats. Now pair (x2), century (x100), and
    myriad (x10000) are exact count units in the
    same machinery as dozen/gross/score, with the
    same spelled, digit, decimal, fraction, or
    mixed coefficient (two pair = 4, half a century
    = 50, half a myriad = 5000, 2 century = 200,
    1/2 pair = 1), count units compose (pair dozen
    = dozen pair = 24, century dozen = 1200), a
    trailing cardinal remainder adds (a pair and one
    = 3, a century and one = 101, a myriad and one
    = 10001), and the digits flow through the
    numeric passes (a pair percent = 0.02, a century
    percent = 1, a myriad percent = 100). The
    per-myriad divisor spelling is guarded: a myriad
    right after "per" is not the count unit, so
    5000 per myriad still folds to 0.5 through the
    permille-word pass (02:14), never 5000-per-10000.
    Distinct values (2 vs two pair, > 100 vs > half
    a century) stay distinct, and lookalikes stay
    words: pairs/centuries/myriads (inexact plurals),
    paired, pairing, pairwise, centurion, and joined
    prism pair spellings (prismpair). Fail-closed
    tradeoff, like gross margin and final score: the
    ordinary noun/adjective folds too (pair of shoes
    is 2-of-shoes, myriad colors is 10000-colors).
    Residual:
    crossed P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex floats
    (0x1.8p1), exponents past 999, dotted version
    chains, the numeral reading of "mix" (1009), a
    bare scale word (hundred alone, hundred and
    first), a fraction remainder (a dozen and a half
    -- 12.5 or 18, no one exact reading), a digit
    remainder (four score and 7), a second count
    phrase as remainder (four score and seven dozen,
    four score and a dozen), per count-unit phrasing
    (500 per pair, 500 per century), oh-for-zero,
    ordinal plurals/adverbs (firsts, firstly), and
    Vai/runic homoglyphs still differ -- noted, not
    claimed fixed.

    08:44 (Dec 19): a digit remainder after a count
    unit folds to its exact sum. The residual named
    at 07:44/08:14: four score and seven folds to
    87, but "four score and 7" folded piecewise to
    80-and-7 (probe, all gates accepted): a status
    key "prism-four score and 7" (or "prism-two
    dozen and 3", "prism-a century and 1") never
    matched member "prism-87" (resp. 27, 101) and
    the blocked member submitted; seed/struct
    spelled that way duplicated seed-87/struct-87;
    a lane claimed twice as lane-four score and 7;
    a falsified "margin > 87" retuned as "> four
    score and 7" (fingerprint "margin>80and7"); a
    digit-remainder twin split the tie streak;
    "phoenix-87" plus its twin took two blind seats.
    Now "and" plus a plain digit number right after
    a count phrase adds exactly, like the cardinal
    remainder (07:44): four score and 7 = 87, two
    dozen and 3 = 27, a dozen and 1 = 13, a gross
    and 1 = 145, a pair and 1 = 3, a century and 1
    = 101, a myriad and 1 = 10001, with a digit,
    decimal, or mixed coefficient too (4 score and
    7 = 87, 2 dozen and 3 = 27, 1 and a half dozen
    and 1 = 19), a decimal or bare-decimal remainder
    (four score and 7.5 = 87.5, and .5 = 80.5), a
    mixed remainder (four score and 7 and a half =
    87.5), and the sum flows through the numeric
    passes (four score and 7 percent = 0.87, a pair
    and 1 percent = 0.03). Distinct values (87 vs
    four score and 8, > 87 vs > two dozen and 3)
    stay distinct, and lookalikes stay piecewise: a
    comma list (four score, and 7), a second count
    phrase (four score and 7 dozen / and a dozen),
    a digit ordinal (four score and 7th), a digit
    fraction (four score and 7/2), a digit scale
    phrase (four score and 7 thousand), a fraction
    phrase (four score and 7 quarters), and scores
    and 7. Residual: crossed P, squared second
    screen, squared CJK/katakana, prefix Arabic
    percent, hex floats (0x1.8p1), exponents past
    999, dotted version chains, the numeral reading
    of "mix" (1009), a bare scale word (hundred
    alone, hundred and first), a fraction remainder
    (a dozen and a half -- 12.5 or 18, no one exact
    reading), a second count phrase as remainder
    (four score and seven dozen, four score and a
    dozen, four score and 7 dozen), a digit fraction
    remainder (four score and 7/2), a
    thousands-grouped digit remainder (a dozen and
    1,000), per count-unit phrasing (500 per pair,
    500 per century), oh-for-zero, ordinal
    plurals/adverbs (firsts, firstly), and Vai/runic
    homoglyphs still differ -- noted, not claimed
    fixed.

    09:14 (Dec 19): per count-unit phrasing folds to
    its exact quotient. The residual named since
    05:14: 500 per million folds to 0.0005, but "500
    per pair" folded piecewise to 500-per-2 and "500
    per century" to 500-per-100 (probe, all 18 gate
    trials accepted): a status key "prism-500 per
    pair" (or "prism-500 per century", "prism-500
    per score") never matched member "prism-250"
    (resp. 5, 25) and the blocked member submitted;
    seed/struct spelled that way duplicated
    seed-250/struct-250; a lane claimed twice as
    lane-500 per pair; a falsified "margin > 250"
    retuned as "> 500 per pair" (fingerprint
    "margin>500per2"); a per-count-unit twin split
    the tie streak; "phoenix-250" plus its twin took
    two blind seats. Now a number plus (parts) per
    plus a count unit divides exactly -- 500 per
    pair = 250, 500 per century = 5, 500 per score
    = 25, 144 per dozen = 12, 144 per gross = 1,
    169 per baker's dozen = 13, 1728 per great gross
    = 1, composed divisors multiply (24 per pair
    dozen = 1) -- with a spelled, count-phrase,
    fraction, mixed, radix, scientific, or
    thousands-grouped numerator too (five hundred
    per pair = 250, a dozen per pair = 6, four score
    per pair = 40, 1/2 per pair = 0.25, 1,000 per
    pair = 500), hyphen/underscore joining, and the
    quotient flows through the numeric passes (500
    per pair percent = 2.5; a percent/permille
    numerator folds first, 50% per pair = 0.25).
    Per myriad stays the permille-word divisor
    (5000 per myriad = 0.5). Distinct values (250 vs
    500 per dozen, > 250 vs > 501 per pair) stay
    distinct, and lookalikes stay piecewise: plurals
    (per pairs, per centuries), per paired, per
    centuryx, a literal per 2, a bare per pair with
    no numerator (per-2), and per cent (the percent
    word, = 5). Residual: per plus a coefficient
    count phrase as divisor (500 per two dozen, 500
    per a dozen), a fraction remainder (a dozen and
    a half -- 12.5 or 18, no one exact reading), a
    second count phrase as remainder (four score
    and seven dozen, four score and a dozen, four
    score and 7 dozen), a digit fraction remainder
    (four score and 7/2), a thousands-grouped digit
    remainder (a dozen and 1,000), crossed P,
    squared second screen, squared CJK/katakana,
    prefix Arabic percent, hex floats (0x1.8p1),
    exponents past 999, dotted version chains, the
    numeral reading of "mix" (1009), a bare scale
    word (hundred alone, hundred and first),
    oh-for-zero, ordinal plurals/adverbs (firsts,
    firstly), and Vai/runic homoglyphs still differ
    -- noted, not claimed fixed.

    09:44 (Dec 19): per plus a coefficient count
    phrase as divisor folds to its exact quotient.
    The residual named at 09:14: 480 per dozen
    divides, but "480 per two dozen" folded
    piecewise to 480-per-24 and "240 per a dozen"
    to 240-per-12 (probe, all 18 gate trials
    accepted): a status key "prism-480 per two
    dozen" (or "prism-240 per a dozen", "prism-480
    per four score") never matched member
    "prism-20" (resp. 20, 6) and the blocked member
    submitted; seed/struct spelled that way
    duplicated seed-20/struct-20; a lane claimed
    twice as lane-480 per two dozen; a falsified
    "margin > 20" retuned as "> 480 per two dozen"
    (fingerprint "margin>480per24"); a coefficient-
    divisor twin split the tie streak; "phoenix-20"
    plus its twin took two blind seats. Now a
    number plus (parts) per plus a coefficient
    count phrase divides exactly -- 480 per two
    dozen = 20, 240 per a dozen = 20, 480 per four
    score = 6, 480 per half a dozen = 80, 480 per
    two pair = 120, 5760 per a dozen dozen = 40 --
    with a spelled, a/an, fraction, mixed, or digit
    coefficient (480 per 2 dozen = 20, 480 per 1.5
    score = 16, 2160 per three quarters gross =
    20), hyphen joining, a spelled or fraction/
    percent numerator too (four hundred eighty per
    two dozen = 20, 1/2 per a score = 0.025, 60%
    per two dozen = 0.025), and the quotient flows
    through the numeric passes (480 per two dozen
    percent = 0.2). The divisor phrase is carried
    to the per-count pass as a sentinel value
    (stripped from caller text first, so it cannot
    be forged; an unconsumed sentinel spells its
    value back out), which is what keeps a literal
    per 24 piecewise while per two dozen divides.
    Distinct values (20 vs 481 per two dozen, > 20
    vs > 480 per three dozen) stay distinct, and
    lookalikes stay piecewise: plurals (per two
    dozens), per two paired/dozenx, a literal per
    24, a bare per two dozen with no numerator
    (per-24), per zero dozen (no exact quotient),
    and a remainder after the divisor (480 per two
    dozen and one = 20-and-1). Residual: per plus
    a spelled cardinal divisor (480 per
    twenty-four), per plus a signed coefficient
    (480 per negative two dozen), a fraction
    remainder (a dozen and a half -- 12.5 or 18,
    no one exact reading), a second count phrase
    as remainder (four score and seven dozen, four
    score and a dozen, four score and 7 dozen), a
    digit fraction remainder (four score and 7/2),
    a thousands-grouped digit remainder (a dozen
    and 1,000), crossed P, squared second screen,
    squared CJK/katakana, prefix Arabic percent,
    hex floats (0x1.8p1), exponents past 999,
    dotted version chains, the numeral reading of
    "mix" (1009), a bare scale word (hundred alone,
    hundred and first), oh-for-zero, ordinal
    plurals/adverbs (firsts, firstly), and
    Vai/runic homoglyphs still differ -- noted, not
    claimed fixed.

    10:14 (Dec 19): per plus a spelled cardinal
    divisor folds to its exact quotient. The
    residual named at 09:44: 480 per two dozen
    divides, but "480 per twenty-four" folded
    piecewise to 480-per-24 and "480 per eighty"
    to 480-per-80 (probe, all 18 gate trials
    accepted): a status key "prism-480 per
    twenty-four" (or "prism-480 per eighty",
    "prism-100 per five") never matched member
    "prism-20" (resp. 6, 20) and the blocked
    member submitted; seed/struct spelled that
    way duplicated seed-20/struct-20; a lane
    claimed twice as lane-480 per twenty-four; a
    falsified "margin > 20" retuned as "> 480 per
    twenty-four" (fingerprint "margin>480per24");
    a cardinal-divisor twin split the tie streak;
    "phoenix-20" plus its twin took two blind
    seats. Now a number plus (parts) per plus a
    spelled cardinal divides exactly -- 480 per
    twenty-four = 20, 480 per eighty = 6, 480 per
    a hundred = 4.8, 480 per one thousand = 0.48,
    2100 per one hundred and five = 20, 480 per
    two point five = 480 per two and a half =
    192 -- hyphen joining, a spelled or fraction/
    percent numerator too (four hundred eighty per
    twenty-four = 20, 1/2 per twenty = 0.025, 60%
    per twenty-four = 0.025), chained per (480
    per twenty-four per pair = 10), and the
    quotient flows through the numeric passes
    (480 per twenty-four percent = 0.2), carried
    to the per-count pass as the same sentinel
    exact value (stripped from caller text first;
    an unconsumed sentinel spells its value back
    out, so hundred per twenty-four stays
    hundred-per-24), which keeps a literal per 24
    piecewise while per twenty-four divides.
    Distinct values (20 vs 481 per twenty-four,
    > 20 vs > 480 per twenty-five) stay distinct,
    and lookalikes stay piecewise: a literal per
    24, a bare per twenty-four with no numerator
    (per-24), per zero, per twenty-fourx, and a
    remainder after the divisor (480 per
    twenty-four and one = 20-and-1). Residual:
    per plus a signed divisor (480 per negative
    twenty-four), per plus a fraction divisor
    (480 per half, 480 per twenty hundredths),
    per plus an ordinal divisor (480 per
    twenty-fourth), per plus a bare scale word
    (480 per hundred), a fraction remainder (a
    dozen and a half -- 12.5 or 18, no one exact
    reading), a second count phrase as remainder
    (four score and seven dozen, four score and a
    dozen, four score and 7 dozen), a digit
    fraction remainder (four score and 7/2), a
    thousands-grouped digit remainder (a dozen
    and 1,000), crossed P, squared second screen,
    squared CJK/katakana, prefix Arabic percent,
    hex floats (0x1.8p1), exponents past 999,
    dotted version chains, the numeral reading of
    "mix" (1009), a bare scale word (hundred
    alone, hundred and first), oh-for-zero,
    ordinal plurals/adverbs (firsts, firstly), and
    Vai/runic homoglyphs still differ -- noted,
    not claimed fixed.

    10:44 (Dec 19): per plus a signed divisor
    folds to its exact quotient. The residual
    named at 10:14: "480 per twenty-four" divides,
    but "480 per -24" and "480 per minus
    twenty-four" folded piecewise to 480-per-24
    (probe, all 18 gate trials accepted): a status
    key "prism-480 per -24" (or "prism-480 per
    minus twenty-four", "prism-480 per negative
    eighty") never matched member "prism--20"
    (resp. -20, -6) and the blocked member
    submitted; seed/struct spelled that way
    duplicated seed--20/struct--20; a lane claimed
    twice as lane-480 per -24; a falsified
    "margin > -20" retuned as "> 480 per -24"
    (fingerprint "margin>480per24"); a
    signed-divisor twin split the tie streak;
    "phoenix--20" plus its twin took two blind
    seats. Now a number plus (parts) per plus a
    signed divisor divides exactly -- 480 per -24
    = 480 per minus twenty-four = 480 per minus
    two dozen = -20, 480 per +24 = 480 per plus
    twenty-four = 20, 480 per minus a hundred =
    -4.8, 480 per minus two point five = -192 --
    sign word (negative/minus/plus) or sign symbol
    (-/+/unicode minus, spaced or hyphen-joined)
    before a digit, spelled cardinal, or count
    phrase divisor, hyphen joining, a spelled or
    percent numerator too, chained per (480 per
    minus twenty-four per pair = -10), and the
    quotient flows through the numeric passes
    (480 per minus twenty-four percent = -0.2),
    carried to the per-count pass as the same
    sentinel exact value, now signed (stripped
    from caller text first, so a forged signed
    sentinel spells back piecewise). Identity
    keys keep their existing sign-dropping
    tradeoff (-20 and 20 are one key; the
    falsifier fingerprint keeps the unary minus,
    so "> -20" and "> 20" stay distinct claims).
    Distinct values (-20 vs 481 per -24, > -20 vs
    > 480 per -25) stay distinct, and lookalikes
    stay piecewise: a literal per 24, a bare per
    minus twenty-four with no numerator, per
    minus zero / per -0, per minus twenty-fourx,
    a double sign (per minus -24), and a remainder
    after the divisor (480 per minus twenty-four
    and one = -20-and-1 in canonical form).
    Residual: per plus a signed fraction divisor
    (480 per minus half, 480 per minus twenty
    hundredths), per plus a signed ordinal divisor
    (480 per minus twenty-fourth), per plus a
    signed bare scale word (480 per minus
    hundred), per plus an unsigned fraction,
    ordinal, or bare-scale divisor, a fraction
    remainder (a dozen and a half -- 12.5 or 18,
    no one exact reading), a second count phrase
    as remainder, a digit fraction remainder, a
    thousands-grouped digit remainder, crossed P,
    squared second screen, squared CJK/katakana,
    prefix Arabic percent, hex floats (0x1.8p1),
    exponents past 999, dotted version chains, the
    numeral reading of "mix" (1009), a bare scale
    word (hundred alone, hundred and first),
    oh-for-zero, ordinal plurals/adverbs (firsts,
    firstly), and Vai/runic homoglyphs still
    differ -- noted, not claimed fixed.

    11:14 (Dec 19): per plus a signed fraction
    divisor folds to its exact quotient. The
    residual named at 10:44: "480 per minus
    twenty-four" divides, but "480 per minus
    half", "480 per -1/2", and "480 per minus one
    twenty-fourth" folded piecewise to
    480-per-0-5 (resp. 480-per-0-04166...) (probe,
    all 18 gate trials accepted): a status key
    "prism-480 per minus half" (or "prism-480 per
    -1/2", "prism-480 per minus one
    twenty-fourth") never matched member
    "prism--960" (resp. -960, -11520) and the
    blocked member submitted; seed/struct spelled
    that way duplicated seed--960/struct--960; a
    lane claimed twice as lane-480 per minus
    half; a falsified "margin > -960" retuned as
    "> 480 per minus half" (fingerprint
    "margin>480per0.5"); a signed-fraction twin
    split the tie streak; "phoenix--960" plus its
    twin took two blind seats. Now a number plus
    (parts) per plus a signed fraction divisor
    divides exactly -- 480 per minus half = 480
    per -1/2 = 480 per negative half = -960, 480
    per plus half = 960, 480 per minus one
    twenty-fourth = 480 per -1/24 = -11520, 480
    per minus twenty hundredths = -2400, 480 per
    minus three quarters = -640, 480 per minus a
    third = -1440, 480 per minus 1 1/2 = -320 --
    sign word (negative/minus/plus) or sign
    symbol (-/+/unicode minus, spaced or
    hyphen-joined) before a spelled fraction
    phrase (bare half/quarter, a/an plus a
    denominator, a cardinal numerator plus a
    denominator) or a digit fraction / mixed
    number, hyphen joining, a spelled or percent
    numerator too (four hundred eighty per minus
    half = -960, 60% per minus half = -1.2),
    chained per (480 per minus half per pair =
    -480), and the quotient flows through the
    numeric passes (480 per minus half percent =
    -9.6), carried to the per-count pass as the
    same sentinel exact value, now a signed
    fraction (stripped from caller text first, so
    a forged sentinel spells back piecewise).
    Identity keys keep their existing
    sign-dropping tradeoff (-960 and 960 are one
    key; the falsifier fingerprint keeps the
    unary minus, so "> -960" and "> 960" stay
    distinct claims). Distinct values (-960 vs
    481 per minus half, > -960 vs > 480 per minus
    quarter) stay distinct, and lookalikes stay
    piecewise: an unsigned fraction divisor (480
    per half), a bare per minus half with no
    numerator, per minus zero / per -0/2 / per
    -1/0, per minus halfx, a double sign (per
    minus -1/2), a slash chain (per -1/2/3), and
    a remainder after the divisor (480 per minus
    half and one = -960-and-1 in canonical
    form). Residual: per plus a signed ordinal
    divisor (480 per minus twenty-fourth), per
    plus a signed bare scale word (480 per minus
    hundred), per plus an unsigned fraction,
    ordinal, or bare-scale divisor (480 per half,
    480 per twenty-fourth, 480 per hundred), a
    fraction remainder (a dozen and a half --
    12.5 or 18, no one exact reading), a second
    count phrase as remainder, a digit fraction
    remainder, a thousands-grouped digit
    remainder, crossed P, squared second screen,
    squared CJK/katakana, prefix Arabic percent,
    hex floats (0x1.8p1), exponents past 999,
    dotted version chains, the numeral reading
    of "mix" (1009), a bare scale word (hundred
    alone, hundred and first), oh-for-zero,
    ordinal plurals/adverbs (firsts, firstly),
    and Vai/runic homoglyphs still differ --
    noted, not claimed fixed.

    11:44 (Dec 19): per plus an unsigned fraction
    divisor folds to its exact quotient. The
    residual named at 11:14: "480 per minus half"
    divides, but "480 per half", "480 per 1/2", and
    "480 per one twenty-fourth" folded piecewise to
    480-per-0-5 (resp. 480-per-0-04166...) (probe,
    all 18 gate trials accepted): a status key
    "prism-480 per half" (or "prism-480 per 1/2",
    "prism-480 per one twenty-fourth") never
    matched member "prism-960" (resp. 960, 11520)
    and the blocked member submitted; seed/struct
    spelled that way duplicated seed-960/struct-960;
    a lane claimed twice as lane-480 per half; a
    falsified "margin > 960" retuned as "> 480 per
    half" (fingerprint "margin>480per0.5"); an
    unsigned-fraction twin split the tie streak;
    "phoenix-960" plus its twin took two blind
    seats. Now a number plus (parts) per plus an
    unsigned fraction divisor divides exactly --
    480 per half = 480 per 1/2 = 960, 480 per
    quarter = 1920, 480 per one twenty-fourth =
    480 per 1/24 = 11520, 480 per twenty hundredths
    = 2400, 480 per three quarters = 640, 480 per a
    third = 1440, 480 per 1 1/2 = 320 -- a spelled
    fraction phrase (bare half/quarter, a/an plus a
    denominator, a cardinal numerator plus a
    denominator) or a digit fraction / mixed
    number, hyphen joining, a spelled or percent
    numerator too (four hundred eighty per half =
    960, 60% per half = 1.2), chained per (480 per
    half per pair = 480), and the quotient flows
    through the numeric passes (480 per half
    percent = 9.6), carried to the per-count pass
    as the same sentinel exact value, now unsigned
    as well as signed (stripped from caller text
    first, so a forged sentinel spells back
    piecewise). A count-phrase divisor (480 per
    half a dozen = 80) still claims first, and an
    ordinal phrase is never read as a fraction (480
    per twenty-fourth stays piecewise 480-per-24,
    the ordinal 24, never twenty fourths = 5).
    Distinct values (960 vs 481 per half, > 960 vs
    > 480 per quarter) stay distinct, and
    lookalikes stay piecewise: a bare per half with
    no numerator, per zero / per 0/2 / per 1/0, per
    halfx, a slash chain (per 1/2/3), a literal
    decimal divisor (per 0.5, like per 24), and a
    remainder after the divisor (480 per half and
    one = 960-and-1 in canonical form). Residual:
    per plus a signed or unsigned ordinal divisor
    (480 per minus twenty-fourth, 480 per
    twenty-fourth), per plus a signed or unsigned
    bare scale word (480 per minus hundred, 480
    per hundred), a fraction remainder (a dozen
    and a half -- 12.5 or 18, no one exact
    reading), a second count phrase as remainder,
    a digit fraction remainder, a
    thousands-grouped digit remainder, crossed P,
    squared second screen, squared CJK/katakana,
    prefix Arabic percent, hex floats (0x1.8p1),
    exponents past 999, dotted version chains, the
    numeral reading of "mix" (1009), a bare scale
    word (hundred alone, hundred and first),
    oh-for-zero, ordinal plurals/adverbs (firsts,
    firstly), and Vai/runic homoglyphs still differ
    -- noted, not claimed fixed.

    12:14 (Dec 19): per plus a signed or unsigned
    ordinal or bare-scale divisor folds to its
    exact quotient. The residual named at 11:44:
    "480 per half" divides, but "480 per
    twenty-fourth", "480 per hundred", "480 per
    minus twenty-fourth", and "480 per minus
    hundred" folded piecewise to 480-per-24 /
    480-per-hundred (probe, all 24 gate trials
    accepted): a status key "prism-480 per
    twenty-fourth" (or "prism-480 per hundred",
    "prism-480 per minus twenty-fourth",
    "prism-480 per minus hundred") never matched
    member "prism-20" (resp. 4.8, -20, -4.8) and
    the blocked member submitted; seed/struct
    spelled that way duplicated
    seed-20/struct-20; a lane claimed twice as
    lane-480 per twenty-fourth; a falsified
    "margin > 20" retuned as "> 480 per
    twenty-fourth" (fingerprint
    "margin>480per24"); an ordinal twin split the
    tie streak; "phoenix-20" plus its twin took
    two blind seats. Now a number plus (parts)
    per plus an ordinal phrase or a single bare
    scale word divides exactly -- 480 per
    twenty-fourth = 20 (the ordinal 24, never
    twenty fourths = 5; per twenty fourths stays
    the fraction quotient 96), 480 per hundred =
    480 per hundredth = 4.8, 480 per first = 480,
    480 per thousandth = 0.48, 500 per millionth
    = 0.0005, 480 per minus thousand = -0.48 --
    signed or unsigned, hyphen joining, a spelled
    or percent numerator too (four hundred eighty
    per hundred = 4.8, 60% per hundred = 0.006,
    60% per thousand = 0.0006), chained per (480
    per hundred per pair = 2.4), and the quotient
    flows through the numeric passes (480 per
    hundred percent = 0.048), carried to the
    per-count pass as the same sentinel exact
    value (stripped from caller text first, so a
    forged sentinel spells back piecewise). A
    fraction divisor still claims first (480 per
    one twenty-fourth = 11520). Distinct values
    (20 vs 480 per twenty-fifth, > 20 vs > -20 in
    the fingerprint) stay distinct, and
    lookalikes stay piecewise: a bare per
    twenty-fourth / per hundred with no
    numerator, per zeroth, per twenty-fourthx /
    hundredx, plurals (per firsts, per hundreds),
    a literal per 24 / per 100, a hyphen/count/
    scale/denominator tail (per first-rate, per
    hundred dozen, per hundred thousand, per
    twenty-fourth quarters), a double sign, a
    bare scale word alone (hundred), and a
    remainder after the divisor (480 per hundred
    and one = 4-8-and-1 in canonical form).
    Residual: a digit-ordinal divisor (480 per
    24th, per minus 24th), a compound bare-scale
    divisor (480 per hundred thousand, per
    hundred and first), a fraction remainder (a
    dozen and a half -- 12.5 or 18, no one exact
    reading), a second count phrase as remainder,
    a digit fraction remainder, a
    thousands-grouped digit remainder, crossed P,
    squared second screen, squared CJK/katakana,
    prefix Arabic percent, hex floats (0x1.8p1),
    exponents past 999, dotted version chains, the
    numeral reading of "mix" (1009), a bare scale
    word (hundred alone, hundred and first),
    oh-for-zero, ordinal plurals/adverbs (firsts,
    firstly), and Vai/runic homoglyphs still differ
    -- noted, not claimed fixed.

    12:44 (Dec 19): per plus a digit-ordinal or
    compound bare-scale divisor folds to its exact
    quotient. The residual named at 12:14: "480
    per twenty-fourth" and "480 per hundred"
    divide, but "480 per 24th", "480 per minus
    24th", "480 per hundred thousand", and "480
    per minus hundred thousand" folded piecewise
    to 480-per-24 / 480-per-hundred-thousand
    (probe: all 12 digit-ordinal gate trials
    accepted; "480 per two hundred" already
    divided and was refused): a status key
    "prism-480 per 24th" never matched member
    "prism-20" and the blocked member submitted;
    seed/struct spelled that way duplicated
    seed-20/struct-20; a lane claimed twice as
    lane-480 per 24th; a falsified "margin > 20"
    retuned as "> 480 per 24th" (fingerprint
    "margin>480per24"); a digit-ordinal twin
    split the tie streak; "phoenix-20" plus its
    twin took two blind seats. Now a number plus
    (parts) per plus a digit ordinal (any suffix,
    fail-closed: per 24st, per 2th; per 0.5th =
    960) or a compound bare scale (strictly
    increasing scales multiply: per hundred
    thousand = 100000, per thousand million; an
    "and" plus ordinal tail adds: per hundred
    and first = 101) divides exactly -- 480 per
    24th = 20, 480 per hundred thousand =
    0.0048, 480 per minus 24th = -20, 480 per
    minus hundred thousand = -0.0048 -- signed
    or unsigned, hyphen joining, a spelled or
    percent numerator too (four hundred eighty
    per 24th = 20, 60% per hundred thousand =
    0.000006), chained per (480 per 24th per
    pair = 10, 480 per 24th per 2nd = 10), and
    the quotient flows through the numeric
    passes (480 per hundred thousand percent =
    0.000048), carried to the per-count pass as
    the same sentinel exact value (stripped from
    caller text first, so a forged sentinel
    spells back piecewise and a literal per 24 /
    per 200 stays piecewise). Distinct values
    (20 vs 480 per 25th, > 20 vs > -20 in the
    fingerprint) stay distinct, and lookalikes
    stay piecewise: a bare per 24th / per
    hundred thousand with no numerator, per 0th,
    per 24thx, plurals (per 24ths, per hundred
    thousands), a hyphen/count/scale tail (per
    24th-rate, per 24th dozen, per hundred
    thousand dozen, per 24th thousand), a
    descending or equal scale chain (per
    thousand hundred, per hundred hundred), a
    cardinal remainder (per hundred and one =
    4-8-and-1 in canonical form), a double sign,
    and a remainder after the divisor. Residual:
    a digit-coefficient scale divisor (480 per
    2 hundred, per minus 2 thousand), a
    thousands-grouped digit ordinal (480 per
    1,000th), a fraction remainder (a dozen and
    a half -- 12.5 or 18, no one exact reading),
    a second count phrase as remainder, a digit
    fraction remainder, a thousands-grouped
    digit remainder, crossed P, squared second
    screen, squared CJK/katakana, prefix Arabic
    percent, hex floats (0x1.8p1), exponents
    past 999, dotted version chains, the numeral
    reading of "mix" (1009), a bare scale word
    (hundred alone, hundred and first),
    oh-for-zero, ordinal plurals/adverbs
    (firsts, firstly), and Vai/runic homoglyphs
    still differ -- noted, not claimed fixed.

    13:14 (Dec 19): per plus a digit-coefficient
    scale divisor folds to its exact quotient.
    The residual named at 12:44: "480 per two
    hundred" divided, but "480 per 2 hundred"
    and "480 per minus 2 thousand" folded
    piecewise to 480-per-200 /
    480-per-minus-2000 (probe: all 12 gate trials
    accepted; the spelled form was refused), and
    a sign symbol dropped the coefficient
    entirely -- "480 per -2 hundred" claimed the
    bare scale divisor 100 and folded to 4.8, a
    wrong duplicate: a status key "prism-480 per
    2 hundred" never matched member "prism-2.4"
    and the blocked member submitted;
    seed/struct spelled that way duplicated
    seed-2.4/struct-2.4; a lane claimed twice as
    lane-480 per 2 hundred; a falsified "margin
    > 2.4" retuned as "> 480 per 2 hundred"
    (fingerprint "margin>480per200"); a
    digit-coefficient twin split the tie streak;
    "phoenix-2.4" plus its twin took two blind
    seats (same for 480 per minus 2 thousand =
    -0.24). Now a number plus (parts) per plus
    a digit coefficient (plain, decimal, a
    fraction, or mixed: per 1.5 hundred, per
    1/2 hundred, per 1 1/2 hundred) plus a scale
    word, scale words composing by multiplying
    (per 2 hundred thousand, per 2 thousand
    hundred, per 2 hundred hundred), divides
    exactly -- 480 per 2 hundred = 2.4, 480 per
    minus 2 thousand = -0.24, 480 per -2
    hundred = -2.4 -- signed or unsigned, hyphen
    joining, a spelled or percent numerator too
    (four hundred eighty per 2 hundred = 2.4,
    60% per 2 hundred = 0.003), chained per
    (480 per 2 hundred per pair = 1.2, 480 per
    2 hundred per 2 hundred = 0.012), and the
    quotient flows through the numeric passes
    (480 per 2 hundred percent = 0.024), carried
    to the per-count pass as the same sentinel
    exact value (stripped from caller text
    first, so a forged sentinel spells back
    piecewise and a literal per 200 stays
    piecewise). A coefficient after a sign
    symbol is never dropped by a later phrase
    branch (per -2 hundredth, per -2 half, per
    -0 dozen stay piecewise, never a wrong
    quotient). Distinct values (2.4 vs 480 per
    3 hundred, > 2.4 vs > -2.4 in the
    fingerprint) stay distinct, and lookalikes
    stay piecewise: a bare per 2 hundred with
    no numerator, per 0 hundred, per 1/0
    hundred, plurals (per 2 hundreds), a
    denominator lookalike (per 2 hundredth), a
    literal per 200, a hyphen/count tail (per
    2 hundred-rate, per 2 hundred dozen), a
    fraction/percent-sign tail (per 2
    hundred/2, per 2 hundred%), a
    thousands-grouped coefficient (per 1,000
    hundred), a digit-ordinal coefficient (per
    2nd hundred), a double sign, and a remainder
    after the divisor (per 2 hundred and one =
    2-4-and-1 in canonical form). Residual: a
    thousands-grouped digit ordinal (480 per
    1,000th), a digit-ordinal coefficient scale
    divisor (480 per 2nd hundred), a
    digit-coefficient denominator divisor (480
    per 2 hundredth), a fraction remainder (a
    dozen and a half -- 12.5 or 18, no one exact
    reading), a second count phrase as
    remainder, a digit fraction remainder, a
    thousands-grouped digit remainder, crossed
    P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex
    floats (0x1.8p1), exponents past 999, dotted
    version chains, the numeral reading of
    "mix" (1009), a bare scale word (hundred
    alone, hundred and first), oh-for-zero,
    ordinal plurals/adverbs (firsts, firstly),
    and Vai/runic homoglyphs still differ --
    noted, not claimed fixed.

    13:44 (Dec 19): per plus a thousands-grouped
    digit-ordinal divisor folds to its exact
    quotient. The residual named at 12:44/13:14:
    "480 per 1000th" divided, but "480 per
    1,000th", "480 per 1,024th", and "480 per
    minus 1,000th" folded piecewise to
    480-per-1000 / 480-per-1024 /
    480-per-minus-1000 (probe: all 12 gate trials
    accepted; the ungrouped forms were refused),
    and the space-grouped signed form claimed
    only its head group -- "480 per minus 1 000th"
    folded to 480-0, a wrong identity: a status
    key "prism-480 per 1,000th" never matched
    member "prism-0.48" and the blocked member
    submitted; seed/struct spelled that way
    duplicated seed-0.48/struct-0.48; a lane
    claimed twice as lane-480 per 1,000th; a
    falsified "margin > 0.48" retuned as "> 480
    per 1,000th" (fingerprint
    "margin>480per1000"); a grouped-ordinal twin
    split the tie streak; "phoenix-0.48" plus its
    twin took two blind seats (same for 480 per
    minus 1,000th = -0.48). Now a number plus
    (parts) per plus a thousands-grouped digit
    ordinal -- the same grouping the thousands
    pass folds standalone (1,000th = 1000):
    comma, underscore, apostrophe, or space
    groups of three, multi-group and a decimal
    tail included (per 1,000,000th, per
    1 000 000th, per 1,000.0th), any suffix,
    fail-closed -- divides exactly: 480 per
    1,000th = 0.48, 480 per 1,024th = 0.46875,
    480 per minus 1,000th = -0.48, 480 per
    -1,000th = -0.48, signed or unsigned, hyphen
    joining, a spelled or percent numerator too
    (four hundred eighty per 1,000th = 0.48,
    60% per 1,000th = 0.0006), chained per (480
    per 1,000th per pair = 0.24), and the
    quotient flows through the numeric passes
    (480 per 1,000th percent = 0.0048), carried
    to the per-count pass as the same sentinel
    exact value (stripped from caller text
    first, so a forged sentinel spells back
    piecewise and a literal per 1,000 stays
    piecewise). A signed plain digit divisor
    never claims only the head group of a
    space-grouped ordinal (per minus 1 000th is
    -1000, never -1 plus a remainder). Distinct
    values (0.48 vs 480 per 2,000th, > 0.48 vs
    > -0.48 in the fingerprint) stay distinct,
    and lookalikes stay piecewise: a bare per
    1,000th with no numerator, per 0,000th,
    malformed groups (per 1,00th, per 1,0000th,
    per 10,00th), plurals/lookalikes (per
    1,000ths, per 1,000thx), a literal per
    1,000, a hyphen/count/scale tail (per
    1,000th-rate, per 1,000th dozen, per
    1,000th thousand), a fraction/percent-sign
    tail (per 1,000th/2, per 1,000th%), a
    double sign, and a remainder after the
    divisor (per 1,000th and one = 0-48-and-1
    in canonical form). Residual: a
    digit-ordinal coefficient scale divisor
    (480 per 2nd hundred), a digit-coefficient
    denominator divisor (480 per 2 hundredth),
    a thousands-grouped coefficient (480 per
    1,000 hundred), a signed space-grouped plain
    divisor with no ordinal suffix (480 per
    minus 1 000), a fraction remainder (a dozen
    and a half -- 12.5 or 18, no one exact
    reading), a second count phrase as
    remainder, a digit fraction remainder, a
    thousands-grouped digit remainder, crossed
    P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex
    floats (0x1.8p1), exponents past 999, dotted
    version chains, the numeral reading of
    "mix" (1009), a bare scale word (hundred
    alone, hundred and first), oh-for-zero,
    ordinal plurals/adverbs (firsts, firstly),
    and Vai/runic homoglyphs still differ --
    noted, not claimed fixed.

    14:14 (Dec 19): per plus a thousands-grouped
    digit coefficient plus a scale/count word
    folds to its exact quotient. The residual
    named at 13:14/13:44: "480 per 1000 hundred"
    divided, but "480 per 1,000 hundred" and
    "480 per minus 1,000 hundred" folded
    piecewise to 480-per-1000-hundred /
    480-per-minus-1000-hundred (probe: all 18
    gate trials accepted; the ungrouped form
    was refused), a sign symbol dropped the
    grouped coefficient entirely -- "480 per
    -1,000 hundred" claimed the bare scale
    divisor 100 and folded to -4.8, a wrong
    duplicate, and "480 per +1,000 hundred" to
    4.8 -- and the space-grouped signed form
    claimed only its head group: "480 per
    minus 1 000 hundred" folded to 480-0, a
    wrong identity: a status key "prism-480
    per 1,000 hundred" never matched member
    "prism-0.0048" and the blocked member
    submitted; seed/struct spelled that way
    duplicated seed-0.0048/struct-0.0048; a
    lane claimed twice as lane-480 per 1,000
    hundred; a falsified "margin > 0.0048"
    retuned as "> 480 per 1,000 hundred"
    (fingerprint "margin>480per1000hundred");
    a grouped-coefficient twin split the tie
    streak; "phoenix-0.0048" plus its twin
    took two blind seats (same for 480 per
    minus 1,000 hundred = -0.0048 and 480 per
    -1,000 hundred = -0.0048). Now a number
    plus (parts) per plus a thousands-grouped
    digit coefficient -- the same grouping
    the thousands pass folds standalone
    (1,000 = 1000): comma, underscore,
    apostrophe, or space groups of three,
    multi-group and a decimal tail included
    (per 1,000,000 hundred, per 1 000 000
    hundred, per 1,000.0 hundred) -- plus a
    scale word, scale words composing by
    multiplying (per 1,000 hundred thousand,
    per 1,000 thousand hundred), or a count
    unit (per 1,000 dozen = 0.04, per 1,000
    pair = 0.24), divides exactly: 480 per
    1,000 hundred = 0.0048, 480 per 1,024
    hundred = 0.0046875, 480 per minus 1,000
    hundred = -0.0048, 480 per -1,000 hundred
    = -0.0048, signed or unsigned, hyphen
    joining, a spelled or percent numerator
    too (four hundred eighty per 1,000
    hundred = 0.0048, 60% per 1,000 hundred =
    0.000006), chained per (480 per 1,000
    hundred per pair = 0.0024), and the
    quotient flows through the numeric passes
    (480 per 1,000 hundred percent =
    0.000048), carried to the per-count pass
    as the same sentinel exact value
    (stripped from caller text first, so a
    forged sentinel spells back piecewise and
    a literal per 1,000 stays piecewise). A
    grouped coefficient after a sign symbol
    is never dropped by a later phrase branch
    (per -1,000 hundredth, per -1,000 half
    stay piecewise, never a wrong quotient),
    and a signed plain digit divisor never
    claims only the head group of a
    space-grouped coefficient (per minus
    1 000 hundred is -100000 as a divisor,
    never -1 plus a remainder). Distinct
    values (0.0048 vs 480 per 2,000 hundred,
    > 0.0048 vs > -0.0048 in the fingerprint)
    stay distinct, and lookalikes stay
    piecewise: a bare per 1,000 hundred with
    no numerator, per 0,000 hundred,
    malformed groups (per 1,00 hundred, per
    1,0000 hundred, per 10,00 hundred),
    plurals/denominators (per 1,000 hundreds,
    per 1,000 hundredth), a literal per
    1,000, a hyphen/count tail (per 1,000
    hundred-rate, per 1,000 hundred dozen), a
    fraction/percent-sign tail (per 1,000
    hundred/2, per 1,000 hundred%), a double
    sign, a standalone grouped coefficient
    (1,000 hundred alone), and a remainder
    after the divisor (per 1,000 hundred and
    one = 0-0048-and-1 in canonical form).
    Residual: a digit-ordinal coefficient
    scale divisor (480 per 2nd hundred), a
    digit-coefficient denominator divisor
    (480 per 2 hundredth), a grouped fraction
    coefficient (480 per 1,000/2 hundred), a
    signed space-grouped plain divisor with
    no scale/count word (480 per minus
    1 000), a fraction remainder (a dozen and
    a half -- 12.5 or 18, no one exact
    reading), a second count phrase as
    remainder, a digit fraction remainder, a
    thousands-grouped digit remainder, crossed
    P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex
    floats (0x1.8p1), exponents past 999,
    dotted version chains, the numeral
    reading of "mix" (1009), a bare scale
    word (hundred alone, hundred and first),
    oh-for-zero, ordinal plurals/adverbs
    (firsts, firstly), and Vai/runic
    homoglyphs still differ -- noted, not
    claimed fixed.

    14:44 (Dec 19): per plus an ordinal
    coefficient plus a scale/count word folds
    to its exact quotient. The residual named
    at 13:14/13:44/14:14: "480 per 2 hundred"
    divided, but "480 per 2nd hundred" and the
    spelled "480 per second hundred" folded
    piecewise to 480-per-200 (probe: all 24
    gate trials accepted), and a sign was
    dropped entirely -- "480 per -2nd hundred",
    "480 per minus second hundred", and "480
    per +2nd hundred" all folded to the same
    unsigned 480-per-200, a wrong identity: a
    status key "prism-480 per 2nd hundred"
    never matched member "prism-2.4" and the
    blocked member submitted; seed/struct
    spelled that way duplicated
    seed-2.4/struct-2.4; a lane claimed twice
    as lane-480 per 2nd hundred; a falsified
    "margin > 2.4" retuned as "> 480 per 2nd
    hundred" (fingerprint
    "margin>480per200"); an ordinal-coefficient
    twin split the tie streak; "phoenix-2.4"
    plus its twin took two blind seats (same
    for 480 per second hundred = 2.4, 480 per
    minus 2nd hundred = -2.4, and 480 per -2nd
    hundred = -2.4). Now a number plus (parts)
    per plus an ordinal coefficient -- a digit
    ordinal (plain, decimal, or thousands-
    grouped, any suffix fail-closed: per 2nd
    hundred, per 0.5th hundred, per 1,000th
    hundred) or a spelled ordinal phrase (per
    second hundred, per twenty-fourth hundred,
    per hundredth hundred, per one hundred and
    first hundred) -- plus a scale word, scale
    words composing by multiplying (per 2nd
    hundred thousand, per 2nd thousand
    hundred), or a count unit (per 2nd dozen =
    20, per second pair, per 2nd century),
    divides exactly: 480 per 2nd hundred =
    2.4, 480 per second hundred = 2.4, 480 per
    minus 2nd hundred = -2.4, 480 per -2nd
    hundred = -2.4, signed or unsigned, hyphen
    joining, a spelled or percent numerator
    too (four hundred eighty per 2nd hundred =
    2.4, 60% per 2nd hundred = 0.003), chained
    per (480 per 2nd hundred per pair = 1.2),
    and the quotient flows through the numeric
    passes (480 per 2nd hundred percent =
    0.024), carried to the per-count pass as
    the same sentinel exact value (stripped
    from caller text first, so a forged
    sentinel spells back piecewise and a
    literal per 200 stays piecewise). Distinct
    values (2.4 vs 480 per 3rd hundred, > 2.4
    vs > -2.4 in the fingerprint) stay
    distinct, and lookalikes stay piecewise: a
    bare per 2nd hundred with no numerator, per
    0th hundred, per zeroth hundred, plurals/
    denominators (per 2nd hundreds, per 2nd
    hundredth, per second hundredth), a
    literal per 200, a hyphen/count tail (per
    2nd hundred-rate, per 2nd hundred dozen),
    a fraction/percent-sign tail (per 2nd
    hundred/2, per 2nd hundred%), a double
    sign, a fraction ordinal coefficient (per
    1/2th hundred), and a remainder after the
    divisor (per 2nd hundred and one =
    2-4-and-1 in canonical form). Residual: a
    digit-coefficient denominator divisor (480
    per 2 hundredth), a grouped fraction
    coefficient (480 per 1,000/2 hundred), a
    signed space-grouped plain divisor with
    no scale/count word (480 per minus
    1 000), a fraction remainder (a dozen and
    a half -- 12.5 or 18, no one exact
    reading), a second count phrase as
    remainder, a digit fraction remainder, a
    thousands-grouped digit remainder, crossed
    P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex
    floats (0x1.8p1), exponents past 999,
    dotted version chains, the numeral reading
    of "mix" (1009), a bare scale word
    (hundred alone, hundred and first),
    oh-for-zero, ordinal plurals/adverbs
    (firsts, firstly), and Vai/runic
    homoglyphs still differ -- noted, not
    claimed fixed.

    15:14 (Dec 19): per plus a digit
    coefficient plus a denominator word folds
    to its exact quotient. The residual named
    at 13:14/13:44/14:14/14:44: the spelled
    "480 per two hundredths" divided, but
    "480 per 2 hundredth" folded piecewise to
    480-per-0-02 (probe: all 24 gate trials
    accepted), and a sign was dropped
    entirely -- "480 per -2 hundredth" and
    "480 per +2 hundredth" both folded to the
    same unsigned 480-per-0-02, a wrong
    identity: a status key "prism-480 per 2
    hundredth" never matched member
    "prism-24000" and the blocked member
    submitted; seed/struct spelled that way
    duplicated seed-24000/struct-24000; a lane
    claimed twice as lane-480 per 2
    hundredth; a falsified "margin > 24000"
    retuned as "> 480 per 2 hundredth"
    (fingerprint "margin>480per0.02"); a
    digit-coefficient twin split the tie
    streak; "phoenix-24000" plus its twin
    took two blind seats (same for 480 per 2
    hundredths = 24000, 480 per minus 2
    hundredth = -24000, and 480 per -2
    hundredth = -24000). Now a number plus
    (parts) per plus a digit coefficient --
    plain, decimal, thousands-grouped, a
    fraction, or mixed (per 2 hundredth, per
    0.5 hundredth, per 1,000 hundredth, per
    1/2 hundredth, per 1 1/2 hundredth) --
    plus a denominator word, compound
    included (per 2 twenty-first = 2/21, per
    2 half, per 3 quarters), divides exactly:
    480 per 2 hundredth = 24000, 480 per
    minus 2 hundredth = -24000, 480 per -2
    hundredth = -24000, signed or unsigned,
    hyphen joining, a spelled or percent
    numerator too (four hundred eighty per 2
    hundredth = 24000, 60% per 2 hundredth =
    30), chained per (480 per 2 hundredth
    per pair = 12000), and the quotient flows
    through the numeric passes (480 per 2
    hundredth percent = 240), carried to the
    per-count pass as the same sentinel exact
    value (stripped from caller text first,
    so a forged sentinel spells back
    piecewise and a literal per 0.02 stays
    piecewise). Distinct values (24000 vs 480
    per 3 hundredth, > 24000 vs > -24000 in
    the fingerprint) stay distinct, and
    lookalikes stay piecewise: a bare per 2
    hundredth with no numerator, per 0
    hundredth, per 1/0 hundredth, a
    first/second lookalike (per 2 first, per
    2 second), a literal per 0.02, a
    hyphen/count tail (per 2 hundredth-rate,
    per 2 hundredth dozen), a fraction/
    percent-sign tail (per 2 hundredth/2, per
    2 hundredth%), a double sign, a malformed
    group (per 1,00 hundredth), a count
    phrase after the denominator (per 2 half
    a dozen), and a remainder after the
    divisor (per 2 hundredth and one =
    24000-and-1 in canonical form). Residual:
    an ordinal-coefficient denominator
    divisor (480 per 2nd hundredth, 480 per
    second hundredth), a grouped fraction
    coefficient (480 per 1,000/2 hundred), a
    signed space-grouped plain divisor with
    no scale/count word (480 per minus
    1 000), a fraction remainder (a dozen and
    a half -- 12.5 or 18, no one exact
    reading), a second count phrase as
    remainder, a digit fraction remainder, a
    thousands-grouped digit remainder, crossed
    P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex
    floats (0x1.8p1), exponents past 999,
    dotted version chains, the numeral
    reading of "mix" (1009), a bare scale
    word (hundred alone, hundred and first),
    oh-for-zero, ordinal plurals/adverbs
    (firsts, firstly), and Vai/runic
    homoglyphs still differ -- noted, not
    claimed fixed.

    15:44 (Dec 19): per plus an ordinal
    coefficient plus a denominator word folds
    to its exact quotient. The residual named
    at 14:44/15:14: the digit form divided
    ("480 per 2 hundredth" = 24000) and the
    ordinal scale form divided ("480 per 2nd
    hundred" = 2.4), but "480 per 2nd
    hundredth" and the spelled "480 per second
    hundredth" folded piecewise to
    480-per-2100 (probe: all 24 gate trials
    accepted), and a sign was dropped
    entirely -- "480 per -2nd hundredth", "480
    per minus second hundredth", and "480 per
    +2nd hundredth" all folded to the same
    unsigned 480-per-2100, a wrong identity: a
    status key "prism-480 per 2nd hundredth"
    never matched member "prism-24000" and the
    blocked member submitted; seed/struct
    spelled that way duplicated
    seed-24000/struct-24000; a lane claimed
    twice as lane-480 per 2nd hundredth; a
    falsified "margin > 24000" retuned as
    "> 480 per 2nd hundredth" (fingerprint
    "margin>480per2100"); an ordinal-
    coefficient twin split the tie streak;
    "phoenix-24000" plus its twin took two
    blind seats (same for 480 per second
    hundredth = 24000, 480 per minus 2nd
    hundredth = -24000, and 480 per -2nd
    hundredth = -24000). Now a number plus
    (parts) per plus an ordinal coefficient --
    a digit ordinal (plain, decimal, or
    thousands-grouped, any suffix fail-closed:
    per 2nd hundredth, per 0.5th hundredth,
    per 1,000th hundredth) or a spelled
    ordinal phrase (per second hundredth, per
    twenty-fourth hundredth, per hundredth
    hundredth) -- plus a denominator word,
    compound included (per 2nd twenty-first =
    2/21, per 2nd half, per third quarters),
    divides exactly: 480 per 2nd hundredth =
    24000, 480 per second hundredth = 24000,
    480 per minus 2nd hundredth = -24000, 480
    per -2nd hundredth = -24000, signed or
    unsigned, hyphen joining, a spelled or
    percent numerator too (four hundred eighty
    per second hundredth = 24000, 60% per 2nd
    hundredth = 30), chained per (480 per 2nd
    hundredth per pair = 12000), and the
    quotient flows through the numeric passes
    (480 per 2nd hundredth percent = 240),
    carried to the per-count pass as the same
    sentinel exact value (stripped from caller
    text first, so a forged sentinel spells
    back piecewise and a literal per 0.02
    stays piecewise). Distinct values (24000
    vs 480 per 3rd hundredth, > 24000 vs
    > -24000 in the fingerprint) stay
    distinct, and lookalikes stay piecewise: a
    bare per 2nd hundredth with no numerator,
    per 0th hundredth, per zeroth hundredth,
    a first/second lookalike (per 2nd first,
    per second second), a literal per 0.02, a
    hyphen/count/scale tail (per 2nd
    hundredth-rate, per 2nd hundredth dozen,
    per 2nd hundredth thousand), a count
    phrase after the denominator (per 2nd half
    a dozen), a fraction/percent-sign tail
    (per 2nd hundredth/2, per 2nd
    hundredth%), a double sign, a malformed
    group (per 1,00th hundredth), a fraction
    ordinal coefficient (per 1/2th hundredth),
    and a remainder after the divisor (per
    2nd hundredth and one = 24000-and-1 in
    canonical form). Residual: a grouped
    fraction coefficient (480 per 1,000/2
    hundred), a signed space-grouped plain
    divisor with no scale/count word (480 per
    minus 1 000), a fraction remainder (a
    dozen and a half -- 12.5 or 18, no one
    exact reading), a second count phrase as
    remainder, a digit fraction remainder, a
    thousands-grouped digit remainder, crossed
    P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex
    floats (0x1.8p1), exponents past 999,
    dotted version chains, the numeral reading
    of "mix" (1009), a bare scale word
    (hundred alone, hundred and first),
    oh-for-zero, ordinal plurals/adverbs
    (firsts, firstly), and Vai/runic
    homoglyphs still differ -- noted, not
    claimed fixed.

    16:14 (Dec 19): per plus a grouped fraction
    coefficient folds to its exact quotient.
    The residual named at 14:14-15:44: the
    ungrouped form divided ("480 per 1000/2
    hundred" = 0.0096, "480 per 1000/2" =
    0.96), but "480 per 1,000/2 hundred"
    folded piecewise to 480-per-5 and "480 per
    1,000/2" to 480-per-500 (probe: all 24
    gate trials accepted), and a sign symbol
    minted a wrong identity -- "480 per
    -1,000/2 hundred" and "480 per +1,000/2
    hundred" both folded to seed-4-8: a status
    key "prism-480 per 1,000/2 hundred" never
    matched member "prism-0.0096" and the
    blocked member submitted; seed/struct
    spelled that way duplicated
    seed-0.0096/struct-0.0096; a lane claimed
    twice as lane-480 per 1,000/2 hundred; a
    falsified "margin > 0.0096" retuned as
    "> 480 per 1,000/2 hundred" (fingerprint
    "margin>480per5"); a grouped-fraction twin
    split the tie streak; "phoenix-0.0096" plus
    its twin took two blind seats (same for
    480 per 1,000/2 = 0.96, 480 per minus
    1,000/2 hundred = -0.0096, and 480 per
    -1,000/2 hundred = -0.0096). Now a number
    plus (parts) per plus a fraction whose
    numerator and/or denominator is
    thousands-grouped with a comma, underscore,
    or apostrophe (per 1,000/2 hundred, per
    1,000/2,000 hundred, per 1/1,000 hundred,
    per 1_000/2 dozen, per 1'000/2 hundredth)
    divides exactly, as a coefficient before a
    scale, count, or denominator word and as
    the plain fraction divisor, signed or
    unsigned, hyphen joining, a spelled or
    percent numerator too (four hundred eighty
    per 1,000/2 hundred = 0.0096, 60% per
    1,000/2 hundred = 0.000012), chained per
    (480 per 1,000/2 hundred per pair =
    0.0048), and the quotient flows through
    the numeric passes (480 per 1,000/2
    hundred percent = 0.000096), carried to
    the per-count pass as the same sentinel
    exact value (stripped from caller text
    first, so a forged sentinel spells back
    piecewise and a literal per 50000 stays
    piecewise). Distinct values (0.0096 vs 480
    per 1,000/3 hundred = 0.0144, > 0.0096 vs
    > -0.0096 in the fingerprint) stay
    distinct, and lookalikes stay piecewise or
    remainder-only exactly as the ungrouped
    form: a bare per 1,000/2 hundred with no
    numerator, a zero numerator or denominator
    (per 0,000/2 hundred, per 1,000/0
    hundred), a malformed group (per 1,00/2
    hundred, per 1,0000/2 hundred), a literal
    per 50000, a hyphen/count tail (per
    1,000/2 hundred-rate, per 1,000/2 hundred
    dozen), a fraction/percent-sign tail (per
    1,000/2 hundred/2, per 1,000/2 hundred%),
    a double sign, a count phrase after the
    denominator (per 1,000/2 half a dozen),
    and a remainder after the divisor (per
    1,000/2 hundred and one =
    0-0096-and-1 in canonical form).
    Residual: a space-grouped fraction
    coefficient (480 per 1 000/2 hundred --
    the mixed-number reading claims it first),
    a decimal fraction coefficient (480 per
    1000.0/2 hundred, 480 per 1,000.0/2
    hundred), a grouped mixed coefficient
    (480 per 1,000 1/2 hundred), a signed
    space-grouped plain divisor with no
    scale/count word (480 per minus 1 000), a
    fraction remainder (a dozen and a half --
    12.5 or 18, no one exact reading), a
    second count phrase as remainder, a digit
    fraction remainder, a thousands-grouped
    digit remainder, crossed P, squared
    second screen, squared CJK/katakana,
    prefix Arabic percent, hex floats
    (0x1.8p1), exponents past 999, dotted
    version chains, the numeral reading of
    "mix" (1009), a bare scale word (hundred
    alone, hundred and first), oh-for-zero,
    ordinal plurals/adverbs (firsts, firstly),
    and Vai/runic homoglyphs still differ --
    noted, not claimed fixed.

    16:44 (Dec 19): per plus a decimal fraction
    coefficient folds to its exact quotient.
    The residual named at 16:14: the plain
    decimal fraction divisor divided ("480 per
    1000.0/2" = 0.96) and the grouped integer
    coefficient divided ("480 per 1,000/2
    hundred" = 0.0096), but "480 per 1000.0/2
    hundred" and "480 per 1,000.0/2 hundred"
    folded piecewise to 480-per-5 and the
    grouped-decimal plain divisor "480 per
    1,000.0/2" to 480-per-500 (probe: all 24
    gate trials accepted), and a sign symbol
    minted a wrong identity -- "480 per
    -1000.0/2 hundred" and "480 per +1000.0/2
    hundred" both folded to seed-4-8: a status
    key "prism-480 per 1000.0/2 hundred" never
    matched member "prism-0.0096" and the
    blocked member submitted; seed/struct
    spelled that way duplicated
    seed-0.0096/struct-0.0096; a lane claimed
    twice; a falsified "margin > 0.0096"
    retuned as "> 480 per 1000.0/2 hundred"
    (fingerprint "margin>480per5"); a
    decimal-fraction twin split the tie streak;
    "phoenix-0.0096" plus its twin took two
    blind seats (same for 480 per 1,000.0/2 =
    0.96, 480 per minus 1000.0/2 hundred =
    -0.0096, and 480 per -1000.0/2 hundred =
    -0.0096). Now a number plus (parts) per
    plus a fraction whose numerator and/or
    denominator is decimal, grouped-decimal
    (comma, underscore, or apostrophe), or
    leading-dot (per 1000.0/2 hundred, per
    1000/2.0 hundred, per 1,000.0/2 hundred,
    per 1.5/2 hundred, per .5/0.001 hundred)
    divides exactly, as a coefficient before a
    scale, count, or denominator word and as
    the plain fraction divisor (480 per
    1000.0/2 hundred = 0.0096, 480 per
    1,000.0/2 = 0.96, 480 per minus 1000.0/2
    hundred = -0.0096), signed or unsigned,
    hyphen joining, a spelled or percent
    numerator too, chained per, and the
    quotient flows through the numeric passes
    (480 per 1000.0/2 hundred percent =
    0.000096), carried to the per-count pass
    as the same sentinel exact value (stripped
    from caller text first, so a forged
    sentinel spells back piecewise and a
    literal per 50000 stays piecewise).
    Distinct values (0.0096 vs 480 per
    1000.0/3 hundred = 0.0144, > 0.0096 vs
    > -0.0096 in the fingerprint) stay
    distinct, and lookalikes stay piecewise or
    remainder-only exactly as the integer
    form: a bare per 1000.0/2 hundred with no
    numerator, a zero numerator or denominator
    (per 0.0/2 hundred, per 1000.0/0 hundred,
    per 1000.0/0.0 hundred), a malformed group
    (per 1,00.0/2 hundred, per 1,0000.0/2
    hundred), a trailing dot (per 1000./2
    hundred), a literal per 50000, a
    hyphen/count tail (per 1000.0/2
    hundred-rate, per 1000.0/2 hundred dozen),
    a fraction/percent-sign tail (per
    1000.0/2 hundred/2, per 1000.0/2
    hundred%), a double sign, a count phrase
    after the denominator (per 1000.0/2 half a
    dozen), and a remainder after the divisor
    (per 1000.0/2 hundred and one =
    0-0096-and-1 in canonical form).
    Residual: a space-grouped fraction
    coefficient (480 per 1 000/2 hundred --
    the mixed-number reading claims it first),
    a grouped mixed coefficient (480 per
    1,000 1/2 hundred), a signed
    space-grouped or grouped plain divisor
    with no scale/count word (480 per minus
    1 000, 480 per minus 1,000), a fraction
    remainder, a second count phrase as
    remainder, a digit fraction remainder, a
    thousands-grouped digit remainder, crossed
    P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex
    floats (0x1.8p1), exponents past 999,
    dotted version chains, the numeral reading
    of "mix" (1009), a bare scale word, oh-
    for-zero, ordinal plurals/adverbs, and
    Vai/runic homoglyphs still differ -- noted,
    not claimed fixed.

    17:14 (Dec 19): per plus a space-grouped
    fraction coefficient folds to its exact
    quotient. The residual named at 16:44: the
    standalone spelling divided thousands-first
    ("1 000/2" = 500) and the comma-grouped
    coefficient divided ("480 per 1,000/2
    hundred" = 0.0096), but "480 per 1 000/2
    hundred" read as the mixed number 1 + 000/2
    and folded to 4.8, the plain divisor "480
    per 1 000/2" to 480, and a space-grouped
    denominator "480 per 2/1 000 hundred" to
    240-0 (probe: all 24 gate trials accepted),
    and the mixed reading minted a wrong
    identity -- "480 per 1 000/2 hundred", "480
    per 1 000/3 hundred", "480 per minus 1
    000/2 hundred", and "480 per +1 000/2
    hundred" all folded to seed-4-8, merging
    distinct and signed/unsigned spellings: a
    status key "prism-480 per 1 000/2 hundred"
    never matched member "prism-0.0096" and the
    blocked member submitted; seed/struct
    spelled that way duplicated
    seed-0.0096/struct-0.0096; a lane claimed
    twice; a falsified "margin > 0.0096"
    retuned as "> 480 per 1 000/2 hundred"
    (fingerprint "margin>4.8"); a space-grouped
    twin split the tie streak; "phoenix-0.0096"
    plus its twin took two blind seats (same
    for 480 per 1 000/2 = 0.96, 480 per minus
    1 000/2 hundred = -0.0096, and 480 per
    -1 000/2 hundred = -0.0096). Now a number
    plus (parts) per plus a fraction whose
    numerator and/or denominator is
    space-grouped (per 1 000/2 hundred, per
    2/1 000 hundred, per 1 000.0/2 hundred, per
    1 000 000/2 hundred) divides exactly, as a
    coefficient before a scale, count, or
    denominator word and as the plain fraction
    divisor (480 per 1 000/2 hundred = 0.0096,
    480 per 1 000/2 = 0.96, 480 per minus
    1 000/2 hundred = -0.0096), signed or
    unsigned, hyphen joining, a spelled or
    percent numerator too, chained per, and
    the quotient flows through the numeric
    passes (480 per 1 000/2 hundred percent =
    0.000096), carried to the per-count pass
    as the same sentinel exact value (stripped
    from caller text first, so a forged
    sentinel spells back piecewise and a
    literal per 50000 stays piecewise). The
    fraction alternative claims before the
    mixed-number one, thousands-first like the
    standalone pass, while an honest mixed
    coefficient whose fraction part is not a
    three-digit group (per 1 1/2 hundred =
    3.2, per 1 00/2 hundred = 4.8) still reads
    as mixed. Distinct values (0.0096 vs 480
    per 1 000/3 hundred = 0.0144, > 0.0096 vs
    > -0.0096 in the fingerprint) stay
    distinct, and lookalikes stay piecewise or
    remainder-only exactly as the comma form:
    a bare per 1 000/2 hundred with no
    numerator, a zero numerator or denominator
    (per 0 000/2 hundred, per 1 000/0 hundred,
    per 1 000/0 000 hundred), a literal per
    50000, a hyphen/count tail (per 1 000/2
    hundred-rate, per 1 000/2 hundred dozen),
    a fraction/percent-sign tail (per 1 000/2
    hundred/2, per 1 000/2 hundred%), a double
    sign, a count phrase after the denominator
    (per 1 000/2 half a dozen), and a remainder
    after the divisor (per 1 000/2 hundred and
    one = 0-0096-and-1 in canonical form).
    Residual: a grouped mixed coefficient (480
    per 1,000 1/2 hundred, 480 per 1 000 1/2
    hundred), a mixed coefficient with a
    space-grouped denominator (480 per 1 1/2
    000 hundred), a signed space-grouped or
    grouped plain divisor with no scale/count
    word (480 per minus 1 000, 480 per minus
    1,000), a fraction remainder, a second
    count phrase as remainder, a digit fraction
    remainder, a thousands-grouped digit
    remainder, crossed P, squared second
    screen, squared CJK/katakana, prefix Arabic
    percent, hex floats (0x1.8p1), exponents
    past 999, dotted version chains, the
    numeral reading of "mix" (1009), a bare
    scale word, oh-for-zero, ordinal
    plurals/adverbs, and Vai/runic homoglyphs
    still differ -- noted, not claimed fixed.

    17:44 (Dec 19): per plus a grouped mixed
    coefficient folds to its exact quotient.
    The residual named at 17:14: the standalone
    spelling folded ("1,000 1/2" = "1 000 1/2" =
    1000.5) and a plain mixed coefficient
    divided ("480 per 1 1/2 hundred" = 3.2),
    but "2001 per 1,000 1/2 thousand" and
    "2001 per 1 000 1/2 thousand" folded
    piecewise to 2001-per-1000-0005, the plain
    divisor "2001 per 1,000 1/2" to
    2001-per-1000-5, and a sign minted a wrong
    identity -- "2001 per -1,000 1/2 thousand"
    and "2001 per +1,000 1/2 thousand" both
    folded to seed-2-001, "2001 per minus
    1 000 1/2 thousand" to 2001-0-0005, and
    "2001 per minus 1 000 1/2" claimed the
    head group alone as a signed plain divisor
    (2001-0-5) (probe: all 30 gate trials
    accepted): a status key "prism-2001 per
    1,000 1/2 thousand" never matched member
    "prism-0.002" and the blocked member
    submitted; seed/struct spelled that way
    duplicated seed-0.002/struct-0.002; a lane
    claimed twice; a falsified "margin >
    0.002" retuned as "> 2001 per 1,000 1/2
    thousand" (fingerprint
    "margin>2001per1000.0005"); a grouped-mixed
    twin split the tie streak; "phoenix-0.002"
    plus its twin took two blind seats (same
    for 2001 per 1 000 1/2 thousand = 0.002,
    2001 per 1,000 1/2 = 2, 2001 per minus
    1,000 1/2 thousand = -0.002, and 2001 per
    -1,000 1/2 thousand = -0.002). Now a
    number plus (parts) per plus a mixed
    coefficient whose whole part is
    thousands-grouped (comma, space,
    underscore, or apostrophe: per 1,000 1/2
    thousand, per 1 000 1/2 thousand, per
    1_000 1/2 thousand, per 1'000 1/2
    thousand, per 1,000,000 1/2 thousand)
    divides exactly, as a coefficient before a
    scale, count, or denominator word (2001
    per 1,000 1/2 thousand = 0.002, 2001 per
    1,000 1/2 score = 0.1, 2001 per 1,000 1/2
    hundredth = 200, 2001 per 1,000 1/2 halves
    = 4) and as the plain mixed divisor (2001
    per 1,000 1/2 = 2, 2001 per 1 000 1/2 =
    2), signed or unsigned (2001 per minus
    1,000 1/2 thousand = -0.002, 2001 per
    -1 000 1/2 = -2), a spelled numerator too,
    chained per, and the quotient flows
    through the numeric passes (2001 per
    1,000 1/2 thousand percent = 0.00002),
    carried to the per-count pass as the same
    sentinel exact value (stripped from caller
    text first, so a forged sentinel spells
    back piecewise and a literal per 1000500
    stays piecewise); the signed plain branch
    no longer claims the head group of a
    space-grouped mixed form. Distinct values
    (0.002 vs 2001 per 1,000 1/3 thousand,
    > 0.002 vs > -0.002 in the fingerprint)
    stay distinct, and lookalikes stay
    piecewise or remainder-only exactly as
    the plain mixed form: a bare per 1,000
    1/2 thousand with no numerator, a zero
    denominator (per 1,000 1/0 thousand), a
    malformed group (per 1,00 1/2 thousand,
    per 1 00 1/2 thousand, per 1,0000 1/2
    thousand), a decimal whole part (per
    1,000.0 1/2 thousand -- not a mixed
    number), a hyphen-joined mixed form (per
    1,000-1/2 thousand, subtraction-shaped), a
    plural/hyphen/count tail (per 1,000 1/2
    thousands, per 1,000 1/2 thousand-rate,
    per 1,000 1/2 thousand dozen), a
    fraction/percent-sign tail (per 1,000 1/2
    thousand/2, per 1,000 1/2 thousand%), a
    double sign, and a remainder after the
    divisor (per 1,000 1/2 thousand and one
    = 0-002-and-1 in canonical form).
    Residual: a mixed coefficient with a
    space-grouped denominator (480 per 1 1/2
    000 hundred) or a grouped denominator
    (2001 per 1,000 1/2,000), a signed
    space-grouped or grouped plain divisor
    with no scale/count word (480 per minus
    1 000, 480 per minus 1,000), a fraction
    remainder, a second count phrase as
    remainder, a digit fraction remainder, a
    thousands-grouped digit remainder,
    crossed P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex
    floats (0x1.8p1), exponents past 999,
    dotted version chains, the numeral
    reading of "mix" (1009), a bare scale
    word, oh-for-zero, ordinal
    plurals/adverbs, and Vai/runic homoglyphs
    still differ -- noted, not claimed fixed.

    18:14 (Dec 19): per plus a signed
    thousands-grouped plain divisor folds to
    its exact quotient. The residual named at
    17:44: the signed ungrouped plain divisor
    divided ("480 per minus 1000" = -0.48) and
    a grouped coefficient divided ("480 per
    minus 1,000 thousand" = -0.00048), but
    "480 per minus 1,000" folded piecewise to
    480-per-minus-1000, "480 per minus 1 000"
    claimed the head group alone and folded
    to 480-0, and a sign symbol was dropped
    ("480 per -1,000" to 480-per-1000, "480
    per +1 000" to 480-0) (probe: all 30 gate
    trials accepted): a status key
    "prism-480 per minus 1,000" never matched
    member "prism--0.48" and the blocked
    member submitted; seed/struct spelled
    that way duplicated seed--0.48/
    struct--0.48; a lane claimed twice; a
    falsified "margin > -0.48" retuned as
    "> 480 per minus 1,000" (fingerprint
    "margin>480perminus1000"); a grouped twin
    split the tie streak; "phoenix--0.48"
    plus its twin took two blind seats (same
    for 480 per minus 1 000 = -0.48, 480 per
    -1,000 = -0.48, 480 per plus 1,000 =
    0.48, and 480 per +1 000 = 0.48). Now a
    number plus (parts) per plus a signed
    plain divisor whose digits are
    thousands-grouped (comma, space,
    underscore, or apostrophe: per minus
    1,000, per minus 1 000, per minus 1_000,
    per plus 1'000, per minus 1,000,000, a
    grouped decimal too: per minus 1,000.0)
    divides exactly (480 per minus 1,000 =
    -0.48, 480 per plus 1 000 = 0.48), a
    spelled numerator too, chained per, and
    the quotient flows through the numeric
    passes (480 per minus 1,000 percent =
    -0.0048), carried to the per-count pass
    as the same sentinel exact value
    (stripped from caller text first, so a
    forged sentinel spells back piecewise);
    an unsigned plain divisor (480 per 1,000,
    like 480 per 1000) stays piecewise by
    design. Distinct values (480 per minus
    2,000 = -0.24, > -0.48 vs > 0.48 in the
    fingerprint) stay distinct, and
    lookalikes stay piecewise or
    remainder-only exactly as the ungrouped
    form: a bare per minus 1,000 with no
    numerator, a zero divisor (per minus
    0,000), a malformed group (per minus
    1,00, per minus 1 00, per minus 1,0000,
    per minus 1 0000), a scale lookalike tail
    (per minus 1,000 thousand-rate, per
    minus 1 000 thousand-rate), a plural/
    count/fraction/percent-sign tail (per
    minus 1,000 thousands, per minus 1,000
    dozen, per minus 1,000/2, per minus
    1,000%), a double sign, and a remainder
    after the divisor (per minus 1,000 and
    one = 0-48-and-1 in canonical form).
    Residual: a mixed coefficient with a
    space-grouped denominator (480 per 1 1/2
    000 hundred) or a grouped denominator
    (2001 per 1,000 1/2,000), a fraction
    remainder, a second count phrase as
    remainder, a digit fraction remainder, a
    thousands-grouped digit remainder,
    crossed P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex
    floats (0x1.8p1), exponents past 999,
    dotted version chains, the numeral
    reading of "mix" (1009), a bare scale
    word, oh-for-zero, ordinal
    plurals/adverbs, and Vai/runic homoglyphs
    still differ -- noted, not claimed fixed.

    18:44 (Dec 19): per plus a mixed
    coefficient with a thousands-grouped
    fraction numerator and/or denominator
    folds to its exact quotient. The residual
    named at 18:14: the standalone spelling
    folded ("1 1/2 000" = 1.0005, "1,000
    1/2,000" = 1000.0005) and a decimal
    coefficient divided ("480 per 1.0005
    hundred" = 4.7976011994003), but "480 per
    1 1/2 000 hundred" claimed the plain mixed
    part alone and folded to 320-0, "480 per
    1 1/2,000 hundred" folded piecewise to
    480-per-1-0005-hundred, "480 per
    1 1,000/2,000 hundred" to
    480-per-1-5-hundred, and a sign minted a
    wrong identity -- "480 per minus 1 1/2 000
    hundred", "480 per plus 1 1/2 000 hundred",
    and the unsigned form all folded to
    seed-320-0, merging signed and unsigned
    spellings, and "480 per -1 1/2,000 hundred"
    dropped its sign to seed-4-8 (probe: all
    30 gate trials accepted): a status key
    "prism-480 per 1 1/2 000 hundred" never
    matched member "prism-4.7976011994003" and
    the blocked member submitted; seed/struct
    spelled that way duplicated
    seed-4.7976011994003/struct-4.7976011994003;
    a lane claimed twice; a falsified "margin
    > 4.7976011994003" retuned as "> 480 per
    1 1/2 000 hundred" (fingerprint
    "margin>3200"); a grouped-denominator twin
    split the tie streak; "phoenix-4.7976..."
    plus its twin took two blind seats (same
    for 480 per 1 1/2,000 hundred =
    4.7976011994003, 480 per minus 1 1/2 000
    hundred = -4.7976011994003, 480 per
    1 1,000/2,000 hundred = 3.2, and 480 per
    minus 1 1,000/2,000 = -320). Now a number
    plus (parts) per plus a mixed coefficient
    whose fraction numerator and/or
    denominator is thousands-grouped (comma,
    space, underscore, or apostrophe: per
    1 1/2 000 hundred, per 1 1/2,000 hundred,
    per 1 1,000/2,000 hundred, per 1 1 000/2 000
    hundred) divides exactly, as a coefficient
    before a scale, count, or denominator word
    (480 per 1 1/2 000 hundred =
    4.7976011994003, 480 per 1 1/2 000 dozen,
    480 per 1 1/2 000 hundredth) and as the
    plain mixed divisor (2001 per 1,000
    1/2,000 = 2.0009989995005, 480 per
    1 1,000/2,000 = 320), signed or unsigned
    (480 per minus 1 1/2 000 hundred =
    -4.7976011994003, 480 per -1 1 000/2 000 =
    -320), a spelled numerator too, and the
    quotient flows through the numeric passes
    (480 per 1 1/2 000 hundred percent =
    0.047976011994003), carried to the
    per-count pass as the same sentinel exact
    value (stripped from caller text first, so
    a forged sentinel spells back piecewise);
    the signed plain branch no longer claims
    the head of a grouped-numerator mixed
    form. Distinct values (480 per 1 1/3 000
    hundred, > 4.7976011994003 vs >
    -4.7976011994003 in the fingerprint) stay
    distinct, and lookalikes stay piecewise or
    remainder-only exactly as the plain mixed
    form: a bare per 1 1/2 000 hundred with no
    numerator, a zero denominator (per
    1 1/0,000 hundred), a malformed group (per
    1 1/2,00 hundred, per 1 1/2 00 hundred, per
    1 1/2,0000 hundred), a hyphen/plural/count/
    fraction/percent-sign tail (per 1 1/2 000
    hundred-rate, per 1 1/2 000 hundreds, per
    1 1/2 000 hundred dozen, per 1 1/2 000
    hundred/2, per 1 1/2 000 hundred%), a
    double sign, and a remainder after the
    divisor (per 1 1/2 000 hundred and one =
    4-7976011994003-and-1 in canonical form).
    Residual: a fraction remainder (a dozen
    and a half -- 12.5 or 18, no one exact
    reading), a second count phrase as
    remainder (four score and seven dozen), a
    digit fraction remainder, a
    thousands-grouped digit remainder, crossed
    P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex
    floats (0x1.8p1), exponents past 999,
    dotted version chains, the numeral reading
    of "mix" (1009), a bare scale word, oh-
    for-zero, ordinal plurals/adverbs, and
    Vai/runic homoglyphs still differ -- noted,
    not claimed fixed.

    19:14 (Dec 19): a second count phrase as
    remainder folds to its exact sum. The
    fraction remainder named first (a dozen
    and a half) has no one exact reading
    (12.5 or 18), so it stays piecewise; the
    next residual is genuine: both phrases
    folded alone (four score = 80, seven
    dozen = 84, a dozen = 12, 7 dozen = 84,
    half a dozen = 6) and a cardinal
    remainder added (four score and seven =
    87), but "four score and seven dozen"
    folded piecewise to 80-and-84, "four
    score and a dozen" to 80-and-12, and a
    sign was dropped (minus/plus four score
    and seven dozen both to 80-and-84)
    (probe: all 30 gate trials accepted): a
    status key "prism-four score and seven
    dozen" never matched member "prism-164"
    and the blocked member submitted;
    seed/struct spelled that way duplicated
    seed-164/struct-164; a lane claimed
    twice; a falsified "margin > 164"
    retuned as "> four score and seven
    dozen" (fingerprint "margin>80and84"); a
    second-count twin split the tie streak;
    "phoenix-164" plus its twin took two
    blind seats (same for four score and a
    dozen = 92, four score and 7 dozen =
    164, minus four score and seven dozen =
    -164, and four score and half a dozen =
    86). Now a count phrase plus "and" plus
    a second count phrase adds exactly
    (four score and seven dozen = 164, two
    dozen and six dozen = 96, four score
    and seven dozen dozen = 1088, four
    score and seven dozen and one = 165),
    the second phrase being any count
    phrase the standalone pass claims
    (bare/a-an unit, spelled/fraction/mixed
    coefficient, composing units, its own
    trailing remainder) or a digit
    coefficient before a unit (7 dozen,
    1.5 dozen, 1/2 dozen, 1 1/2 dozen, 1
    and a half dozen), signed through a
    sign on the whole head phrase, and the
    sum flows through the numeric passes
    (four score and seven dozen percent =
    1.64, four score and seven dozen per
    pair = 82). Distinct values (four score
    and eight dozen, > 164 vs > -164 in the
    fingerprint) stay distinct, and
    lookalikes stay piecewise: a comma list
    (four score, and seven dozen), a
    plural/lookalike/hyphen tail (seven
    dozens, seven dozenish, seven
    dozen-rate), a fraction remainder (a
    dozen and a half, seven dozen and a
    half), a sign inside the remainder, a
    double sign, a bare per, a grouped
    digit coefficient (and 1,000 dozen), and
    a scale/denominator tail the second
    phrase did not consume (seven dozen
    hundred). Residual: a fraction
    remainder (a dozen and a half -- 12.5
    or 18, no one exact reading), a digit
    fraction remainder (four score and
    7/2), a thousands-grouped digit
    remainder (a dozen and 1,000), crossed
    P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex
    floats (0x1.8p1), exponents past 999,
    dotted version chains, the numeral
    reading of "mix" (1009), a bare scale
    word, oh-for-zero, ordinal
    plurals/adverbs, and Vai/runic
    homoglyphs still differ -- noted, not
    claimed fixed.

    19:44 (Dec 19): a digit fraction
    remainder folds to its exact sum. The
    fraction remainder named first (a dozen
    and a half) still has no one exact
    reading (12.5 or 18), so it stays
    piecewise; the next residual is genuine:
    7/2 folded alone to 3.5, a digit
    remainder added (four score and 7 = 87),
    a decimal remainder added (four score
    and 7.5 = 87.5), and 1/2 dozen folded as
    a coefficient (four score and 1/2 dozen
    = 86), but "four score and 7/2" folded
    piecewise to 80-and-3-5, "a dozen and
    7/2" to 12-and-3-5, and a sign was
    dropped (minus/plus four score and 7/2
    both to 80-and-3-5) (probe: all 30 gate
    trials accepted): a status key
    "prism-four score and 7/2" never matched
    member "prism-83.5" and the blocked
    member submitted; seed/struct spelled
    that way duplicated seed-83.5/
    struct-83.5; a lane claimed twice; a
    falsified "margin > 83.5" retuned as
    "> four score and 7/2" (fingerprint
    "margin>80and3.5"); a digit-fraction
    twin split the tie streak; "phoenix-
    83.5" plus its twin took two blind seats
    (same for a dozen and 7/2 = 15.5, two
    dozen and 3/2 = 25.5, minus four score
    and 7/2 = -83.5, and four score and 1/2
    = 80.5). Now a count phrase plus "and"
    plus a tight digit fraction adds exactly
    (four score and 7/2 = 83.5, a dozen and
    7/2 = 15.5, four score and 10/4 = 82.5),
    signed through a sign on the whole head
    phrase, and the sum flows through the
    numeric passes (four score and 7/2
    percent = 0.835, four score and 7/2 per
    pair = 41.75). Distinct values (four
    score and 9/2, > 83.5 vs > -83.5 in the
    fingerprint) stay distinct, and
    lookalikes stay piecewise: a comma list
    (four score, and 7/2), a space before
    the slash (four score and 7 /2 = 43.5,
    the division reading), an ordinal/plural
    tail (7/2th, 7/2s), a zero denominator
    (7/0), a second slash (7/2/2), a decimal
    numerator or denominator (7.5/2, 7/2.5),
    a sign inside the remainder, a double
    sign, a bare per, and a scale/
    denominator/point tail the fraction did
    not consume (7/2 hundred, 7/2 quarters,
    7/2 point five); a count unit after the
    fraction stays the digit-coefficient
    second count phrase (four score and 7/2
    dozen = 122). Residual: a fraction
    remainder (a dozen and a half -- 12.5
    or 18, no one exact reading), a
    thousands-grouped digit remainder (a
    dozen and 1,000), crossed P, squared
    second screen, squared CJK/katakana,
    prefix Arabic percent, hex floats
    (0x1.8p1), exponents past 999, dotted
    version chains, the numeral reading of
    "mix" (1009), a bare scale word,
    oh-for-zero, ordinal plurals/adverbs,
    and Vai/runic homoglyphs still differ
    -- noted, not claimed fixed.

    20:14 (Dec 19): a tight thousands-
    grouped digit remainder folds to its
    exact sum. 1,000 folded alone to 1000
    (comma, underscore, space, apostrophe),
    a plain digit remainder added (a dozen
    and 1000 = 1012), and a decimal
    remainder added (four score and 1007.5
    = 1087.5), but "a dozen and 1,000"
    folded piecewise to 12-and-1000, "four
    score and 1,000" to 80-and-1000, and a
    sign was dropped (minus/plus a dozen
    and 1,000 both to 12-and-1000) (probe:
    all 30 gate trials accepted): a status
    key "prism-a dozen and 1,000" never
    matched member "prism-1012" and the
    blocked member submitted; seed/struct
    spelled that way duplicated seed-1012/
    struct-1012; a lane claimed twice; a
    falsified "margin > 1012" retuned as
    "> a dozen and 1,000" (fingerprint
    "margin>12and1000"); a grouped twin
    split the tie streak; "phoenix-1012"
    plus its twin took two blind seats
    (same for four score and 1,000 = 1080,
    two dozen and 1,000 = 1024, minus a
    dozen and 1,000 = -1012, and a dozen
    and 1,000.5 = 1012.5). Now a count
    phrase plus "and" plus a tight
    thousands-grouped digit number (comma,
    underscore, or apostrophe groups, mixed
    separators, optional decimal tail) adds
    exactly (a dozen and 1,000 = 1012, four
    score and 1,000 = 1080, a dozen and
    12,345 = 12357, a dozen and 1,000 and
    a half = 1012.5), signed through a sign
    on the whole head phrase, and the sum
    flows through the numeric passes (a
    dozen and 1,000 percent = 10.12, a
    dozen and 1,000 per pair = 506).
    Distinct values (a dozen and 2,000,
    > 1012 vs > -1012 in the fingerprint)
    stay distinct, and lookalikes stay
    piecewise: a comma list (a dozen, and
    1,000), malformed groups (1,00,
    1,0000), a curly apostrophe, an
    ordinal/plural tail (1,000th, 1,000s),
    a slash or dotted tail (1,000/2,
    1,000.5.5), a sign inside the
    remainder, a double sign, a bare per,
    and a scale/denominator/point tail the
    remainder did not consume (1,000
    hundred, 1,000 quarters, 1,000 point
    five); a count unit after the grouped
    digits stays a grouped digit
    coefficient (a dozen and 1,000 dozen =
    12-and-1000-12, which does not fold
    standalone either). Residual: a
    fraction remainder (a dozen and a half
    -- 12.5 or 18, no one exact reading),
    a space-grouped digit remainder (a
    dozen and 1 000 keeps the grouping-of-
    the-sum reading, 13000), a grouped
    digit coefficient (and 1,000 dozen),
    crossed P, squared second screen,
    squared CJK/katakana, prefix Arabic
    percent, hex floats (0x1.8p1),
    exponents past 999, dotted version
    chains, the numeral reading of "mix"
    (1009), a bare scale word, oh-for-zero,
    ordinal plurals/adverbs, and Vai/runic
    homoglyphs still differ -- noted, not
    claimed fixed.

    20:44 (Dec 19): a space-grouped digit
    remainder folds to its exact sum. 1 000
    folded alone to 1000, a plain digit
    remainder added (a dozen and 1000 =
    1012), and the tight grouped remainder
    added (a dozen and 1,000 = 1012), but
    "a dozen and 1 000" folded to 13000,
    "four score and 1 000" to 81000, and
    "minus a dozen and 1 000" to -13000 in
    the fingerprint: the plain remainder
    claimed only the head group (a dozen
    and 1 = 13) and the later space-
    grouping pass grouped that sum (13 000
    = 13000) (probe: all 30 gate trials
    accepted): a status key "prism-a dozen
    and 1 000" never matched member
    "prism-1012" and the blocked member
    submitted; seed/struct spelled that
    way duplicated seed-1012/struct-1012;
    a lane claimed twice; a falsified
    "margin > 1012" retuned as "> a dozen
    and 1 000" (fingerprint "margin>13000");
    a space-grouped twin split the tie
    streak; "phoenix-1012" plus its twin
    took two blind seats (same for four
    score and 1 000 = 1080, two dozen and
    1 000 = 1024, minus a dozen and 1 000
    = -1012, and a dozen and 1 000.5 =
    1012.5). Now the digit-remainder branch
    claims the whole grouped form, space
    groups included (mixed separators,
    optional decimal tail), so a count
    phrase plus "and" plus a space-grouped
    digit number adds exactly (a dozen and
    1 000 = 1012, four score and 1 000 =
    1080, a dozen and 12 345 = 12357, a
    dozen and 1 000 and a half = 1012.5),
    signed through a sign on the whole
    head phrase, and the sum flows through
    the numeric passes (a dozen and 1 000
    percent = 10.12, a dozen and 1 000 per
    pair = 506); a standalone space group
    still folds as itself (13 000 = 13000).
    Distinct values (a dozen and 2 000 =
    2012, > 1012 vs > -1012 in the
    fingerprint) stay distinct, and
    lookalikes stay piecewise: a comma
    list (a dozen, and 1 000), malformed
    groups (1 00, 1 0000, a double space,
    1000 000), an ordinal/plural tail
    (1 000th, 1 000s), a slash or dotted
    tail (1 000/2, 1 000.5.5), a sign
    inside the remainder, a double sign,
    a bare per, and a scale/denominator/
    point tail the remainder did not
    consume (1 000 hundred, 1 000
    quarters, 1 000 point five); a count
    unit after the grouped digits stays a
    grouped digit coefficient (a dozen and
    1 000 dozen = 12-and-1-0, which does
    not fold standalone either). Residual:
    a fraction remainder (a dozen and a
    half -- 12.5 or 18, no one exact
    reading), a grouped digit coefficient
    (and 1,000 dozen / and 1 000 dozen),
    crossed P, squared second screen,
    squared CJK/katakana, prefix Arabic
    percent, hex floats (0x1.8p1),
    exponents past 999, dotted version
    chains, the numeral reading of "mix"
    (1009), a bare scale word, oh-for-zero,
    ordinal plurals/adverbs, and Vai/runic
    homoglyphs still differ -- noted, not
    claimed fixed.

    21:14 (Dec 19): a grouped digit coefficient
    before a count unit folds to its exact
    product. 1000 dozen folded to 12000, a plain
    digit coefficient remainder added (a dozen
    and 1000 dozen = 12012), and the grouped
    remainder added (a dozen and 1,000 = 1012),
    but "1,000 dozen" folded piecewise to
    1000-12, "1 000 dozen" to 1-0, and "a dozen
    and 1,000 dozen" to 12-and-1000-12 (probe:
    all 30 gate trials accepted): a status key
    "prism-1,000 dozen" never matched member
    "prism-12000" and the blocked member
    submitted; seed/struct spelled that way
    duplicated seed-12000/struct-12000; a lane
    claimed twice; a falsified "margin > 12000"
    retuned as "> 1,000 dozen" (fingerprint
    "margin>100012"); a grouped-coefficient twin
    split the tie streak; "phoenix-12000" plus
    its twin took two blind seats (same for
    1 000 dozen = 12000, a dozen and 1,000
    dozen = 12012, four score and 1 000 dozen
    = 12080, and 1,000.5 dozen = 12006). Now
    the digit-coefficient branches claim the
    whole grouped form (comma, underscore,
    apostrophe, or space groups, mixed
    separators, optional decimal tail),
    standalone and as a second count phrase,
    composing units and a trailing remainder
    included (1,000 dozen dozen = 144000,
    1,000 dozen and one = 12001), signed
    through a sign on the whole head phrase
    (minus a dozen and 1,000 dozen = -12012),
    and the product flows through the numeric
    passes (1,000 dozen percent = 120, 1,000
    dozen per pair = 6000); a grouped digit
    numerator / mixed whole part folds whole
    too (1,000 quarters = 250, 1,000 and a half
    dozen = 12006). Distinct values (2,000
    dozen = 24000, > 12012 vs > -12012 in the
    fingerprint) stay distinct, and lookalikes
    stay piecewise: malformed groups (1,00,
    1,0000, 1 00, a double space, 1000 000),
    plural/joined units (1,000 dozens,
    1,000 dozenx), a dotted tail (1,000.5.5
    dozen), a double sign, a bare per, a
    denominator/point tail (1,000 dozen
    quarters, 1,000 dozen point five), a comma
    list, and a sign inside the remainder.
    Residual: a fraction remainder (a dozen and
    a half -- 12.5 or 18, no one exact
    reading), a grouped digit scale coefficient
    (1,000 thousand), crossed P, squared second
    screen, squared CJK/katakana, prefix Arabic
    percent, hex floats (0x1.8p1), exponents
    past 999, dotted version chains, the
    numeral reading of "mix" (1009), a bare
    scale word, oh-for-zero, ordinal
    plurals/adverbs, and Vai/runic homoglyphs
    still differ -- noted, not claimed fixed.

    21:44 (Dec 19): a grouped digit scale
    coefficient folds to its exact product.
    1000 thousand folded to 1000000, but
    "1,000 thousand" folded piecewise to
    1000-thousand, "1 000 thousand" to 1-0, and
    "1,000.5 thousand" to 1000-5-thousand
    (probe: all 30 gate trials accepted): a
    status key "prism-1,000 thousand" never
    matched member "prism-1000000" and the
    blocked member submitted; seed/struct
    spelled that way duplicated
    seed-1000000/struct-1000000; a lane claimed
    twice; a falsified "margin > 1000000"
    retuned as "> 1,000 thousand" (fingerprint
    "margin>1000thousand"); a grouped-scale
    twin split the tie streak; "phoenix-1000000"
    plus its twin took two blind seats (same
    for 1 000 thousand = 1000000, 1,000.5
    thousand = 1000500, 12,345 thousand =
    12345000, and 1,000 million = 1000000000).
    Now a grouped digit-scale pass (comma,
    underscore, apostrophe, or space groups,
    mixed separators, optional decimal tail)
    claims the whole coefficient after number
    words and before ordinal suffixes -- so a
    space group never joins synthetic digit
    tokens ordinal stripping leaves adjacent
    (2nd hundredth thousand stays
    480-per-2-100000) and a count phrase keeps
    the plain spelling's reading (a dozen and
    1,000 thousand = 12-and-1000000) -- and a
    composing second scale word folds through
    the plain pass (1,000 hundred thousand =
    100000000, 1,000 thousand thousand =
    1000000000); the product flows through the
    numeric passes (1,000 thousand percent =
    10000, 1,000 thousand per pair = 500000,
    1/1,000 thousand = 0.000001). Distinct
    values (2,000 thousand = 2000000,
    > 1000000 vs > -1000000 in the fingerprint)
    stay distinct, and lookalikes stay
    piecewise: malformed groups (1,00, 1,0000,
    1 00, a double space, 1000 000), a grouped
    ordinal coefficient (1,000th thousand),
    plural/joined units (1,000 thousands,
    1,000 thousandx), a dotted tail (1,000.5.5
    thousand), a double sign, a bare per, a
    denominator/point tail (1,000 thousand
    quarters, 1,000 thousand point five), and
    a sign inside the remainder. Residual: a
    fraction remainder (a dozen and a half --
    12.5 or 18, no one exact reading), crossed
    P, squared second screen, squared
    CJK/katakana, prefix Arabic percent, hex
    floats (0x1.8p1), exponents past 999,
    dotted version chains, the numeral reading
    of "mix" (1009), a bare scale word,
    oh-for-zero, ordinal plurals/adverbs, and
    Vai/runic homoglyphs still differ -- noted,
    not claimed fixed.

    22:14 (Dec 19): hex-float spellings fold to
    their exact value. 0x10 folded to 16, but
    "0x1.8p1" folded piecewise to 0x1-8p1,
    "0x1p4" to 1p4, "0x.8p1" to 0x0-8p1, and
    "0x1.8p-1" to 0x1-8p-1 (probe: all 30 gate
    trials accepted): a status key
    "prism-0x1.8p1" never matched member
    "prism-3" and the blocked member submitted;
    seed/struct spelled that way duplicated
    seed-3/struct-3; a lane claimed twice; a
    falsified "margin > 3" retuned as
    "> 0x1.8p1" (fingerprint "margin>0x1.8p1");
    a hex-float twin split the tie streak;
    "phoenix-3" plus its twin took two blind
    seats (same for 0x1p4 = 16, 0x.8p1 = 1,
    0x1.8p-1 = 0.75, and 0x1p10 = 1024). Now a
    hex-float pass (0x, hex mantissa with
    optional point, p, signed decimal binary
    exponent) runs before number words, so the
    exact value flows through every later pass
    like its plain spelling (0x1.8p1 dozen = 36,
    0x1.8p1 thousand = 3000, 0x1.8p1 percent =
    0.03, 0x1.8p1/2 = 1.5, a dozen and
    0x1.8p1 = 15, like a dozen and 3). The p
    exponent is
    required: a bare dotted hex form (0x10.5,
    0x1.8) stays a dotted chain. Distinct
    values (0x1.8p2 = 6, > 3 vs > -3 in the
    fingerprint) stay distinct, and lookalikes
    stay piecewise: no exponent digits
    (0x1.8p), a dotted tail (0x1.8p1.5),
    joined letters (0x1.8p1x, 0x1.8p1th,
    0x1.8pp1, 0x1.8p1e3), no mantissa digits
    (0x.p1), a double sign, a bare per, and
    exponents past 999 / mantissas past 999
    digits (the radix/scientific caps). Residual:
    a fraction remainder (a dozen and a half --
    12.5 or 18, no one exact reading), crossed
    P, squared second screen, squared
    CJK/katakana, prefix Arabic percent,
    exponents past 999, dotted version chains,
    the numeral reading of "mix" (1009), a bare
    scale word, oh-for-zero, ordinal
    plurals/adverbs, and Vai/runic homoglyphs
    still differ -- noted, not claimed fixed.

    22:44 (Dec 19): prefix Arabic percent
    spellings fold to their exact value. The
    Arabic percent sign stands before its
    number, but the prefix spelling dropped the
    sign and kept the number (the sign then 3
    folded to 3, not 0.03; the Arabic-Indic per
    mille sign then 500 to 500, not 0.5; the per
    ten thousand sign then 5000 to 5000), while
    the suffix spelling folded since 00:14
    (probe: all 30 gate trials accepted): a
    status key with the prefix spelling never
    matched the plain member and the blocked
    member submitted; seed/struct spelled that
    way duplicated the plain basin; a lane
    claimed twice; a falsified "margin > 0.03"
    retuned with the prefix spelling
    (fingerprint "margin>3"); a prefix twin
    split the tie streak; the plain member plus
    its twin took two blind seats (same for the
    word form "three" after the sign, the per
    mille and per ten thousand signs, and "a
    dozen" after the sign). Now a prefix pass
    claims the sign plus the whole following
    numeric token (mixed/fraction, scientific,
    radix, thousands-grouped, or plain, optional
    ordinal suffix and leading sign) and divides
    by 100/1000/10000, running before number
    words so digit forms flow through count
    phrases and digit scale like their plain
    value, and again after so word forms claim
    the digits the words pass leaves. Distinct
    values stay distinct, and lookalikes stay
    piecewise: an ASCII % or permille sign
    before a number, joined letters, a dotted
    tail, a malformed group, a slash chain, a
    zero denominator, a double sign, a sign in
    suffix position between digits, exponents
    past 999, a bare scale word after the sign,
    and a bare per. Residual: a fraction
    remainder (a dozen and a half -- 12.5 or
    18, no one exact reading), crossed P,
    squared second screen, squared
    CJK/katakana, ASCII prefix percent/permille,
    exponents past 999, dotted version chains,
    the numeral reading of "mix" (1009), a bare
    scale word, oh-for-zero, ordinal
    plurals/adverbs, and Vai/runic homoglyphs
    still differ -- noted, not claimed fixed.

    23:14 (Dec 19): oh-for-zero folds inside a
    digit sequence. "Oh" is how zero is read
    aloud in a digit string (one oh one, oh
    seven, double oh seven) and in a point
    decimal (oh point five, one point oh
    five), but it folded as a plain word, so
    every gate saw a different identity
    (probe: all 30 gate trials accepted): a
    status key "prism-oh point five" never
    matched member "prism-0.5" and the blocked
    member submitted; seed/struct spelled
    "one oh one" duplicated the "one zero
    one" basin; a lane claimed twice; a
    falsified "margin > 101" retuned as
    "> one oh one" (fingerprint "margin>1oh1")
    and "> 0.5" as "> oh point five"; an
    oh twin split the tie streak; the plain
    member plus its twin took two blind
    seats. Now _fold_number_words reads "oh"
    as zero only inside a joined chain of
    digit words (zero..nine), "oh", and
    "point" that contains a real digit word,
    or joined straight onto a digit character
    (1 oh, oh 1) -- so it mirrors the "zero"
    spelling exactly, point tail included.
    Standalone "oh" is an interjection and
    stays a word, as do "oh oh" with no digit
    word, "oh no", "oh percent/dozen/hundred"
    (no digit sequence), a comma list
    ("one, oh, one"), joined letters
    ("ohseven"), "double oh" with no digit
    word, "oh point"/"point oh" with no digit
    word, and "twenty oh" (a tens word is not
    a digit sequence). Residual: a fraction
    remainder (a dozen and a half -- 12.5 or
    18, no one exact reading), crossed P,
    squared second screen, squared
    CJK/katakana, ASCII prefix percent/permille,
    exponents past 999, dotted version chains,
    the numeral reading of "mix" (1009), a bare
    scale word, standalone/scale-adjacent
    oh-for-zero, ordinal plurals/adverbs, and
    Vai/runic homoglyphs still differ -- noted,
    not claimed fixed.

    23:44 (Dec 19): ASCII prefix percent/permille
    spellings fold to their exact value. The
    percent sign stands before its number in
    Turkish/Basque-style formatting, but the
    prefix spelling dropped the sign and kept
    the number (%3 folded to 3, not 0.03; the
    permille sign then 500 to 500, not 0.5; the
    per-ten-thousand sign then 5000 to 5000),
    while the suffix spelling folded since
    00:14 and the Arabic prefix since 22:44
    (probe: all 30 gate trials accepted): a
    status key with the prefix spelling never
    matched the plain member and the blocked
    member submitted; seed/struct spelled that
    way duplicated the plain basin; a lane
    claimed twice; a falsified "margin > 0.03"
    retuned as "> %3" (fingerprint "margin>%3");
    a prefix twin split the tie streak; the
    plain member plus its twin took two blind
    seats (same for the permille sign, the word
    forms "%three" / "%a dozen", and a grouped
    "%1,000"). Now the 22:44 prefix pass also
    claims %, the permille sign, and the
    per-ten-thousand sign (fullwidth/small
    percent NFKC-fold to % first), dividing by
    100/1000/10000, with one guard the Arabic
    signs do not need: % is also the modulo
    operator, so an ASCII sign right after an
    operand (a letter/digit/dot/closing bracket
    or another percent sign, spaces aside) is
    modulo/format spelling and stays piecewise
    -- "margin % 3 > 0" keeps fingerprint
    "margin%3>0", "count %3" and "50%5" stay
    distinct -- unless the operand it follows
    is itself a prefix-percent token ("%3 %6"
    is a list of two percents). Distinct
    values stay distinct, and lookalikes stay
    piecewise: joined letters, a dotted tail,
    a slash chain, a zero denominator, a double
    sign, a bare sign, a bare scale word, a
    bare per, exponents past 999. Residual: a
    fraction remainder (a dozen and a half --
    12.5 or 18, no one exact reading), crossed
    P, squared second screen, squared
    CJK/katakana, exponents past 999, dotted
    version chains, the numeral reading of
    "mix" (1009), a bare scale word,
    standalone/scale-adjacent oh-for-zero,
    ordinal plurals/adverbs, and Vai/runic
    homoglyphs still differ -- noted, not
    claimed fixed.

    00:14 (Dec 20): a bare scale word folds to
    its exact value. The bare-scale residual
    named since 02:44: a hundred / one hundred
    folded to 100 and a thousand to 1000, but
    hundred / thousand / million alone survived
    as words, and hundred and first folded only
    its tail (hundred-and-1) (probe: all 30
    gate trials accepted): a status key
    "prism-hundred" never matched member
    "prism-100" and the blocked member
    submitted; seed/struct spelled hundred
    duplicated seed-100/struct-100; a lane
    claimed twice as lane-hundred; a falsified
    "margin > 100" retuned as "> hundred"
    (fingerprint "margin>hundred"); a hundred
    twin split the tie streak; "phoenix-100"
    plus its hundred twin took two blind seats
    (same for thousand, hundred and first,
    hundred thousand, million). Now under1000
    claims a bare hundred (with the same
    optional remainder) and cardinal claims a
    bare thousand/million/billion/trillion/
    quadrillion as its first group, so the
    value flows through every context the
    coefficient spelling reached: hundred
    percent = 1, hundred dozen = 1200, hundred
    quarters = 25, minus hundred = -100, four
    score and hundred = 180, 480 per hundred
    twenty = 4 and per hundred and one divides
    (the longer cardinal reading wins the
    divisor claim), and a descending/equal
    bare chain multiplies as a composing
    multiplier (hundred hundred = 10000,
    thousand hundred = 100000, per thousand
    hundred divides by 100000), as one
    thousand hundred already did through digit
    scale -- a scale word right after a digit
    or number-ending word is left spelled for
    that pass, so 2 hundred / zero hundred
    keep their composing reading. Distinct
    values stay distinct, and lookalikes stay
    piecewise: plurals (hundreds, thousands --
    inexact), joined letters (hundredx), a
    non-number remainder (hundred and eggs).
    Residual: a fraction remainder (a dozen
    and a half -- 12.5 or 18, no one exact
    reading), crossed P, squared second
    screen, squared CJK/katakana, exponents
    past 999, dotted version chains, the
    numeral reading of "mix" (1009),
    standalone/scale-adjacent oh-for-zero,
    ordinal plurals/adverbs, and Vai/runic
    homoglyphs still differ -- noted, not
    claimed fixed.

    00:44 (Dec 20): spelled ordinal plurals and
    adverbs fold to the singular value. first /
    twenty-first / hundredth folded since 03:44,
    but firsts / firstly / twenty-firsts /
    hundredths survived as words (probe: all 30
    gate trials accepted): a status key
    "prism-firsts" never matched member
    "prism-1" and the blocked member submitted;
    seed/struct spelled firsts duplicated
    seed-1/struct-1; a lane claimed twice as
    lane-firstly; a falsified "margin > 1"
    retuned as "> firsts" (fingerprint
    "margin>firsts") and "> 21" as
    "> twenty-firsts"; a firsts twin split the
    tie streak; "phoenix-1" plus its firsts
    twin took two blind seats (same for firstly,
    twenty-firsts, hundredths, one hundred and
    firsts). Now the plural/adverb forms expand
    into the ordinal tables, so the value flows
    through every context the singular reached:
    firsts percent = 0.01, 480 per firsts = 480,
    firsts hundred = 100, 480 per firsts
    hundred = 4.8, firsts per pair = 0.5, minus
    firsts, zeroths/zerothly = 0, hundred and
    firsts = 101. The plural of a denominator
    ordinal keeps its fraction reading exactly
    where one already claimed the phrase (two
    thirds = 2/3, twenty thirds = 20/3, hundred
    thirds = 100/3, three hundredths = 0.03, a
    thirds = 1/3); with "and" it is the ordinal
    tail (one hundred and thirds = 103), and
    firsts/seconds compose freely
    (twenty-firsts = 21). Distinct values stay
    distinct, and lookalikes stay piecewise:
    joined letters (firstses, firstlyx),
    hundreds (inexact plural), and the digit
    forms 1sts/1stly. Residual: a fraction
    remainder (a dozen and a half -- 12.5 or
    18, no one exact reading), crossed P,
    squared second screen, squared
    CJK/katakana, exponents past 999, dotted
    version chains, the numeral reading of
    "mix" (1009), standalone/scale-adjacent
    oh-for-zero, digit ordinal plurals/adverbs
    (1sts, 1stly), and Vai/runic homoglyphs
    still differ -- noted, not claimed fixed.

    01:14 (Dec 20): digit ordinal plurals and
    adverbs fold to the singular value. 1st /
    21st / 100th folded since 03:44 and the
    spelled firsts/firstly since 00:44, but
    1sts / 1stly / 21sts / 100ths survived as
    words (probe: all 30 gate trials accepted):
    a status key "prism-1sts" never matched
    member "prism-1" and the blocked member
    submitted; seed/struct spelled 1sts
    duplicated seed-1/struct-1; a lane claimed
    twice as lane-1stly; a falsified "margin > 1"
    retuned as "> 1sts" (fingerprint
    "margin>1sts") and "> 21" as "> 21sts"; a
    1sts twin split the tie streak; "phoenix-1"
    plus its 1sts twin took two blind seats
    (same for 1stly, 21sts, 100ths, 2ndly). Now
    an optional plural/adverb tail (s/ly) rides
    the digit ordinal suffix everywhere the
    singular reached: standalone (1sts = 1,
    2ndly = 2, 0ths = 0, 1.5ths = 1.5, a wrong
    suffix still fail-closed, 1ths = 1), percent
    (1sts percent = %1sts = 0.01), per divisor
    and coefficient (480 per 1sts = 480, 480 per
    2nds hundred = 2.4, 480 per 2nds dozen = 20,
    480 per 2nds hundredth = 24000, grouped
    480 per 1,000ths = 0.48), digit scale
    (1sts hundred = 100), and a per numerator
    (1sts per pair = 0.5). Distinct values stay
    distinct, and lookalikes stay piecewise:
    joined letters (1stses, 1stlyx, 1stone),
    a bare plural/adverb tail with no ordinal
    suffix (1s, 1ly), and a spaced suffix
    (1 sts). Residual: a fraction remainder
    (a dozen and a half -- 12.5 or 18, no one
    exact reading), crossed P, squared second
    screen, squared CJK/katakana, exponents
    past 999, dotted version chains, the
    numeral reading of "mix" (1009),
    standalone/scale-adjacent oh-for-zero, and
    Vai/runic homoglyphs still differ -- noted,
    not claimed fixed.

    01:44 (Dec 20): crossed P folds to the
    letter it renders. Negative circled/squared
    and regional-indicator letters folded since
    21:14 and the multi-letter squared words
    since 22:44, but crossed P (U+1F18A, a
    capital P under a slash) is category So
    and vanished as non-alphanumeric (probe:
    all 30 gate trials accepted): "prism-" +
    crossed P normalized to "prism", never
    "prism-p", so a status key spelled that
    way never matched member "prism-p" and the
    blocked member submitted; crossed-P +
    "rism" normalized to "rism" and duplicated
    the prism basin / claimed its lane twice /
    took a second blind seat; a falsified
    "margin > p" retuned as "> crossed-P"
    (fingerprint "margin>") and "prism > 0" as
    crossed-P + "rism > 0"; a crossed-P twin
    split the tie streak (same for pp and
    park respellings). Now crossed P folds to
    "P" before casefold, like the negative
    squared P, so it is one identity with "p"
    everywhere: standalone, joined (crossed-P
    + "rism" = prism), and in falsifiers
    ("crossed-P > 0" fingerprints "p>0").
    Distinct letters stay distinct (p vs q/b,
    prism vs qrism, pp vs p), the words "no
    parking" stay their own identity, and
    squared second screen still vanishes --
    residual. Residual: a fraction remainder
    (a dozen and a half -- 12.5 or 18, no one
    exact reading), squared second screen,
    squared CJK/katakana, exponents past 999,
    dotted version chains, the numeral reading
    of "mix" (1009), standalone/scale-adjacent
    oh-for-zero, and Vai/runic homoglyphs
    still differ -- noted, not claimed fixed.

    02:44 (Dec 20): scientific exponents past
    999 canonicalize. Squared CJK/katakana, the
    first pick, already folds through NFKC to
    the plain kanji/kana (probe: squared koko
    and plain koko are one identity), so the
    next residual was taken. Scientific forms
    folded since 00:44, but a canonical
    exponent past +-999 stayed as spelled, so
    one value had many identities: 1e1000 vs
    10e999 (which expanded) vs 1e+1000 (whose
    plus became a dash, normalizing as
    1e-1000) vs 0.1e1001, 1e-1000 vs 10e-1001,
    and 0e1000 was not 0 (probe: all 30 gate
    trials accepted, blocked member
    submitted). Now every scientific token
    reduces to an integer mantissa with no
    trailing zeros and a canonical exponent;
    within +-999 it expands to the plain value
    as before (1.5e1000 is one identity with
    15e999), past that the canonical spelling
    is the identity (1e1000, 1e-1000), claimed
    early and sentinel-encoded so no later
    pass claims the exponent digits (1e1000%
    folded to 1e10 and 1e1000 thousand to
    1e1000000 on the base). Distinct values
    stay distinct (1e1000 vs 2e1000, 1e1001,
    1e-1000 -- its exponent sign now marks the
    falsifier fingerprint too), and lookalikes
    (1east, 1e1000x, dotted chains) stay
    piecewise. Residual: a fraction remainder,
    squared CJK/katakana romanization, dotted
    version chains, the numeral reading of
    "mix" (1009), standalone/scale-adjacent
    oh-for-zero, Vai/runic homoglyphs,
    suffix-composed past-999 forms (1e1000%,
    1e1000 thousand, %1e1000), the plain
    expanded spelling (1 followed by 1000
    zeros), and hex-float exponents past 999
    still differ -- noted, not claimed fixed.

    03:14 (Dec 20): suffix/prefix-composed
    past-999 forms shift the exponent exactly.
    Earlier residuals were checked first and
    skipped honestly: a fraction remainder and
    squared CJK/katakana romanization have no
    one exact reading, dotted 1.02.3 is a
    distinct version component (1.2.3 already
    is 1-2-3), uppercase MIX already folds to
    1009 while lowercase mix is the honest word
    deliberately excepted, and standalone oh
    keeps its interjection reading. The 02:44
    sentinel claim left compositions piecewise:
    1e1000% and %1e1000 normalized to plain
    1e1000 (the sign dropped, a false merge),
    never 1e998, and 1e1000 thousand stayed
    1e1000-1000, never 1e1003 (probe: all 30
    gate trials accepted, blocked member
    submitted). Now every power-of-ten
    composition on the sentinel token -- percent/
    permille/per-ten-thousand signs suffix or
    prefix, a scale word, the percent/permille/
    permyriad words, per-scale words -- shifts
    the canonical exponent by its exact power,
    chaining (1e1000% thousand = 1e1001), and a
    shift landing within +-999 expands like the
    plain spelling (1e1000% is 1e998 expanded).
    Modulo/chain lookalikes (1e1000%5, 1e1000%%,
    count %1e1000), joined letters
    (1e1000thousand), distinct values, and
    count-unit compositions (1e1000 dozen)
    stay distinct. Residual: a fraction
    remainder, squared CJK/katakana
    romanization, dotted version chains, the
    numeral reading of "mix" (1009),
    standalone/scale-adjacent oh-for-zero,
    Vai/runic homoglyphs, count-unit/fraction
    compositions on past-999 forms, the plain
    expanded spelling (1 followed by 1000
    zeros), and hex-float exponents past 999
    still differ -- noted, not claimed fixed.

    03:44 (Dec 20): count-unit/fraction
    compositions on past-999 forms rescale the
    mantissa exactly. Earlier residuals were
    checked first and skipped honestly: a
    fraction remainder and squared CJK/katakana
    romanization have no one exact reading,
    dotted 1.02.3 is a distinct version
    component, uppercase MIX already folds to
    1009 while lowercase mix is the honest word
    deliberately excepted, and standalone oh
    keeps its interjection reading; the plain
    expanded spelling and hex-float past 999
    are exact but separate residuals, one
    improvement per cycle. The sentinel claim
    left mantissa compositions piecewise:
    1e1000 dozen stayed 1e1000-12, never
    12e1000, and 1e1000/10 stayed 1e1000-10,
    never 1e999 (probe: all 30 gate trials
    accepted, blocked member submitted). Now a
    count unit (pair/dozen/baker's dozen/gross/
    small/great gross/score/century/myriad)
    multiplies the canonical mantissa, a
    fraction slash or per-count-unit phrase
    divides it when the quotient is an exact
    terminating decimal (1e1000/2 = 5e999
    expanded, 3e1000/12 = 25e998, 1e1000 per
    pair = 5e999), chaining with the 03:14
    shifts (1e1000 dozen thousand = 12e1003).
    A non-terminating quotient (1e1000/3,
    1e1000 per dozen), a zero denominator,
    plurals/lookalikes (dozens, dozenx), joined
    letters (1e1000dozen), and a trailing
    remainder (1e1000 dozen and one) stay
    distinct. Residual: a fraction remainder,
    squared CJK/katakana romanization, dotted
    version chains, the numeral reading of
    "mix" (1009), standalone/scale-adjacent
    oh-for-zero, Vai/runic homoglyphs,
    non-terminating past-999 quotients, the
    plain expanded spelling (1 followed by
    1000 zeros), and hex-float exponents past
    999 still differ -- noted, not claimed
    fixed.

    04:14 (Dec 20): the plain expanded spelling
    past 999 canonicalizes. Earlier residuals
    were checked first and skipped honestly: a
    fraction remainder and squared CJK/katakana
    romanization have no one exact reading,
    dotted 1.02.3 is a distinct version
    component, uppercase MIX already folds to
    1009 while lowercase mix is the honest word
    deliberately excepted, standalone oh keeps
    its interjection reading, a non-terminating
    quotient has no finite decimal mantissa,
    and hex-float past 999 (0x1p1000 = 2**1000)
    is exact but a separate residual, one
    improvement per cycle. Scientific forms
    canonicalized since 02:44, but the same
    value spelled out stayed a thousand-digit
    identity: 1 followed by 1000 zeros never
    matched 1e1000, 0. followed by 999 zeros
    and a 1 never matched 1e-1000, and the
    thousands-grouped spelling never matched
    1e1002 (probe: all 30 gate trials accepted,
    blocked member submitted). Now a plain or
    grouped integer/decimal token whose
    canonical exponent is past +-999 claims
    early as the same sentinel token, so the
    03:14/03:44 compositions apply to it too
    (expanded dozen = 12e1000, expanded
    thousand = 1e1003); an exponent within
    +-999 keeps its existing plain flow
    untouched. Distinct values, joined letters
    (expanded dozen/thousand spelled joined),
    dotted chains, malformed groups, and a
    trailing remainder stay distinct. Residual:
    a fraction remainder, squared CJK/katakana
    romanization, dotted version chains, the
    numeral reading of "mix" (1009),
    standalone/scale-adjacent oh-for-zero,
    Vai/runic homoglyphs, non-terminating
    past-999 quotients, an expanded denominator
    (1 over the expanded spelling), and
    hex-float exponents past 999 still differ
    -- noted, not claimed fixed.

    04:44 (Dec 20): hex-float exponents past 999
    canonicalize. Earlier residuals were checked
    first and skipped honestly: a fraction remainder
    and squared CJK/katakana romanization have no
    one exact reading, dotted 1.02.3 is a distinct
    version component, uppercase MIX already folds
    to 1009 while lowercase mix is the honest word
    deliberately excepted, standalone oh keeps its
    interjection reading, and a non-terminating
    quotient has no finite decimal mantissa; an
    expanded denominator is exact but a separate
    residual, one improvement per cycle. Hex floats
    folded since 22:14, but an exponent past +-999
    stayed as spelled, so 0x1p1000 never matched
    2**1000 spelled out, 0x1p-1000 never matched its
    exact decimal, 0x1.8p1000 never matched
    3*2**999, a zero mantissa at a huge exponent
    was not 0, and a hex mantissa of 5**1000 at
    p1000 never matched 1e1000 (probe: all 30 gate
    trials accepted, blocked member submitted).
    Now the exact dyadic value claims like its plain
    spelling, sentinel-encoded when its canonical
    decimal exponent is past +-999 so the 03:14/
    03:44 compositions apply to it too (that hex
    dozen = 12e1000, hex percent = 1e998), and a
    zero mantissa is 0 at any exponent. The
    expansion is bounded: an effective binary
    exponent past +-3999 (or a mantissa past 999
    hex digits, as before) stays as spelled rather
    than minting a huge identity from a short
    token. Distinct values, joined letters, dotted
    tails, and a trailing remainder stay distinct.
    Residual: a fraction remainder, squared
    CJK/katakana romanization, dotted version
    chains, the numeral reading of "mix" (1009),
    standalone/scale-adjacent oh-for-zero,
    Vai/runic homoglyphs, non-terminating past-999
    quotients, an expanded denominator (1 over the
    expanded spelling), and hex-float effective
    exponents past +-3999 still differ -- noted,
    not claimed fixed.

    05:14 (Dec 20): an expanded denominator
    canonicalizes. Earlier residuals were checked
    first and skipped honestly: a fraction remainder
    and squared CJK/katakana romanization have no
    one exact reading, dotted 1.02.3 is a distinct
    version component, uppercase MIX already folds
    to 1009 while lowercase mix is the honest word
    deliberately excepted, standalone oh keeps its
    interjection reading, a non-terminating
    quotient has no finite decimal mantissa, and a
    hex-float effective exponent past +-3999 stays
    spelled (bounded expansion). The plain expanded
    spelling canonicalized since 04:14, but a
    fraction over it stayed piecewise: 1 over the
    expanded 1e1000 never matched 1e-1000, 1 over
    the expanded 1e-1000 never matched 1e1000, the
    expanded spelling over itself was not 1, and
    1 over 25 followed by 999 zeros spelled its
    quotient out instead of matching 4e-1001 -- while
    1 over 3 followed by 999 zeros folded to plain
    0, a false merge (probe: all 30 gate trials
    accepted, blocked member submitted). Now a
    fraction whose denominator is the expanded
    spelling (or the same sentinel value in
    scientific/hex spelling, or a scientific
    denominator whose quotient lands past +-999)
    claims its exact quotient as the same sentinel
    token when that quotient terminates, before the
    composition loop, so the 03:14/03:44
    compositions apply to the quotient with plain
    precedence (1 over expanded dozen = 12e-1000,
    percent = 1e-1002, as 1/1000 dozen = 0.012).
    A non-terminating quotient stays piecewise
    (never 0), slash chains are not half-folded,
    and a sentinel in denominator position takes no
    composition of its own. Residual: a fraction
    remainder, squared CJK/katakana
    romanization, dotted version chains, the
    numeral reading of "mix" (1009),
    standalone/scale-adjacent oh-for-zero,
    Vai/runic homoglyphs, non-terminating
    past-999 quotients, hex-float effective
    exponents past +-3999, and a mixed sum over an
    expanded denominator (1 1 over the expanded
    spelling) still differ -- noted, not claimed
    fixed.

    05:44 (Dec 20): a mixed sum over an expanded
    denominator canonicalizes. Earlier residuals
    were checked first and skipped honestly, as at
    05:14. The expanded denominator claimed its
    quotient since 05:14, but a mixed sum over it
    stayed piecewise: 1 1 over the expanded 1e1000
    never matched the expanded decimal 1.000...001,
    1 1 over the expanded 1e-1000 never matched
    1 plus 1e1000 spelled out, the expanded whole
    plus a half was not its expanded decimal, and
    dozen/percent composed on the quotient piece
    alone (probe: all 30 gate trials accepted,
    blocked member submitted). Now a mixed sum
    whose whole, numerator, or denominator is the
    expanded/sentinel spelling (or a scientific
    spelling whose exact sum lands past +-999)
    claims its exact terminating sum as the same
    sentinel token the expanded decimal claims, in
    the composition loop before the denominator
    pass, so dozen/percent/per-pair compose on the
    sum with plain precedence (1 1 over expanded
    dozen is 12.000...012, as 1 1/2 dozen = 18); a
    scale word right after the denominator still
    binds the denominator, as plain (1 1/2
    thousand = 1.0005), so that form keeps its
    existing flow. A non-terminating sum, slash
    chains, a signed denominator, a decimal whole
    or numerator, and a hyphen form stay distinct.
    Bounded: an operand mantissa past 2000 digits,
    an operand exponent past +-2100, or a sum
    mantissa past 2000 digits stays piecewise.
    Residual: a fraction remainder, squared
    CJK/katakana romanization, dotted version
    chains, the numeral reading of "mix" (1009),
    standalone/scale-adjacent oh-for-zero,
    Vai/runic homoglyphs, non-terminating
    past-999 quotients, and hex-float effective
    exponents past +-3999 still differ -- noted,
    not claimed fixed.

    06:14 (Dec 20): a non-terminating quotient past
    the float range canonicalizes. Earlier residuals
    were checked first and skipped honestly, as at
    05:44; a hex-float effective exponent past
    +-3999 is exact but matching its plain expanded
    spelling needs the bounded expansion capped at
    04:44, and a compact dyadic identity would have
    to re-claim every plain/scientific spelling of
    the same value -- a separate redesign. A
    non-terminating quotient needs no expansion: its
    reduced rational A e E / B (B coprime to 10, A
    coprime to B, common powers of ten in E) is one
    exact compact reading. Before, the past-999
    forms stayed piecewise (2e1000/6 never matched
    1e1000/3, 1 over 3e-1000 never matched either,
    dozen/percent composed on the denominator piece
    alone, 1e1000 per dozen stayed spelled), the
    in-range spellings past the float range crashed
    normalization (1e400/3, 1e998/3, 1e400 per
    dozen, and 1e400 1/3 raised OverflowError from
    the float skeleton), and the tiny spellings
    underflowed to a false 0 (1e-400/3, 1e-999/3)
    (probe: all 30 gate trials accepted, blocked
    member submitted). Now a non-terminating
    quotient (or mixed sum, or per-count quotient)
    whose magnitude is past the float range claims
    its exact rational as a sentinel token in the
    composition loop, so percent/scale/count/
    per-count/fraction compositions rescale it
    exactly with plain precedence (1e1000/3 dozen
    is 4e1000, as 1/3 dozen = 4); a composition
    landing back within the float range spells the
    float skeleton the plain spelling claims, and
    one landing terminating claims the decimal
    sentinel. Within the float range the plain
    fraction keeps its float skeleton exactly as
    before (1/3, 1e308/3). Bounded: a canonical A
    or B past 2000 digits, or both operand
    exponents past 15 digits, stays piecewise.
    Residual: a fraction remainder, squared
    CJK/katakana romanization, dotted version
    chains, the numeral reading of "mix" (1009),
    standalone/scale-adjacent oh-for-zero,
    Vai/runic homoglyphs, hex-float effective
    exponents past +-3999, and a non-terminating
    quotient or sum within the float range in
    sentinel spelling still differ -- noted, not
    claimed fixed.

    06:44 (Dec 20): a non-terminating quotient or
    mixed sum within the float range in sentinel
    spelling canonicalizes. Earlier residuals were
    checked first and skipped honestly, as at 06:14.
    One operand claimed the past-+-999 sentinel
    token, but the quotient landed back within the
    float range, where the plain spelling claims
    the float skeleton, and the sentinel spelling
    stayed piecewise: 1e1000/3e1000 never matched
    1/3, the expanded spelling over the expanded
    3e1000 never matched either, 1e1000/3e999 was
    not 10/3, 1 1e1000/3e1000 was not 1 1/3, and
    dozen/percent composed on the denominator piece
    alone (probe: all 30 gate trials accepted,
    blocked member submitted). Now a sentinel-spelled
    quotient/sum claims the same rational sentinel
    token in the composition loop even within the
    float range, so compositions rescale it exactly
    (1e1000/3e1000 dozen is 4, as 1/3 dozen = 4),
    and an unconsumed token decodes to the float
    skeleton the plain spelling claims; a
    magnitude-308 value past the float max
    (999e308/101) keeps its exact rational spelling
    instead of crashing. A plain/scientific in-range
    quotient keeps its plain flow exactly, and
    distinct values, joined letters, a signed
    denominator, a slash chain, a mixed sum with a
    scale word after the denominator, and a trailing
    remainder stay distinct. Bounded as at 06:14.
    Residual: a fraction remainder, squared
    CJK/katakana romanization, dotted version
    chains, the numeral reading of "mix" (1009),
    standalone/scale-adjacent oh-for-zero,
    Vai/runic homoglyphs, and hex-float effective
    exponents past +-3999 still differ -- noted,
    not claimed fixed.

    07:14 (Dec 20): a plain/scientific non-terminating
    quotient or mixed sum within the float range
    canonicalizes, composed. Earlier residuals were
    checked first and skipped honestly, as at 06:44.
    The sentinel spelling claimed the rational token
    at 06:44, but the plain spelling kept its plain
    flow: the fraction folded to the float skeleton
    first and the composition rescaled the float, so
    1/3% never matched 1/300, 100/3% was not 1/3,
    1/3 per pair was not 1/6, 1 1/3% was not 1/75,
    and a magnitude-308 plain quotient past the
    float max (999e308/101) crashed normalization
    (probe: all 30 gate trials accepted, blocked
    member submitted). Now a plain/scientific
    quotient/sum claims the same rational token in
    the composition loop, so percent/permille/
    per-scale/per-count compositions rescale it
    exactly and an unconsumed token decodes to the
    float skeleton the plain spelling claims; a
    scale word after the denominator still binds
    the denominator exactly (1/3 thousand is
    1/3000, and its percent is 1/300000), and a
    spelled/ordinal/radix whole or a per-fraction
    divisor keeps its plain precedence (one 1/3 is
    1 1/3, 480 per 1/3 is 1440). Distinct values,
    joined letters, a modulo tail, plural per-count
    lookalikes, a slash chain, and a trailing
    remainder stay distinct. Bounded as at 06:14.
    Residual: a fraction remainder, squared
    CJK/katakana romanization, dotted version
    chains, the numeral reading of "mix" (1009),
    standalone/scale-adjacent oh-for-zero,
    Vai/runic homoglyphs, hex-float effective
    exponents past +-3999, a spelled/vulgar fraction
    or scale-word numerator composed, and a chained
    composition after an in-range rescale still
    differ -- noted, not claimed fixed.

    07:44 (Dec 20): a spelled fraction composed
    canonicalizes. Earlier residuals were checked
    first and skipped honestly, as at 07:14; the
    vulgar spelling already claimed the rational
    token (the one-third sign percent is 1/300
    exactly), but a spelled fraction folded in
    _fold_number_words, after the composition loop,
    to the float skeleton first, so the composition
    rescaled the float: one third percent never
    matched 1/300, two thirds percent was not
    1/150, one third per pair was not 1/6, one and
    one third percent was not 1/75, and one seventh
    thousand was not 1000/7 (probe: all 30 gate
    trials accepted, blocked member submitted). Now
    a non-terminating value the number-words pass
    folds (spelled/digit-numerator fraction, mixed
    sum, count phrase) claims the same rational
    sentinel token, and the rational compositions
    run once more after that pass, so percent/
    permille/per-scale/per-count/scale/prefix/slash
    and a spelled per-divisor rescale it exactly;
    an unconsumed token decodes to the float
    skeleton the plain spelling claims (one third
    is 1/3), a terminating spelled fraction keeps
    its exact decimal (half percent is 0.005), and
    a per-fraction divisor keeps its precedence
    (480 per one third is 1440). Distinct values,
    joined letters, a modulo tail, plural per-count
    lookalikes, and a trailing remainder stay
    distinct. Bounded as at 06:14. Residual: a
    fraction remainder, squared CJK/katakana
    romanization, dotted version chains, the
    numeral reading of "mix" (1009),
    standalone/scale-adjacent oh-for-zero,
    Vai/runic homoglyphs, hex-float effective
    exponents past +-3999, a scale-word numerator
    composed, and a chained composition after an
    in-range rescale still differ -- noted, not
    claimed fixed.
    """
    decomposed = unicodedata.normalize(
        "NFKD", unicodedata.normalize("NFKC", value))
    # 23:14: _numeric_skeleton folds any character carrying a
    # numeric value and returns the rest unchanged, so applying
    # it unconditionally covers Nd/No/Nl plus the 81 Lo CJK
    # number ideographs the category check missed.
    kept = "".join(
        _numeric_skeleton(ch)
        for ch in decomposed
        if unicodedata.category(ch) not in ("Cf", "Mn", "Me")
        and ch not in _INVISIBLE_FILLERS)
    # 04:44: uppercase roman numerals fold before casefold
    # (capital homoglyphs reach the pass as ASCII capitals);
    # 06:44: lowercase roman numerals fold after casefold +
    # _CONFUSABLES, so lowercase homoglyphs reach that pass
    # as ASCII lowercase. Either way the digits then flow
    # through _normalize_numbers like any typed number
    # (L% = l% = 0.5, l/2 = 25, l per million = 0.00005).
    folded = _ROMAN_TOKEN.sub(
        _roman_skeleton,
        kept.translate(_CAPITAL_CONFUSABLES)).casefold()
    folded = _LOWER_ROMAN_TOKEN.sub(
        _roman_skeleton,
        unicodedata.normalize("NFC", folded).translate(_CONFUSABLES))
    return _normalize_numbers(folded)


# Thousands groups first (1,000 / 1_000 / 1 000 / 1'000 -> 1000), so
# the numeric pass below never strips a trailing group's zeros.
_THOUSANDS = re.compile(r"(?<![0-9.])([0-9]{1,3}(?:[ ,_'][0-9]{3})+)(?![0-9])")
# One numeric token: integer, decimal, or bare decimal (.5). Guards
# keep dotted version chains (1.5.2) and separator-joined pairs
# (1,05 / 1_0) untouched rather than half-normalized.
_NUMERIC = re.compile(
    r"(?<![0-9.])(?<!\d[,_'])"
    r"(?:([0-9]+)\.([0-9]+)|\.([0-9]+)|([0-9]+))"
    r"(?![0-9])(?!\.[0-9])(?![,_'][0-9])")
# One fraction token (23:44): number, slash (solidus / fraction
# slash / division slash / division sign -- NFKC respells vulgar
# fractions with the fraction slash), number. Guards keep slash
# chains (1/2/3, dates) untouched rather than half-folded, and a
# zero denominator is left as spelled (no value to fold to).
# 01:14 Dec 21: a signed digit denominator claims too (500/-3
# is -166.66666666666666, 500/+3 its positive, a minus word
# reaching here as the sign the words pass emitted), as the
# unsigned denominator already folded and a signed spelled
# divisor already divided; before, it stayed piecewise
# (500-3, never the quotient; probe: all 42 gate trials
# accepted, blocked member submitted). The composition-loop
# claim in _sci_denominator_skeleton takes it first wherever
# a composition must rescale exactly; this late claim takes
# the forms that loop leaves (an ordinal-suffixed numerator,
# a denominator-word tail the words pass bound). A signed
# zero, a double sign or en-dash lookalike, a slash chain,
# and a mixed whole before it (1 1/-2) stay distinct.
_FRACTION = re.compile(
    r"(?<![0-9./\u2044\u2215\u00f7])"
    r"([0-9]+(?:\.[0-9]+)?)\s*[/\u2044\u2215\u00f7]\s*"
    r"([+\-\u2212])?\s*"
    r"([0-9]+(?:\.[0-9]+)?)"
    r"(?![0-9])(?!\s*[/\u2044\u2215\u00f7]\s*[0-9])")


# One percent token (00:14): number, optional space, percent /
# permille / per-ten-thousand sign (fullwidth/small percent
# NFKC-fold to % before this; Arabic percent does not). Guards
# keep compact modulo (50%5), sign chains (50%%), dotted chains
# (1.5.2%), and separator-joined pairs (1,05%) untouched rather
# than half-folded.
_PERCENT = re.compile(
    r"(?<![0-9.])(?<!\d[,_'])"
    r"([0-9]+(?:\.[0-9]+)?|\.[0-9]+)\s*"
    r"([%\u066a\u2030\u2031])"
    r"(?![0-9%\u066a\u2030\u2031])")
_PERCENT_DIVISORS = {"%": 100, "\u066a": 100,
                     "\u2030": 1000, "\u2031": 10000}


def _value_skeleton(value):
    """Exact decimal spelling of a Fraction's value.

    Terminating values spell exactly (1/8 -> "0.125", however
    large); non-terminating values spell as the shortest float
    that round-trips (1/3 -> "0.3333333333333333"), the same
    skeleton _numeric_skeleton gives a one-third character, so
    the two spellings collide fail-closed. Distinct values keep
    distinct skeletons.
    """
    if value.numerator < 0:
        return "-" + _value_skeleton(-value)
    if value.denominator == 1:
        return str(value.numerator)
    den, twos, fives = value.denominator, 0, 0
    while den % 2 == 0:
        den //= 2
        twos += 1
    while den % 5 == 0:
        den //= 5
        fives += 1
    if den != 1:
        return repr(float(value))
    scale = max(twos, fives)
    scaled = value.numerator * 2 ** (scale - twos) * 5 ** (scale - fives)
    digits = str(scaled).rjust(scale + 1, "0")
    return f"{digits[:-scale]}.{digits[-scale:]}"


def _fraction_skeleton(match):
    denominator = Fraction(match.group(3))
    if not denominator:
        return match.group(0)
    if match.group(2) is not None:
        # 01:14 Dec 21: a mixed whole before a
        # signed denominator (1 1/-2) and a slash
        # chain after it (500/-3/2) keep their
        # piecewise fold, as the unsigned mixed
        # and chain forms keep theirs.
        if re.search(r"[0-9][ ]+$",
                     match.string[:match.start()]) \
                or re.match(
                    r"\s*[/\u2044\u2215\u00f7]"
                    r"\s*[+\-\u2212]?[0-9]",
                    match.string[match.end():]):
            return match.group(0)
        if match.group(2) in "-\u2212":
            denominator = -denominator
    return _value_skeleton(Fraction(match.group(1)) / denominator)


def _percent_skeleton(match):
    # Percent values always terminate (divisor 100/1000/10000),
    # so the exact spelling is the value: 50% -> "0.5".
    return _value_skeleton(
        Fraction(match.group(1)) / _PERCENT_DIVISORS[match.group(2)])


# One prefix percent token (22:44 Arabic signs; 23:44 the
# ASCII signs join): the Arabic percent sign (U+066A),
# Arabic-Indic per mille sign (U+0609), Arabic-Indic per ten
# thousand sign (U+060A), %, the permille sign (U+2030), or
# the per-ten-thousand sign (U+2031) stands BEFORE its
# number -- the Arabic signs' standard position, and the
# Turkish/Basque-style position for % -- so the sign plus
# the whole following numeric token (mixed/fraction,
# scientific, radix, thousands-grouped, or plain, with an
# optional ordinal suffix on the grouped/plain forms and an
# optional leading sign) is claimed and divided by
# 100/1000/10000. The suffix spellings folded since 00:14
# (3% = 0.03); the prefix spelling dropped the sign and
# kept the number (prefix-3 = 3, not 0.03). Guards: a sign
# right after a digit/dot is in suffix position (3, then
# the sign, then 3 stays piecewise), a dotted tail /
# malformed group / slash chain / joined letters stay
# piecewise, a zero denominator and exponents or radix
# digits past 999 are left as spelled (the
# fraction/scientific/radix caps). This pass runs before AND
# after number words (see _normalize_numbers): digit forms
# claim first so the value flows through count phrases and
# digit scale (prefix-3 dozen = 0.36, prefix-3 thousand =
# 30, prefix-50 per pair = 0.25), word forms claim after
# the words fold (prefix-three = 0.03, prefix-a-dozen =
# 0.12). 23:44: % is also the modulo operator, so an ASCII
# sign right after an operand stays piecewise (the guard in
# _prefix_arabic_percent_skeleton); the Arabic signs have
# no operator reading and claim unconditionally.
_PREFIX_ARABIC_PERCENT = re.compile(
    r"(?<![0-9.])"
    r"([%\u066a\u2030\u0609\u2031\u060a])\s*([+\-\u2212])?"
    r"(?:([0-9]+)[ ]+([0-9]+)\s*[/\u2044\u2215\u00f7]\s*([0-9]+)"
    r"|([0-9]+(?:\.[0-9]+)?)\s*[/\u2044\u2215\u00f7]\s*"
    r"([0-9]+(?:\.[0-9]+)?)"
    r"|([0-9]+(?:\.[0-9]+)?|\.[0-9]+)e([+\-\u2212]?[0-9]+)"
    r"|0(?:x([0-9a-f]+)|b([01]+)|o([0-7]+))"
    r"|([0-9]{1,3}(?:[ ,_'][0-9]{3})+(?:\.[0-9]+)?)"
    r"(?:(?:st|nd|rd|th)(?:s|ly)?)?"
    r"|([0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:(?:st|nd|rd|th)(?:s|ly)?)?)"
    r"(?![0-9a-z])(?!\.[0-9])(?![,_'][0-9])"
    r"(?!\s*[/\u2044\u2215\u00f7]\s*[0-9])")
_PREFIX_ARABIC_DIVISORS = {"%": 100, "\u066a": 100,
                           "\u2030": 1000, "\u0609": 1000,
                           "\u2031": 10000, "\u060a": 10000}
# A prefix-percent token already spelled out before this one
# ("%3 %6" is a list of two percents, not a modulo).
_PREFIX_PERCENT_TAIL = re.compile(
    r"[%\u2030\u2031]\s*[+\-\u2212]?[0-9][0-9.,]*$")


def _prefix_arabic_percent_skeleton(match):
    # 23:44 modulo guard: an ASCII %/permille/per-ten-
    # thousand sign right after an operand (letter, digit,
    # dot, closing bracket, or another percent sign, spaces
    # aside) is the modulo/format spelling, not a prefix
    # percent -- "margin % 3", "count %3", "50 %5", "%%3"
    # stay piecewise. A sign at the start or after a
    # separator/operator/opening ("seed-%3", "margin > %3")
    # claims, as does one following a prefix-percent token
    # ("%3 %6"). The Arabic signs never take this guard.
    if match.group(1) in "%\u2030\u2031":
        before = match.string[:match.start()].rstrip()
        if before and (before[-1].isalnum()
                       or before[-1] in "._)]}%\u2030\u2031") \
                and not _PREFIX_PERCENT_TAIL.search(before):
            return match.group(0)
    (sign, num_sign, mixed_whole, mixed_num, mixed_den,
     frac_num, frac_den, sci_mantissa, sci_exponent,
     hex_digits, bin_digits, oct_digits,
     grouped, plain) = match.groups()
    if mixed_whole is not None:
        if not int(mixed_den):
            return match.group(0)
        value = (int(mixed_whole)
                 + Fraction(int(mixed_num), int(mixed_den)))
    elif frac_num is not None:
        if not Fraction(frac_den):
            return match.group(0)
        value = Fraction(frac_num) / Fraction(frac_den)
    elif sci_mantissa is not None:
        exponent = int(sci_exponent.replace("\u2212", "-"))
        if abs(exponent) > 999:
            return match.group(0)
        value = Fraction(sci_mantissa)
        if exponent >= 0:
            value *= 10 ** exponent
        else:
            value /= 10 ** -exponent
    elif hex_digits is not None or bin_digits is not None \
            or oct_digits is not None:
        for digits, base in ((hex_digits, 16), (bin_digits, 2),
                             (oct_digits, 8)):
            if digits is not None:
                break
        if len(digits) > 999:
            return match.group(0)
        value = Fraction(int(digits, base))
    elif grouped is not None:
        value = Fraction(re.sub(r"[ ,_']", "", grouped))
    else:
        value = Fraction(plain)
    if num_sign in ("-", "\u2212"):
        value = -value
    return _value_skeleton(
        value / _PREFIX_ARABIC_DIVISORS[sign])


# One scientific-notation token (00:44): mantissa, e (already
# casefolded and confusable-folded by the time this runs, so a
# Cyrillic-e spelling folds too), signed exponent (ASCII or
# Unicode minus). Guards keep dotted chains (1.5.2e3) and
# separator-joined pairs (1,05e3) untouched; a bare e with no
# exponent digits (1east) never matches.
# 02:44 Dec 20: exponents past 999 canonicalize instead of
# staying as spelled. The cap kept 1e100000 from minting a
# hundred-thousand-digit identity, but the spelled forms of
# one value were different identities (1e1000 vs 10e999 --
# the second expanded -- vs 1e+1000, whose plus became a
# dash, normalizing as 1e-1000; 0e1000 was not 0), so every
# gate accepted the respelling (probe: 30/30). Now a token
# reduces to an integer mantissa with no trailing zeros and
# a canonical exponent (1.5e1000 -> 15e999, 10e999 ->
# 1e1000, 0.1e-999 -> 1e-1000, any zero mantissa -> 0).
# A canonical exponent within +-999 expands to the plain
# value exactly as before, so 1.5e1000 is one identity with
# 15e999; past that the canonical spelling itself is the
# identity (1e1000, 1e-1000), sentinel-encoded while the
# later passes run so no percent/fraction/scale pass can
# claim the exponent digits as its own number (the base
# folded 1e1000% to 1e10 and 1e1000 thousand to
# 1e1000000), then spelled back out at the end of
# _normalize_numbers. The early pass in _normalize_numbers
# claims the past-999 forms before number words and digit
# scale can mangle them the same way; in-range forms keep
# their existing flow untouched. Suffix-composed past-999
# forms (1e1000%, 1e1000 thousand, %1e1000) stayed piecewise
# until 03:14 Dec 20, when power-of-ten compositions on
# the sentinel token began shifting the exponent exactly
# (see _SCI_SUFFIX below); the plain expanded spelling
# (1 followed by 1000 zeros) and hex-float exponents
# past 999 stay distinct -- residual.
_SCIENTIFIC = re.compile(
    r"(?<![0-9.])(?<!\d[,_'])"
    r"([0-9]+(?:\.[0-9]+)?|\.[0-9]+)e"
    r"([+\-\u2212]?[0-9]+)"
    r"(?![0-9])(?!\.[0-9])")
# Sentinel encoding for a canonical past-999 token while
# the remaining passes run: digits/e/minus map to private
# use, so no later pass sees a number inside it. Decoded
# at the end of _normalize_numbers; a caller typing the
# private-use spelling gets the same identity, fail-closed.
_SCI_ENCODE = str.maketrans(
    {**{str(d): chr(0xE010 + d) for d in range(10)},
     "e": "\ue01a", "-": "\ue01b"})
_SCI_DECODE = {chr(0xE010 + d): str(d) for d in range(10)}
_SCI_DECODE.update({"\ue01a": "e", "\ue01b": "-"})


def _shift_exponent(text, delta):
    """Signed decimal exponent text plus a small delta,
    as a canonical signed decimal string. String arithmetic
    past 15 digits, so an exponent with thousands of digits
    canonicalizes instead of hitting the int-conversion
    limit (the base raised on 1e followed by 5000 digits)."""
    sign = -1 if text[:1] in ("-", "\u2212") else 1
    digits = text.lstrip("+-−").lstrip("0") or "0"
    if digits == "0":
        sign = 1
    if len(digits) <= 15:
        value = sign * int(digits) + delta
        return str(value)
    # Magnitude dwarfs any mantissa-length delta, so the
    # sign stands; add or subtract |delta| on the magnitude.
    amount = delta if sign > 0 else -delta
    chars = list(digits)
    i = len(chars) - 1
    if amount >= 0:
        carry = amount
        while carry and i >= 0:
            carry, rem = divmod(carry + int(chars[i]), 10)
            chars[i] = str(rem)
            i -= 1
        if carry:
            chars.insert(0, str(carry))
    else:
        borrow = -amount
        while borrow and i >= 0:
            borrow, rem = divmod(int(chars[i]) - borrow, 10)
            chars[i] = str(rem)
            borrow = -borrow
            i -= 1
    return ("-" if sign < 0 else "") + "".join(chars).lstrip("0")


def _canonical_scientific(mantissa, exponent_text):
    """(integer mantissa, canonical exponent) or None for a
    zero mantissa. 1.50e3 -> ("15", "2"); 10e999 ->
    ("1", "1000"); 0.1e-999 -> ("1", "-1000")."""
    whole, _, frac = mantissa.partition(".")
    digits = (whole + frac).lstrip("0")
    if not digits:
        return None
    stripped = digits.rstrip("0")
    delta = (len(digits) - len(stripped)) - len(frac)
    return stripped, _shift_exponent(exponent_text, delta)


def _expand_scientific(mantissa, exponent):
    """Plain decimal spelling of mantissa * 10**exponent
    for a canonical pair with |exponent| <= 999, by string
    placement (no int conversion of a long mantissa)."""
    e = int(exponent)
    if e >= 0:
        return mantissa + "0" * e
    point = len(mantissa) + e
    if point > 0:
        return mantissa[:point] + "." + mantissa[point:]
    return "0." + "0" * -point + mantissa


def _scientific_past_999(match):
    """Early pass: claim only the forms whose canonical
    exponent is past +-999 (and zero mantissas past 999),
    sentinel-encoded; in-range forms keep their existing
    flow through every later pass untouched."""
    canon = _canonical_scientific(match.group(1), match.group(2))
    if canon is None:
        digits = match.group(2).lstrip("+-−").lstrip("0")
        return "0" if len(digits) > 3 else match.group(0)
    mantissa, exponent = canon
    if len(exponent.lstrip("-")) <= 3:
        return match.group(0)
    return f"{mantissa}e{exponent}".translate(_SCI_ENCODE)


def _scientific_skeleton(match):
    canon = _canonical_scientific(match.group(1), match.group(2))
    if canon is None:
        return "0"
    mantissa, exponent = canon
    if len(exponent.lstrip("-")) <= 3:
        return _expand_scientific(mantissa, exponent)
    # Past 999: the canonical spelling is the identity,
    # never expanded (1e100000 stays six characters of
    # exponent, not a hundred-thousand-digit integer).
    return f"{mantissa}e{exponent}".translate(_SCI_ENCODE)


# The plain expanded spelling past 999 (04:14 Dec 20).
# Scientific forms canonicalized since 02:44, but the
# same value spelled out -- 1 followed by 1000 zeros,
# 0. followed by 999 zeros and a 1, the thousands-
# grouped spelling -- stayed a thousand-digit identity
# that never matched 1e1000 / 1e-1000 / 1e1002 (probe:
# all 30 gate trials accepted, blocked member
# submitted). A plain or grouped integer/decimal token
# (optional ordinal suffix, which folds after a plain
# number since 03:44) whose canonical exponent is past
# +-999 claims early as the same sentinel token, before
# the composition loop in _normalize_numbers, so the
# 03:14/03:44 suffix/count/fraction compositions apply
# to it too (expanded dozen = 12e1000, expanded
# thousand = 1e1003, a percent composition landing
# past 999 still canonicalizes). A canonical exponent
# within +-999 returns the token untouched and keeps
# its existing plain flow exactly. Guards: a token
# joined straight onto a letter/digit/dot before it
# (a radix literal's digits, a joined label) or onto
# letters after it stays piecewise, except the joined
# percent/per-scale words that already fold after a
# plain number (1000percent, 1000ppm, 1000perthousand)
# and leave the composition to the sentinel loop;
# dotted chains (expanded.5.2) and malformed groups
# (expanded,05) stay piecewise. String arithmetic via
# _canonical_scientific, so a token with thousands of
# digits canonicalizes instead of hitting the
# int-conversion limit. An expanded denominator (1
# over the expanded spelling) stays distinct --
# residual.
_PLAIN_EXPANDED = re.compile(
    r"(?<![0-9a-z.])(?<!\d[,_'])"
    r"([0-9]{1,3}(?:[ ,_'][0-9]{3})+(?:\.[0-9]+)?"
    r"|[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
    r"((?:st|nd|rd|th)(?:s|ly)?)?"
    r"(?![0-9])(?!\.[0-9])(?![,_'][0-9])"
    r"(?!(?!(?:(?:percent|permille|permyriad"
    r"|per[ \-](?:cent|mille|myriad)"
    r"|(?:parts?)?per(?:thousand|million|billion"
    r"|trillion|quadrillion))s?"
    r"|ppt|ppm|ppb)(?![0-9a-z]))[a-z])")


def _plain_expanded_skeleton(match):
    if match.group(2) is not None:
        # An ordinal suffix joined onto a percent word
        # never folded after a plain number (1000thpercent
        # is a lookalike); leave the whole token spelled.
        rest = match.string[match.end():match.end() + 1]
        if rest.isalpha():
            return match.group(0)
    canon = _canonical_scientific(
        re.sub(r"[ ,_']", "", match.group(1)), "0")
    if canon is None:
        return match.group(0)
    mantissa, exponent = canon
    if len(exponent.lstrip("-")) <= 3:
        return match.group(0)
    return f"{mantissa}e{exponent}".translate(_SCI_ENCODE)


# Suffix/prefix-composed past-999 forms (03:14 Dec 20).
# The 02:44 sentinel claim left compositions piecewise:
# 1e1000% and %1e1000 normalized to plain 1e1000 (the
# sign dropped -- a false merge with a hundredfold
# value, and never 1e998), 1e1000 thousand stayed
# 1e1000-1000, never 1e1003, and 1e1000 percent /
# permille stayed words (probe: all 30 gate trials
# accepted, blocked member submitted). Every power-of-
# ten composition is an exact exponent shift on the
# sentinel token, so claim it there: percent/permille/
# per-ten-thousand signs suffix or prefix, a scale word
# (hundred..quadrillion), the percent/permille/
# permyriad words, and per-scale words/abbreviations.
# The loop composes chains (1e1000% thousand = 1e1001,
# 1e1000 thousand thousand = 1e1006); a shift landing
# back within +-999 stays sentinel until the final
# decode in _normalize_numbers expands it, so 1e1000%
# is one identity with the expanded 1e998. Guards keep
# modulo/chain lookalikes piecewise (1e1000%5, 1e1000%%,
# count %1e1000, %%1e1000) and joined letters words
# (1e1000thousand, 1e1000 thousandx) residual.
# Count-unit/fraction compositions (1e1000 dozen,
# 1e1000/10 -- mantissa rescalings, not exponent
# shifts) stayed piecewise until 03:44 Dec 20, when
# they began rescaling the mantissa exactly (see
# _SCI_COUNT below).
_SCI_SENTINEL = r"([\ue010-\ue019]+)\ue01a(\ue01b?[\ue010-\ue019]+)"
_SCI_SUFFIX = re.compile(
    _SCI_SENTINEL
    + r"(?:\s*([%\u066a\u2030\u2031])"
      r"(?![0-9%\u066a\u2030\u2031])"
      r"|[ \-]\ue032?(hundred|thousand|million|billion"
      r"|trillion|quadrillion)\ue033?(?![0-9a-z])"
      r"|[ \-]*(percent|per[ \-]+cent|permille"
      r"|per[ \-]+mille|permyriad|per[ \-]+myriad)s?"
      r"(?![0-9a-z%\u066a\u2030\u2031])"
      r"|[ \-]*(?:(?:parts?[ \-]*)?per[ \-]*"
      r"(thousand|million|billion|trillion|quadrillion)s?"
      r"|(ppt|ppm|ppb))"
      r"(?![0-9a-z%\u066a\u2030\u2031]))")
_SCI_PREFIX = re.compile(
    r"(?<![0-9.])([%\u066a\u2030\u0609\u2031\u060a])\s*"
    + _SCI_SENTINEL + r"(?![0-9a-z])(?!\.[0-9])")
_SCI_SIGN_SHIFTS = {"%": -2, "\u066a": -2, "\u2030": -3,
                    "\u0609": -3, "\u2031": -4, "\u060a": -4}
_SCI_SCALE_SHIFTS = {"hundred": 2, "thousand": 3,
                     "million": 6, "billion": 9,
                     "trillion": 12, "quadrillion": 15,
                     "ppt": 3, "ppm": 6, "ppb": 9}


def _sci_shifted(mantissa_text, exponent_text, delta):
    mantissa = "".join(_SCI_DECODE[ch] for ch in mantissa_text)
    exponent = "".join(_SCI_DECODE[ch] for ch in exponent_text)
    shifted = _shift_exponent(exponent, delta)
    return f"{mantissa}e{shifted}".translate(_SCI_ENCODE)


def _after_slash(match):
    # 05:14 Dec 20: a sentinel in denominator position
    # (right after a fraction slash) takes no composition
    # of its own -- the composition belongs to the whole
    # quotient, claimed by _SCI_DENOMINATOR below. Without
    # this, 1 over the expanded spelling followed by /2
    # first folded the denominator /2 and then read as
    # 1 over half the denominator, a different value.
    return match.string[:match.start()].rstrip().endswith(
        ("/", "\u2044", "\u2215", "\u00f7"))


def _sci_suffix_skeleton(match):
    if _after_slash(match):
        return match.group(0)
    (mantissa, exponent, sign, scale, word,
     per_scale, abbrev) = match.groups()
    if sign is not None:
        delta = _SCI_SIGN_SHIFTS[sign]
    elif scale is not None:
        delta = _SCI_SCALE_SHIFTS[scale]
    elif word is not None:
        delta = (-4 if "myriad" in word
                 else -3 if "mille" in word else -2)
    else:
        delta = -_SCI_SCALE_SHIFTS[per_scale or abbrev]
    return _sci_shifted(mantissa, exponent, delta)


def _sci_prefix_skeleton(match):
    if _after_slash(match):
        return match.group(0)
    # Same modulo guard as _prefix_arabic_percent_skeleton:
    # an ASCII sign right after an operand is modulo, not
    # a prefix percent; the Arabic signs claim outright.
    if match.group(1) in "%\u2030\u2031":
        before = match.string[:match.start()].rstrip()
        if before and (before[-1].isalnum()
                       or before[-1] in "._)]}%\u2030\u2031") \
                and not _PREFIX_PERCENT_TAIL.search(before):
            return match.group(0)
    return _sci_shifted(match.group(2), match.group(3),
                        _SCI_SIGN_SHIFTS[match.group(1)])


# Count-unit/fraction-composed past-999 forms (03:44
# Dec 20). The sentinel claim left mantissa compositions
# piecewise: 1e1000 dozen stayed 1e1000-12, never
# 12e1000, 1e1000 gross stayed 1e1000-144, and
# 1e1000/10 stayed 1e1000-10, never 1e999 (probe: all
# 30 gate trials accepted, blocked member submitted).
# A count unit multiplies the canonical mantissa by its
# exact value; a fraction slash or per-count-unit
# phrase divides it, claimed only when the quotient is
# an exact terminating decimal -- the denominator's
# non-2/5 part must divide the mantissa exactly
# (3e1000/12 = 25e998), else the form stays piecewise
# (1e1000/3, 1e1000 per dozen have no finite decimal
# mantissa, so no canonical spelling to merge into).
# String arithmetic throughout, so a mantissa with
# thousands of digits rescales instead of hitting the
# int-conversion limit; the denominator is capped at
# 15 digits, past which the form stays piecewise.
# Guards keep plurals/lookalikes (dozens, dozenx),
# joined letters (1e1000dozen), a zero denominator,
# and a trailing remainder (1e1000 dozen and one --
# the dozen folds, the remainder stays distinct)
# piecewise. The _normalize_numbers loop composes
# chains with the 03:14 shifts (1e1000 dozen thousand
# = 12e1003, 1e1000/10/2 = 5e998).
_SCI_COUNT_UNIT = (
    r"(?:baker['\u2019]?s?[ \-]*dozen"
    r"|(?:small|great)[ \-]*gross"
    r"|dozen|gross|score|pair|century|myriad)")
_SCI_COUNT = re.compile(
    _SCI_SENTINEL + r"[ \-](" + _SCI_COUNT_UNIT
    + r")(?![0-9a-z])")
_SCI_PER_COUNT = re.compile(
    _SCI_SENTINEL
    + r"[ \-]*(?:parts?[ \-]*)?per[ \-]+("
    + _SCI_COUNT_UNIT + r")(?![0-9a-z%\u066a\u2030\u2031])")
_SCI_FRACTION = re.compile(
    _SCI_SENTINEL
    + r"\s*[/\u2044\u2215\u00f7]\s*([0-9]+)"
    + r"(?![0-9a-z])(?!\.[0-9])")
_SCI_COUNT_VALUES = {"dozen": 12, "gross": 144,
                     "score": 20, "pair": 2,
                     "century": 100, "myriad": 10000}


def _sci_count_value(unit):
    words = re.findall(r"[a-z]+", unit)
    if "baker" in words:
        return 13
    if "great" in words:
        return 1728
    return _SCI_COUNT_VALUES[words[-1]]


def _mul_small(digits, factor):
    carry = 0
    out = []
    for ch in reversed(digits):
        carry, rem = divmod(int(ch) * factor + carry, 10)
        out.append(str(rem))
    while carry:
        carry, rem = divmod(carry, 10)
        out.append(str(rem))
    return "".join(reversed(out)).lstrip("0") or "0"


def _sci_rescaled(mantissa_text, exponent_text,
                  numerator, denominator):
    """Sentinel token for mantissa * numerator /
    denominator at the same exponent, canonicalized,
    or None when the quotient does not terminate."""
    mantissa = "".join(
        _SCI_DECODE[ch] for ch in mantissa_text)
    exponent = "".join(
        _SCI_DECODE[ch] for ch in exponent_text)
    rest, twos, fives = denominator, 0, 0
    while rest % 2 == 0:
        rest //= 2
        twos += 1
    while rest % 5 == 0:
        rest //= 5
        fives += 1
    if rest > 1:
        quotient, carry = [], 0
        for ch in mantissa:
            carry, rem = divmod(carry * 10 + int(ch), rest)
            quotient.append(str(carry))
            carry = rem
        if carry:
            return None
        mantissa = "".join(quotient).lstrip("0") or "0"
    places = max(twos, fives)
    factor = (numerator * 2 ** (places - twos)
              * 5 ** (places - fives))
    mantissa = _mul_small(mantissa, factor)
    stripped = mantissa.rstrip("0")
    delta = (len(mantissa) - len(stripped)) - places
    shifted = _shift_exponent(exponent, delta)
    return f"{stripped}e{shifted}".translate(_SCI_ENCODE)


# Non-terminating quotients past the float range
# (06:14 Dec 20). Earlier residuals were checked first
# and skipped honestly, as at 05:44; a hex-float
# effective exponent past +-3999 is exact but matching
# its plain expanded spelling needs the bounded
# expansion capped at 04:44, and a compact dyadic
# identity would have to re-claim every plain and
# scientific spelling of the same value -- a separate
# redesign. A non-terminating quotient needs no
# expansion: its reduced rational A e E / B (B coprime
# to 10, A coprime to B, common powers of ten folded
# into E) is one exact compact reading. Before, the
# past-999 forms stayed piecewise (2e1000/6 never
# matched 1e1000/3, 1 over 3e-1000 never matched
# either, dozen/percent/per-pair composed on the
# denominator piece alone, 1e1000 per dozen stayed
# spelled), the in-range spellings past the float
# range crashed normalization outright (1e400/3,
# 1e998/3, 1e400 per dozen, 1e400 1/3 raised
# OverflowError from the float skeleton), and the
# tiny spellings underflowed to a false 0 (1e-400/3,
# 1e-999/3). Now a non-terminating quotient whose
# magnitude is past the float range claims its exact
# rational as a sentinel token (slash sentinel-encoded
# too, decoded at the end of _normalize_numbers), in
# the composition loop, so percent/scale/count/
# per-count/fraction compositions rescale it exactly
# with plain precedence (1e1000/3 dozen = 4e1000, as
# 1/3 dozen = 4); a composition landing back within
# the float range spells the float skeleton the plain
# spelling claims, and one landing terminating claims
# the decimal sentinel. Within the float range the
# plain fraction keeps its float skeleton exactly as
# before (1/3, 1e308/3), so the vulgar-fraction
# spelling still merges. Bounded: a canonical A or B
# past 2000 digits, or both operand exponents past
# 15 digits, stays piecewise. 06:44 Dec 20: a
# non-terminating quotient/sum within the float
# range in sentinel spelling (1e1000/3e1000,
# 1 1e1000/3e1000) claims the same token even
# in-range, so compositions rescale it exactly and
# an unconsumed token decodes to the float skeleton
# the plain spelling claims (1/3, 1 1/3); a vulgar
# numerator, an in-range slash chain, and a
# rational in denominator or mixed-whole position
# stay distinct -- residual.
_RAT_SENTINEL = (
    r"([\ue010-\ue019]+)\ue01a"
    r"(\ue01b?[\ue010-\ue019]+)\ue01c"
    r"([\ue010-\ue019]+)")
_RAT_SUFFIX = re.compile(
    _RAT_SENTINEL
    + r"(?:\s*([%\u066a\u2030\u2031])"
      r"(?![0-9%\u066a\u2030\u2031])"
      r"|[ \-]\ue032?(hundred|thousand|million|billion"
      r"|trillion|quadrillion)\ue033?(?![0-9a-z])"
      r"|[ \-]*(percent|per[ \-]+cent|permille"
      r"|per[ \-]+mille|permyriad|per[ \-]+myriad)s?"
      r"(?![0-9a-z%\u066a\u2030\u2031])"
      r"|[ \-]*(?:(?:parts?[ \-]*)?per[ \-]*"
      r"(thousand|million|billion|trillion|quadrillion)s?"
      r"|(ppt|ppm|ppb))"
      r"(?![0-9a-z%\u066a\u2030\u2031]))")
_RAT_PREFIX = re.compile(
    r"(?<![0-9.])([%\u066a\u2030\u0609\u2031\u060a])\s*"
    + _RAT_SENTINEL + r"(?![0-9a-z])(?!\.[0-9])")
_RAT_COUNT = re.compile(
    _RAT_SENTINEL + r"[ \-](" + _SCI_COUNT_UNIT
    + r")(?![0-9a-z])")
_RAT_PER_COUNT = re.compile(
    _RAT_SENTINEL
    + r"[ \-]*(?:parts?[ \-]*)?per[ \-]+("
    + _SCI_COUNT_UNIT + r")(?![0-9a-z%\u066a\u2030\u2031])")
_RAT_FRACTION = re.compile(
    _RAT_SENTINEL
    + r"\s*[/\u2044\u2215\u00f7]\s*([0-9]+)"
    + r"(?![0-9a-z])(?!\.[0-9])")
# 07:44 Dec 20: a rational token over a spelled
# per-divisor (one third per two, one third per one
# third): _fold_number_words emits that divisor as
# the \ue001 exact-value sentinel, which only a digit
# numerator consumed before, so the spelled numerator
# rescaled its float skeleton (or stayed piecewise).
# An attached minus is the numerator sign the words
# pass emitted (minus one third); it cancels a
# negative divisor exactly.
_RAT_PER_DIVISOR = re.compile(
    r"(-?)" + _RAT_SENTINEL
    + r"[ \-]*(?:parts?[ \-]*)?per[ \-]+"
      r"\ue001(-?[0-9]+):([0-9]+)\ue001"
      r"(?![0-9a-z%\u066a\u2030\u2031])")
# 09:14 Dec 20: the decimal sentinel token over the
# same spelled per-divisor (1/3 dozen per two is 2,
# 1e1000 per two is 5e999): the rational token had
# its consumer above since 07:44, the decimal token
# had none, so once the words pass recognizes a
# sentinel numerator and emits the exact divisor,
# this pass rescales it -- terminating to the
# decimal token, non-terminating to the rational
# token, bounded as at 06:14.
_SCI_PER_DIVISOR = re.compile(
    r"(-?)" + _SCI_SENTINEL
    + r"[ \-]*(?:parts?[ \-]*)?per[ \-]+"
      r"\ue001(-?[0-9]+):([0-9]+)\ue001"
      r"(?![0-9a-z%\u066a\u2030\u2031])")
_RAT_ENCODE = {**_SCI_ENCODE, ord("/"): "\ue01c"}
# A float skeleton a rational composition used to
# land on within the float range, sentinel-encoded
# so the scientific pass could not expand it into
# digits the plain spelling never claims. 08:44 Dec
# 20: _rat_rescaled no longer emits it (the rational
# token stays rational so compositions chain); the
# decode at the end of _normalize_numbers remains
# for any such sentinel already in the text.
_FLOAT_ENCODE = str.maketrans(
    {**{str(d): chr(0xE020 + d) for d in range(10)},
     "e": "\ue02a", ".": "\ue02b",
     "+": "\ue02c", "-": "\ue02d"})
_FLOAT_DECODE = {chr(0xE020 + d): str(d) for d in range(10)}
_FLOAT_DECODE.update({"\ue02a": "e", "\ue02b": ".",
                      "\ue02c": "+", "\ue02d": "-"})


def _rational_canonical(num_mantissa, num_exponent,
                        den_mantissa, den_exponent):
    """(A, E, B, magnitude) for the exact rational
    num_mantissa * 10**num_exponent /
    (den_mantissa * 10**den_exponent), reduced to
    A e E / B with B coprime to 10 and A coprime to
    B, or None when the value terminates, an operand
    mantissa runs past 2000 digits, both exponents
    run past 15 digits, or the canonical A or B runs
    past 2000 digits. Magnitude is E + digits(A) -
    digits(B), or None when E itself is huge."""
    if len(num_mantissa) > 2000 \
            or len(den_mantissa) > 2000:
        return None
    exponent0 = _exponent_difference(
        num_exponent, den_exponent, 0)
    if exponent0 is None:
        return None
    a, b = int(num_mantissa), int(den_mantissa)
    if not a or not b:
        return None
    common = _gcd(a, b)
    a //= common
    b //= common

    def strip(n, prime):
        count = 0
        while n % prime == 0:
            n //= prime
            count += 1
        return count, n

    a_twos, a = strip(a, 2)
    a_fives, a = strip(a, 5)
    b_twos, b = strip(b, 2)
    b_fives, b = strip(b, 5)
    if b == 1:
        return None  # terminating: existing paths claim it
    v_twos = a_twos - b_twos
    v_fives = a_fives - b_fives
    exponent = _shift_exponent(
        exponent0, min(v_twos, v_fives))
    if v_twos > v_fives:
        a *= 2 ** (v_twos - v_fives)
    elif v_fives > v_twos:
        a *= 5 ** (v_fives - v_twos)
    if len(str(a)) > 2000 or len(str(b)) > 2000:
        return None
    magnitude = (
        None if len(exponent.lstrip("-")) > 4
        else int(exponent) + len(str(a)) - len(str(b)))
    return str(a), exponent, str(b), magnitude


def _rational_claim(num_mantissa, num_exponent,
                    den_mantissa, den_exponent,
                    allow_in_range=False):
    """Sentinel rational token, or None when the
    quotient terminates, is bounded out, or lands
    within the float range (magnitude within +-308),
    where the plain float skeleton is the identity.
    06:44: allow_in_range claims the token anyway for
    a sentinel-spelled quotient/sum landing within
    the float range, so the rational compositions
    rescale it exactly and an unconsumed token
    decodes to the float skeleton the plain spelling
    claims (see _rat_decode in _normalize_numbers)."""
    canon = _rational_canonical(
        num_mantissa, num_exponent,
        den_mantissa, den_exponent)
    if canon is None:
        return None
    magnitude = canon[3]
    if not allow_in_range and magnitude is not None \
            and -308 <= magnitude <= 308:
        return None
    return f"{canon[0]}e{canon[1]}/{canon[2]}".translate(
        _RAT_ENCODE)


def _rat_rescaled(a_text, e_text, b_text,
                  numerator, denominator, shift=0):
    """Rational token times numerator/denominator *
    10**shift, canonicalized: a rational sentinel, a
    decimal sentinel when the result terminates, or
    None when bounded out. 08:44 Dec 20: a result
    landing within the float range stays the rational
    sentinel instead of spelling the float skeleton,
    so a chained second composition rescales it
    exactly (1/3% dozen is 0.04, 1/3 per pair percent
    is 1/600, one third percent dozen is 0.04);
    before, the float skeleton (sentinel-encoded)
    blocked every later composition and the chain
    stayed piecewise. An unconsumed token still
    decodes to the float skeleton the plain spelling
    claims (see _rat_decode), and a terminating
    result still claims the decimal sentinel, whose
    own compositions already chained."""
    a = int("".join(_SCI_DECODE[ch] for ch in a_text))
    exponent = "".join(
        _SCI_DECODE[ch] for ch in e_text)
    b = int("".join(_SCI_DECODE[ch] for ch in b_text))
    a *= numerator
    b *= denominator
    exponent = _shift_exponent(exponent, shift)
    if len(str(a)) > 2000 or len(str(b)) > 2000:
        return None
    canon = _rational_canonical(
        str(a), exponent, str(b), "0")
    if canon is not None:
        return f"{canon[0]}e{canon[1]}/{canon[2]}" \
            .translate(_RAT_ENCODE)
    # Terminating (or bounded): claim the exact
    # decimal sentinel only when it really terminates.
    common = _gcd(a, b)
    a //= common
    b //= common
    rest, twos, fives = b, 0, 0
    while rest % 2 == 0:
        rest //= 2
        twos += 1
    while rest % 5 == 0:
        rest //= 5
        fives += 1
    if rest != 1:
        return None  # bounded out, stays piecewise
    places = max(twos, fives)
    mantissa = str(a * 2 ** (places - twos)
                   * 5 ** (places - fives))
    stripped = mantissa.rstrip("0")
    shifted = _shift_exponent(
        exponent, (len(mantissa) - len(stripped)) - places)
    return f"{stripped}e{shifted}".translate(_SCI_ENCODE)


def _rat_suffix_skeleton(match):
    if _after_slash(match):
        return match.group(0)
    (a, exponent, b, sign, scale, word,
     per_scale, abbrev) = match.groups()
    if sign is not None:
        delta = _SCI_SIGN_SHIFTS[sign]
    elif scale is not None:
        delta = _SCI_SCALE_SHIFTS[scale]
    elif word is not None:
        delta = (-4 if "myriad" in word
                 else -3 if "mille" in word else -2)
    else:
        delta = -_SCI_SCALE_SHIFTS[per_scale or abbrev]
    rescaled = _rat_rescaled(a, exponent, b, 1, 1, delta)
    return match.group(0) if rescaled is None else rescaled


def _rat_prefix_skeleton(match):
    if _after_slash(match):
        return match.group(0)
    if match.group(1) in "%\u2030\u2031":
        before = match.string[:match.start()].rstrip()
        if before and (before[-1].isalnum()
                       or before[-1] in "._)]}%\u2030\u2031") \
                and not _PREFIX_PERCENT_TAIL.search(before):
            return match.group(0)
    rescaled = _rat_rescaled(
        match.group(2), match.group(3), match.group(4),
        1, 1, _SCI_SIGN_SHIFTS[match.group(1)])
    return match.group(0) if rescaled is None else rescaled


def _rat_count_skeleton(match):
    if _after_slash(match):
        return match.group(0)
    rescaled = _rat_rescaled(
        match.group(1), match.group(2), match.group(3),
        _sci_count_value(match.group(4)), 1)
    return match.group(0) if rescaled is None else rescaled


def _rat_per_count_skeleton(match):
    if _after_slash(match):
        return match.group(0)
    rescaled = _rat_rescaled(
        match.group(1), match.group(2), match.group(3),
        1, _sci_count_value(match.group(4)))
    return match.group(0) if rescaled is None else rescaled


def _per_divisor_prefix(match, sign, divisor_num):
    # 09:14 Dec 20: a hyphen right after an
    # alphanumeric is a separator (seed-1000/3 per
    # minus two), not the numerator sign -- consuming
    # it as the sign cancelled a negative divisor
    # and ate the separator (seed166-..., never
    # seed-166-...). Keep it, and let the divisor
    # sign alone decide the result sign.
    if sign and match.start() \
            and match.string[match.start() - 1].isalnum():
        return "--" if divisor_num < 0 else "-"
    negative = bool(sign) != (divisor_num < 0)
    return "-" if negative else ""


def _rat_per_divisor_skeleton(match):
    if _after_slash(match):
        return match.group(0)
    sign, a, exponent, b, num, den = match.groups()
    divisor_num, divisor_den = int(num), int(den)
    if not divisor_num or not divisor_den:
        return match.group(0)  # zero divisor, piecewise
    rescaled = _rat_rescaled(
        a, exponent, b, divisor_den, abs(divisor_num))
    if rescaled is None:
        return match.group(0)
    return _per_divisor_prefix(
        match, sign, divisor_num) + rescaled


def _sci_per_divisor_skeleton(match):
    if _after_slash(match):
        return match.group(0)
    sign, mantissa, exponent, num, den = match.groups()
    if len(num.lstrip("-")) > 2000 or len(den) > 2000:
        return match.group(0)  # bounded, piecewise
    divisor_num, divisor_den = int(num), int(den)
    if not divisor_num or not divisor_den:
        return match.group(0)  # zero divisor, piecewise
    rescaled = _sci_rescaled(
        mantissa, exponent,
        divisor_den, abs(divisor_num))
    if rescaled is None:
        # Non-terminating (or bounded): claim the
        # exact rational token, as the per-count
        # pass does at 06:14; an unconsumed token
        # decodes to the float skeleton in range.
        decoded = "".join(
            _SCI_DECODE[ch] for ch in mantissa)
        if len(decoded) > 2000:
            return match.group(0)
        canon = _rational_canonical(
            str(int(decoded) * divisor_den),
            "".join(_SCI_DECODE[ch] for ch in exponent),
            str(abs(divisor_num)), "0")
        if canon is None:
            return match.group(0)
        rescaled = f"{canon[0]}e{canon[1]}/{canon[2]}" \
            .translate(_RAT_ENCODE)
    return _per_divisor_prefix(
        match, sign, divisor_num) + rescaled


def _rat_fraction_skeleton(match):
    if _after_slash(match):
        return match.group(0)
    digits = match.group(4)
    if len(digits) > 15 or not int(digits):
        return match.group(0)
    rescaled = _rat_rescaled(
        match.group(1), match.group(2), match.group(3),
        1, int(digits))
    return match.group(0) if rescaled is None else rescaled


def _sci_count_skeleton(match):
    if _after_slash(match):
        return match.group(0)
    return _sci_rescaled(
        match.group(1), match.group(2),
        _sci_count_value(match.group(3)), 1)


def _sci_per_count_skeleton(match):
    if _after_slash(match):
        return match.group(0)
    unit = _sci_count_value(match.group(3))
    rescaled = _sci_rescaled(
        match.group(1), match.group(2), 1, unit)
    if rescaled is not None:
        return rescaled
    # 06:14: a non-terminating per-count quotient past
    # the float range claims its exact rational.
    mantissa = "".join(
        _SCI_DECODE[ch] for ch in match.group(1))
    exponent = "".join(
        _SCI_DECODE[ch] for ch in match.group(2))
    rational = _rational_claim(
        mantissa, exponent, str(unit), "0")
    return match.group(0) if rational is None else rational


def _sci_fraction_skeleton(match):
    if _after_slash(match):
        return match.group(0)
    digits = match.group(3)
    if len(digits) > 15 or not int(digits):
        return match.group(0)
    rescaled = _sci_rescaled(
        match.group(1), match.group(2), 1, int(digits))
    if rescaled is not None:
        return rescaled
    # 06:14: a non-terminating sentinel quotient past
    # the float range claims its exact rational.
    mantissa = "".join(
        _SCI_DECODE[ch] for ch in match.group(1))
    exponent = "".join(
        _SCI_DECODE[ch] for ch in match.group(2))
    rational = _rational_claim(
        mantissa, exponent, digits, "0")
    return match.group(0) if rational is None else rational


# Expanded-denominator fractions (05:14 Dec 20). The
# plain expanded spelling canonicalized since 04:14,
# but a fraction over it stayed piecewise: 1 over the
# expanded 1e1000 normalized as 1-1e1000, never
# 1e-1000, 1 over the expanded 1e-1000 never matched
# 1e1000, the expanded spelling over itself was not
# 1, and 1 over 25 followed by 999 zeros (canonical
# exponent 999, so no sentinel claim) spelled its
# quotient out instead of matching 4e-1001 -- while
# 1 over 3 followed by 999 zeros folded through the
# plain fraction pass to 0, a false merge (probe: all
# 30 gate trials accepted, blocked member submitted).
# A fraction whose denominator is the expanded
# spelling (a plain/grouped token past 999 digits, or
# the same sentinel value in scientific/hex spelling)
# or a scientific denominator whose quotient lands
# past +-999 claims its exact quotient as the same
# sentinel token when the quotient terminates, before
# the composition loop in _normalize_numbers, so the
# 03:14/03:44 compositions apply to the quotient
# with plain precedence (1 over expanded dozen =
# 12e-1000 and percent = 1e-1002, as 1/1000 dozen =
# 0.012 and 1/1000% = 0.00001). A non-terminating
# quotient stays piecewise with both operands
# sentinel-encoded (never the float-underflow 0, and
# no later pass can claim it); slash chains, a signed
# or bare-decimal denominator, joined letters, and a
# dotted tail stay piecewise, as plain fractions do.
# Bounded: a mantissa past 2000 digits, or both
# exponents past 15 digits, stays piecewise.
def _operand_canonical(kind, text):
    """(mantissa, exponent, digit count) or None for a
    zero operand, from a sentinel/scientific/plain
    fraction operand spelling."""
    if kind == "sent":
        spelled = "".join(_SCI_DECODE[ch] for ch in text)
        mantissa, _, exponent = spelled.partition("e")
        return mantissa, exponent, len(mantissa)
    if kind == "sci":
        mantissa, _, exponent = text.partition("e")
        canon = _canonical_scientific(mantissa, exponent)
        if canon is None:
            return None
        return canon[0], canon[1], len(
            re.sub(r"[^0-9]", "", mantissa))
    digits = re.sub(r"[ ,_']", "", text)
    canon = _canonical_scientific(digits, "0")
    if canon is None:
        return None
    return canon[0], canon[1], len(
        re.sub(r"[^0-9]", "", digits))


def _operand_pattern(prefix):
    return (
        r"(?:(?P<" + prefix + r"_sent>" + _SCI_SENTINEL + r")"
        r"|(?P<" + prefix
        + r"_sci>(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
          r"e[+\-\u2212]?[0-9]+)"
        r"|(?P<" + prefix
        + r"_plain>[0-9]{1,3}(?:[ ,_'][0-9]{3})+"
          r"(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?"
          r"|\.[0-9]+))")


# 07:14 Dec 20: a scale-word tail after the
# denominator binds the denominator in the plain flow
# (1/3 thousand is 1/3000, chained hundred thousand
# likewise), so the denominator/mixed passes capture
# it: a plain/scientific non-terminating quotient
# claims it into the denominator exponent exactly,
# while a sentinel-spelled quotient re-appends it so
# the scale composition applies to the quotient, as
# at 06:44 (1e1000/3e1000 thousand is 1000/3).
_SCALE_TAIL = (
    r"(?:[ \-](?:hundred|thousand|million|billion"
    r"|trillion|quadrillion)(?![0-9a-z]))+")


def _scale_tail_shift(tail):
    return sum(_SCI_SCALE_SHIFTS[word] for word in
               re.findall(r"[a-z]+", tail or ""))


# A spelled/ordinal/radix whole before a plain
# fraction is a mixed sum in the plain flow (one 1/3
# is 1 1/3, first 1/3 and 1st 1/3 and 0x1 1/3
# likewise), and per plus a fraction is a divisor
# (480 per 1/3 is 1440); claiming the quotient token
# there would split the sum/divisor, so those keep
# their plain flow exactly.
_NUMBERISH_BEFORE = {
    "zero", "one", "two", "three", "four", "five",
    "six", "seven", "eight", "nine", "ten", "eleven",
    "twelve", "thirteen", "fourteen", "fifteen",
    "sixteen", "seventeen", "eighteen", "nineteen",
    "twenty", "thirty", "forty", "fifty", "sixty",
    "seventy", "eighty", "ninety", "hundred",
    "thousand", "million", "billion", "trillion",
    "quadrillion", "dozen", "gross", "score", "pair",
    "century", "myriad", "zeroth", "first", "second",
    "third", "fourth", "fifth", "sixth", "seventh",
    "eighth", "ninth", "tenth", "eleventh", "twelfth",
    "thirteenth", "fourteenth", "fifteenth",
    "sixteenth", "seventeenth", "eighteenth",
    "nineteenth", "twentieth", "thirtieth",
    "fortieth", "fiftieth", "sixtieth", "seventieth",
    "eightieth", "ninetieth", "hundredth",
    "thousandth", "millionth", "billionth",
    "trillionth", "quadrillionth", "half", "halves",
    "quarter", "quarters", "per", "minus",
    "plus", "negative",
}


def _preceded_by_numberish(match):
    before = match.string[:match.start()].rstrip()
    if not before:
        return False
    if re.search(r"(?:[0-9]+(?:st|nd|rd|th)(?:s|ly)?"
                 r"|0[xbo][0-9a-f]+|[0-9]+)-?$", before):
        # A digit whole the mixed pass declined (a
        # spelled whole before it) is still a whole.
        return True
    # A signed divisor/whole (480 per -1/24, 480 per
    # minus 1/24) keeps the same plain precedence.
    before = re.sub(r"\s*[+\-\u2212]\s*$", "", before)
    word = re.search(r"([a-z]+)-?$", before)
    if word and word.group(1) in (
            "minus", "plus", "negative"):
        # 09:44 Dec 20: a sign word alone is no whole
        # or divisor consumer -- it only kept the
        # quotient from claiming the rational token,
        # so a composition after it rescaled the float
        # skeleton (minus 1000/3% was
        # minus-3.333333333333333, never minus 10/3;
        # minus 1 thousand/3% and minus 1 1/3% likewise
        # through the scale-numerator and mixed-sum
        # passes). Claim the token and let the sign
        # word stay literal, exactly as the plain
        # quotient spelling keeps it. Only a sign word
        # right after "per" keeps the plain flow, so
        # the per-signed-fraction divisor consumer
        # still sees its fraction (480 per minus 1/3
        # is 1440, 480 per minus 1000/3 is 1.44).
        head = before[:word.start()].rstrip(" \t\r\n-_")
        head_word = re.search(r"([a-z]+)$", head)
        return bool(head_word
                    and head_word.group(1) == "per")
    return bool(word
                and word.group(1) in _NUMBERISH_BEFORE)


# 01:14 Dec 21: a signed plain digit denominator
# claims the same token (500/-3, 500/+3, a minus
# word reaching the second loop as 500/-3), so a
# composition rescales it exactly (1/-3% is
# -1/300, 500/-3 dozen is -2000) and a terminating
# quotient claims the decimal sentinel, as its
# unsigned spelling's plain flow claims the exact
# value; before, the signed denominator stayed
# piecewise (500-3, 1/-0.03, 500/-36). Only a plain
# digit denominator claims the sign: a signed
# scientific/sentinel denominator (1/-3e1000), a
# bare-decimal denominator (500/-.5), a signed
# zero, a double sign or en-dash lookalike, and a
# slash chain stay distinct, and a per-divisor or
# mixed whole before it keeps its plain flow (the
# words pass claims per 1000/-3 exactly; 1 1/-2
# stays piecewise).
_SCI_DENOMINATOR = re.compile(
    r"(?<![0-9./\u2044\u2215\u00f7])(?<!\d[,_'])"
    + _operand_pattern("n")
    + r"\s*[/\u2044\u2215\u00f7]\s*"
    r"(?P<d_sign>[+\-\u2212])?\s*"
    + _operand_pattern("d")
    + r"(?![0-9a-z\ue010-\ue01b])(?!\.[0-9])"
      r"(?![,_'][0-9])"
      r"(?!\s*[/\u2044\u2215\u00f7]\s*"
      r"(?:[0-9]|[\ue010-\ue019]))"
    + r"(?P<d_scale>" + _SCALE_TAIL + r")?")


def _exponent_difference(num_exp, den_exp, delta):
    """num_exp - den_exp + delta as a canonical signed
    decimal string, or None when both exponents run
    past 15 digits (bounded, stays piecewise)."""
    if len(den_exp.lstrip("-")) <= 15:
        return _shift_exponent(num_exp, delta - int(den_exp))
    if len(num_exp.lstrip("-")) <= 15:
        shifted = _shift_exponent(
            den_exp, delta - int(num_exp))
        return shifted[1:] if shifted[:1] == "-" \
            else "-" + shifted
    return None


def _sci_denominator_skeleton(match):
    groups = match.groupdict()
    sides = []
    for prefix in ("n", "d"):
        for kind in ("sent", "sci", "plain"):
            text = groups[f"{prefix}_{kind}"]
            if text is not None:
                sides.append((kind, text))
                break
    (num_kind, num_text), (den_kind, den_text) = sides
    num = _operand_canonical(num_kind, num_text)
    den = _operand_canonical(den_kind, den_text)
    if den is None:
        return match.group(0)  # zero denominator, as plain
    # 01:14 Dec 21: the denominator sign, claimed
    # only for a plain digit denominator (see
    # _SCI_DENOMINATOR above); every other signed
    # form keeps its piecewise fold.
    d_sign = groups.get("d_sign")
    if d_sign is not None and (
            den_kind != "plain"
            or not den_text[:1].isdigit()
            or re.match(
                r"\s*[/\u2044\u2215\u00f7]"
                r"\s*[+\-\u2212]?[0-9]",
                match.string[match.end():])):
        return match.group(0)
    if d_sign is not None \
            and _preceded_by_numberish(match):
        return match.group(0)
    sign = "-" if d_sign in ("-", "\u2212") else ""
    tail = groups.get("d_scale") or ""
    # Claim only the expanded/sentinel denominator, or
    # a scientific denominator whose quotient lands
    # past +-999; every other terminating fraction
    # keeps its existing plain flow untouched. 07:14:
    # a non-terminating quotient claims in every
    # spelling (see below).
    claim = den_kind == "sent" or (
        den_kind == "plain" and den[2] > 999)
    sentinel_spelled = (
        num_kind == "sent" or claim
        or (num_kind == "plain" and num is not None
            and num[2] > 999))
    if num is None:
        return "0" + tail if claim or den_kind == "sci" \
            or d_sign is not None \
            else match.group(0)
    exponent = _exponent_difference(num[1], den[1], 0)
    piecewise = sign + (
        f"{num[0]}e{num[1]}/{den[0]}e{den[1]}"
        .translate(_SCI_ENCODE))
    if exponent is None or len(num[0]) > 2000 \
            or len(den[0]) > 2000:
        # Bounded: piecewise only where the claim
        # applies; a scientific denominator past the
        # bound keeps its existing plain flow.
        return piecewise + tail if claim \
            else match.group(0)
    num_mantissa, den_mantissa = int(num[0]), int(den[0])
    common = _gcd(num_mantissa, den_mantissa)
    num_mantissa //= common
    den_mantissa //= common
    rest, twos, fives = den_mantissa, 0, 0
    while rest % 2 == 0:
        rest //= 2
        twos += 1
    while rest % 5 == 0:
        rest //= 5
        fives += 1
    if rest != 1:
        # 06:14: a non-terminating quotient past the
        # float range claims its exact rational,
        # whatever spelling the operands took (the
        # in-range scientific/plain spellings crashed
        # the float skeleton, the tiny ones underflowed
        # to 0). 06:44: within the float range a
        # sentinel-spelled quotient (either operand
        # the past-+-999 sentinel token, expanded
        # spellings included) claims the same token,
        # so 1e1000/3e1000 is 1/3, not piecewise.
        # 07:14: a plain/scientific in-range quotient
        # claims the same token too -- its plain flow
        # folded to the float skeleton first and a
        # composition rescaled the float (1/3% never
        # matched 1/300, 1/3 per pair was not 1/6),
        # and a magnitude-308 quotient past the float
        # max (999e308/101) crashed outright. A scale
        # tail binds the plain denominator exactly
        # (1/3 thousand is 1/3000); a sentinel tail
        # re-appends and composes on the quotient, as
        # at 06:44. A spelled/ordinal/radix whole or
        # a per-fraction divisor keeps plain flow.
        shift = 0 if sentinel_spelled \
            else _scale_tail_shift(tail)
        den_exponent = _shift_exponent(den[1], shift) \
            if shift else den[1]
        canon = _rational_canonical(
            num[0], num[1], den[0], den_exponent)
        if canon is not None:
            magnitude = canon[3]
            in_range = magnitude is not None \
                and -308 <= magnitude <= 308
            if sentinel_spelled or not in_range \
                    or not _preceded_by_numberish(match):
                token = f"{canon[0]}e{canon[1]}/{canon[2]}" \
                    .translate(_RAT_ENCODE)
                return sign + token + (tail
                                       if sentinel_spelled
                                       else "")
            return match.group(0)
        # Non-terminating: piecewise, never the plain
        # fraction pass's float-underflow 0 -- but only
        # where the claim applies (an expanded/sentinel
        # denominator, or a scientific denominator whose
        # quotient magnitude lands past +-999).
        magnitude = int(exponent) + len(num[0]) - len(den[0]) \
            if len(exponent.lstrip("-")) <= 15 else None
        if claim or (den_kind == "sci" and magnitude is not None
                     and not -998 <= magnitude <= 999):
            return piecewise + tail
        if den_kind == "sci" and magnitude is None:
            return piecewise + tail
        return match.group(0)
    places = max(twos, fives)
    mantissa = str(num_mantissa
                   * 2 ** (places - twos)
                   * 5 ** (places - fives))
    stripped = mantissa.rstrip("0")
    exponent = _exponent_difference(
        num[1], den[1],
        (len(mantissa) - len(stripped)) - places)
    if exponent is None:
        return piecewise + tail if claim \
            else match.group(0)
    if not claim and d_sign is None \
            and len(exponent.lstrip("-")) <= 3:
        # A scientific denominator whose quotient lands
        # within +-999 keeps its existing plain flow.
        return match.group(0)
    if d_sign is not None and re.match(
            r"[ \-](?:half|halves|third|thirds|quarter"
            r"|quarters|fourth|fourths|fifth|fifths"
            r"|sixth|sixths|seventh|sevenths|eighth"
            r"|eighths|ninth|ninths|tenth|tenths"
            r"|eleventh|elevenths|twelfth|twelfths"
            r"|thirteenth|thirteenths|fourteenth"
            r"|fourteenths|fifteenth|fifteenths"
            r"|sixteenth|sixteenths|seventeenth"
            r"|seventeenths|eighteenth|eighteenths"
            r"|nineteenth|nineteenths|twentieth"
            r"|twentieths|thirtieth|thirtieths"
            r"|fortieth|fortieths|fiftieth|fiftieths"
            r"|sixtieth|sixtieths|seventieth"
            r"|seventieths|eightieth|eightieths"
            r"|ninetieth|ninetieths|hundredth"
            r"|hundredths|thousandth|thousandths"
            r"|millionth|millionths|billionth"
            r"|billionths|trillionth|trillionths"
            r"|quadrillionth|quadrillionths)"
            r"(?![0-9a-z])",
            match.string[match.end():]):
        # 01:14 Dec 21: a denominator word after a
        # terminating signed fraction binds the
        # denominator in the words pass (3/-4
        # quarters is -3, as 3/4 quarters is 3);
        # claiming the sentinel here would strand
        # the word, so keep the plain flow and let
        # the late fraction claim the bound form.
        return match.group(0)
    return sign + f"{stripped}e{exponent}".translate(
        _SCI_ENCODE) + tail


# Mixed sum over an expanded denominator (05:44
# Dec 20). The expanded denominator claimed its
# quotient since 05:14, but a mixed sum over it
# stayed piecewise: 1 1 over the expanded 1e1000
# normalized as 1-1e-1000, never the expanded
# decimal 1.000...001; 1 1 over the expanded
# 1e-1000 never matched 1 plus 1e1000 spelled
# out; the expanded whole plus a half was not
# its expanded decimal; and dozen/percent
# composed on the quotient piece alone, not the
# sum (probe: all 30 gate trials accepted,
# blocked member submitted). A mixed sum whose
# whole, numerator, or denominator is the
# expanded/sentinel spelling (a plain/grouped
# token past 999 digits, or the same sentinel
# value in scientific/hex spelling), or a
# scientific spelling whose exact sum lands past
# +-999, claims its exact terminating sum as
# the same sentinel token the expanded decimal
# claims, in the composition loop before the
# denominator pass, so dozen/percent/per-pair
# compose on the sum with plain precedence
# (1 1/2 dozen = 18, 1 1/2% = 0.015). A scale
# word right after the denominator binds the
# denominator in the plain flow (1 1/2 thousand
# = 1.0005), so that form is not claimed here
# and keeps its existing flow. Space only, as
# plain mixed: a hyphen form is subtraction, a
# decimal whole or numerator is not a mixed
# number, and slash chains, a signed
# denominator, joined letters, and a dotted
# tail stay piecewise. A non-terminating sum
# stays piecewise. Bounded: an operand mantissa
# past 2000 digits, an operand exponent past
# +-2100, or a sum mantissa past 2000 digits
# stays piecewise rather than minting a huge
# identity from a short token.
def _mixed_operand_pattern(prefix, decimal):
    plain = (r"[0-9]{1,3}(?:[,_'][0-9]{3})+"
             + (r"(?:\.[0-9]+)?" if decimal else "")
             + r"|[0-9]+"
             + (r"(?:\.[0-9]+)?" if decimal else ""))
    return (
        r"(?:(?P<" + prefix + r"_sent>" + _SCI_SENTINEL + r")"
        r"|(?P<" + prefix
        + r"_sci>[0-9]+(?:\.[0-9]+)?e[+\-\u2212]?[0-9]+)"
        r"|(?P<" + prefix + r"_plain>" + plain + r"))")


_SCI_MIXED = re.compile(
    r"(?<![0-9./\u2044\u2215\u00f7])(?<!\d[,_'])"
    + _mixed_operand_pattern("w", False)
    + r"[ ]+"
    + _mixed_operand_pattern("n", False)
    + r"\s*[/\u2044\u2215\u00f7]\s*"
    + _mixed_operand_pattern("d", True)
    + r"(?![0-9a-z\ue010-\ue01b])(?!\.[0-9])"
      r"(?![,_'][0-9])"
      r"(?!\s*[/\u2044\u2215\u00f7]\s*"
      r"(?:[0-9]|[\ue010-\ue019]))"
    + r"(?P<m_scale>" + _SCALE_TAIL + r")?")


def _sci_mixed_skeleton(match):
    groups = match.groupdict()
    sides = []
    for prefix in ("w", "n", "d"):
        for kind in ("sent", "sci", "plain"):
            text = groups[f"{prefix}_{kind}"]
            if text is not None:
                sides.append((kind, text))
                break
    operands = [_operand_canonical(kind, text)
                for kind, text in sides]
    if operands[2] is None:
        return match.group(0)  # zero denominator, as plain
    claim = any(kind == "sent" or (kind == "plain"
                                   and operand is not None
                                   and operand[2] > 999)
                for (kind, _), operand
                in zip(sides, operands))
    tail = groups.get("m_scale") or ""
    if tail and claim:
        # A scale word after a sentinel/expanded
        # denominator keeps its existing flow (05:44:
        # that form is not claimed here).
        return match.group(0)
    values = []
    for operand in operands:
        if operand is None:
            values.append(Fraction(0))
            continue
        mantissa, exponent, _ = operand
        if len(mantissa) > 2000 \
                or len(exponent.lstrip("-")) > 4 \
                or abs(int(exponent)) > 2100:
            return match.group(0)  # bounded, piecewise
        values.append(Fraction(int(mantissa))
                      * Fraction(10) ** int(exponent))
    if tail:
        # 07:14: a scale tail binds the plain
        # denominator exactly (1 1/3 thousand is
        # 3001/3000), as in the plain flow.
        values[2] *= Fraction(10) ** _scale_tail_shift(tail)
    total = values[0] + values[1] / values[2]
    if not total:
        return "0" + tail if claim or any(
            kind == "sci" for kind, _ in sides) \
            else match.group(0)
    rest, twos, fives = total.denominator, 0, 0
    while rest % 2 == 0:
        rest //= 2
        twos += 1
    while rest % 5 == 0:
        rest //= 5
        fives += 1
    if rest != 1:
        # 06:14: a non-terminating mixed sum past the
        # float range claims its exact rational (the
        # plain spelling crashed the float skeleton).
        # 06:44: a sentinel-spelled sum landing within
        # the float range claims the same token, so
        # 1 1e1000/3e1000 is 1 1/3. 07:14: a
        # plain/scientific in-range sum claims the
        # same token too, so 1 1/3% is 1/75 exactly,
        # not the float skeleton rescaled; a
        # spelled/ordinal/radix whole before it keeps
        # its plain flow.
        canon = _rational_canonical(
            str(total.numerator), "0",
            str(total.denominator), "0")
        if canon is None:
            return match.group(0)
        magnitude = canon[3]
        in_range = magnitude is not None \
            and -308 <= magnitude <= 308
        if claim or not in_range or not (
                _preceded_by_numberish(match)
                or re.search(
                    r"0[xbo]$",
                    match.string[:match.start()])):
            # A radix prefix attached to the whole
            # (0x1 1/3) folds to the whole in the
            # plain flow; claiming the sum from its
            # digit would strand the prefix.
            return f"{canon[0]}e{canon[1]}/{canon[2]}" \
                .translate(_RAT_ENCODE)
        return match.group(0)
    places = max(twos, fives)
    mantissa = str(total.numerator
                   * 2 ** (places - twos)
                   * 5 ** (places - fives))
    stripped = mantissa.rstrip("0")
    exponent = (len(mantissa) - len(stripped)) - places
    if len(stripped) > 2000:
        return match.group(0)  # bounded, piecewise
    if not claim and -999 <= exponent <= 999:
        # An in-range scientific spelling keeps its
        # existing plain flow untouched.
        return match.group(0)
    return f"{stripped}e{exponent}".translate(
        _SCI_ENCODE) + tail


# Scale-word numerator quotient (08:14 Dec 20). The
# plain quotient claimed the rational token since
# 07:14 and the spelled fraction since 07:44, but a
# scale-word numerator still folded piecewise: digit
# scale claimed 1 thousand as 1000 only after the
# composition loop, so the fraction folded to the
# float skeleton first and a composition after it
# rescaled the float (1 thousand/3% never matched
# 10/3, 1 hundred/3% was not 1/3, 1 thousand/3 per
# pair was not 500/3, 1 thousand/7 dozen stayed
# piecewise, 1.5 thousand/7% was not 15/7; probe:
# all 30 gate trials accepted, blocked member
# submitted). Now a digit/grouped/decimal (or
# ordinal-suffixed) coefficient plus a scale-word
# tail over a denominator operand claims the same
# rational token in the composition loop, the
# numerator scale shifting its exponent exactly and
# a denominator scale tail still binding the
# denominator (1 thousand/7 thousand is 1/7, as in
# the plain flow), so percent/permille/per-scale/
# per-count/count/prefix/slash and a spelled
# per-divisor rescale it exactly. A spelled or bare
# scale coefficient (one thousand/3%, thousand/3%)
# folds to the plain digits in the number-words
# pass, so the denominator pass runs once more
# after that pass (see _normalize_numbers). A
# terminating quotient, a zero coefficient or
# denominator, and a spelled/digit whole or
# per-fraction divisor before it keep their plain
# flow exactly; joined letters, a slash chain, and
# a dotted tail stay piecewise. Bounded as at
# 06:14: a canonical mantissa past 2000 digits
# stays piecewise.
_SCALE_NUMERATOR = re.compile(
    r"(?<![0-9./\u2044\u2215\u00f7])(?<!\d[,_'])"
    r"(?P<s_coef>[0-9]{1,3}(?:[ ,_'][0-9]{3})+"
    r"(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
    r"(?:(?:st|nd|rd|th)(?:s|ly)?)?"
    r"(?P<s_scale>" + _SCALE_TAIL + r")"
    + r"\s*[/\u2044\u2215\u00f7]\s*"
    + _operand_pattern("sd")
    + r"(?![0-9a-z\ue010-\ue01b])(?!\.[0-9])"
      r"(?![,_'][0-9])"
      r"(?!\s*[/\u2044\u2215\u00f7]\s*"
      r"(?:[0-9]|[\ue010-\ue019]))"
    + r"(?P<sd_scale>" + _SCALE_TAIL + r")?")


def _scale_numerator_skeleton(match):
    if _preceded_by_numberish(match):
        return match.group(0)
    groups = match.groupdict()
    coef = _operand_canonical("plain", groups["s_coef"])
    if coef is None:
        return match.group(0)  # zero, plain flow exact
    for kind in ("sent", "sci", "plain"):
        text = groups[f"sd_{kind}"]
        if text is not None:
            break
    den = _operand_canonical(kind, text)
    if den is None:
        return match.group(0)  # zero denominator, as plain
    num_exponent = _shift_exponent(
        coef[1], _scale_tail_shift(groups["s_scale"]))
    den_exponent = _shift_exponent(
        den[1], _scale_tail_shift(groups.get("sd_scale")))
    canon = _rational_canonical(
        coef[0], num_exponent, den[0], den_exponent)
    if canon is None:
        # Terminating (or bounded): the plain flow
        # claims it exactly, untouched.
        return match.group(0)
    return f"{canon[0]}e{canon[1]}/{canon[2]}" \
        .translate(_RAT_ENCODE)


# Per-fraction divisor with a unit numerator
# (21:44 Dec 20). The plain divisor already
# folds (480 per 1000/3 is 1.44, 480 per 1/3
# thousand is 1.44, 480 per 12/3 is 120) and
# the unit numerator alone already folds (1
# thousand/3% is 10/3 since 08:14), but in
# per-divisor position the scale-numerator
# claim above refuses (per-fraction
# precedence) and no later pass claimed it:
# digit scale folded the numerator only after
# the composition loop, so the fraction folded
# to its float skeleton under a literal per
# (480 per 1 thousand/3 stayed
# 480-per-333.333..., never 1.44, 480 per 2
# thousand/3 was not 0.72, 480 per 1 hundred/3
# was not 14.4, 480 per 1 million/3 was not
# 0.00144, 480 per 1 dozen/3 was not 120, and
# 480 per 7 thousand/3 was not
# 0.2057142857142857; probe: all 36 gate
# trials accepted, blocked member submitted).
# Now a plain numerator over a per-fraction
# divisor whose numerator carries a composing
# scale/count unit chain claims the exact
# quotient as the same rational/decimal
# sentinel token, in the composition loop (and
# again after number words, so a spelled
# numerator the words pass folded to digits
# claims too: five hundred per 1 thousand/3
# is 1.5), so a percent/permille/per-scale/
# per-count word tail and a spelled per-divisor
# rescale it exactly, as the plain spelling
# does. A signed divisor (per minus / per -)
# keeps its sign; a hyphen joining per to the
# coefficient is a separator, never the sign,
# as in the plain spelling. A composing
# scale/count unit or an attached percent sign
# right after the denominator binds the
# divisor in the plain spelling (480 per
# 1000/3 thousand is 0.00144, /3 dozen is
# 0.12, /3% is 144), so that tail refused here
# and stayed piecewise -- residual until
# 22:14 Dec 20, when the claim below began
# consuming that composing tail (a scale/count
# unit chain and/or an attached percent/
# permille/permyriad sign, in either order)
# as a divisor factor in the same exact
# quotient: before, 480 per 1 thousand/3
# thousand stayed 480-per-0.333..., never
# 0.00144, 480 per 2 thousand/3 thousand was
# not 0.00072, 480 per 1 hundred/3 thousand
# was not 0.0144, 480 per 1 million/3
# thousand was not 0.00000144, 480 per 1
# dozen/3 thousand was not 0.12, and 480 per
# 7 thousand/3 thousand was not
# 0.00020571428571428572 (probe: all 36 gate
# trials accepted, blocked member submitted).
# A percent/permille/per-scale/per-count word
# tail after the composing tail still
# rescales the quotient sentinel, as in the
# plain spelling (480 per 1 thousand/3
# thousand percent is 0.0000144); a spaced
# percent sign likewise rescales the quotient
# (480 per 1 thousand/3 % is 0.0144), never
# the divisor. A tail item the claim could
# not consume whole (a slash chain or a
# modulo lookalike right after it: /3
# thousand/2, /3%%, /3%5) refuses the whole
# claim in the skeleton, so the form stays
# piecewise exactly as before instead of
# claiming the bare quotient under a literal
# tail. 22:44 Dec 20: a spelled/bare unit
# numerator claims too -- the digit spelling
# already folded (480 per 1 thousand/3 is
# 1.44) and the spelled/bare divisor without
# the fraction already folded (480 per one
# thousand and 480 per thousand are both
# 0.48), but the claim required a digit
# coefficient, so 480 per one thousand/3 and
# 480 per thousand/3 folded piecewise to
# 0.48-3, never 1.44, 480 per two
# thousand/3 was not 0.72, 480 per an
# hundred/3 was not 14.4, 480 per one
# million/3 was not 0.00144, 480 per one
# dozen/3 was not 120, and 480 per seven
# thousand/3 was not 0.2057142857142857
# (probe: all 42 gate trials accepted,
# blocked member submitted). Now a spelled
# cardinal (one..nineteen, a tens word with
# an optional ones word), a/an, or no
# coefficient at all before the unit chain
# claims the same exact quotient, composing
# tail included. 23:14 Dec 20: a spelled left
# numerator with a spelled divisor claims too
# -- the claim here requires a digit left, so
# five hundred per one thousand/3 reached the
# words pass, where the divisor phrase claimed
# its sentinel value and the slash stayed
# piecewise (0.5-3, never 1.5); that pass now
# claims an unsigned digit denominator (and
# its composing tail) into the exact divisor
# sentinel value (see _fold_number_words).
# 00:14 Dec 21: a signed digit denominator
# claims too -- five hundred per one
# thousand/-3 folded to 0.5-3, never -1.5,
# though the unsigned slash and a signed
# divisor (per minus one thousand/3) already
# folded; that claim now takes an optional
# sign on the denominator.
# 00:44 Dec 21: a spelled cardinal denominator
# claims too -- five hundred per one
# thousand/three folded to 500-per-1003, never
# 1.5, and /minus three to 0.5-3, though the
# digit slash and a spelled plain number
# already folded; that claim now takes a
# spelled cardinal (sign symbol or word
# included), refusing a scale-group / count /
# fraction denominator phrase.
# 01:14 Dec 21: a signed digit denominator
# after a digit divisor or plain fraction
# claims too (per 1000/-3, 500/-3; see
# _SCI_DENOMINATOR and the digit fraction
# divisor in _fold_number_words).
# 01:44 Dec 21: a spelled denominator after
# a digit divisor claims too (per 1000/three,
# per 1000/minus three, per 1 1/three; see
# the plain and mixed digit divisors in
# _fold_number_words).
# 02:14 Dec 21: a scale-group spelled
# denominator claims too (per one
# thousand/three thousand, per 1000/three
# thousand, per 1 1/three thousand, per one
# dozen/three thousand; see
# spelled_denominator in _fold_number_words).
# 02:44 Dec 21: a count or fraction spelled
# denominator claims too (per one
# thousand/three dozen, per 1000/a half, per
# 1 1/a half, per one dozen/three dozen; see
# spelled_denominator in _fold_number_words).
# 03:14 Dec 21: a scale tail after a count
# or fraction spelled denominator claims too
# (per 1000/three dozen thousand, per
# 1000/a half thousand, per one dozen/three
# dozen thousand; see spelled_denominator
# in _fold_number_words).
# 03:44 Dec 21: a second scale after a
# cardinal spelled denominator claims too
# (per 1000/three thousand thousand, per
# 1000/three thousand hundred, per one
# dozen/three thousand thousand; see
# spelled_denominator in _fold_number_words).
# 04:14 Dec 21: a count tail after a scale
# tail in a spelled denominator claims too
# (per 1000/three dozen thousand dozen,
# per 1000/three thousand thousand dozen,
# per one dozen/three dozen thousand dozen;
# see spelled_denominator in
# _fold_number_words).
# 04:44 Dec 21: the plain phrase / plain
# fraction with a count tail after a scale
# tail claims too (three dozen thousand
# dozen, 432000/three dozen thousand dozen;
# see count_phrase_at and the plain phrase
# claim in _fold_number_words).
# 05:14 Dec 21: a per divisor with the plain
# chain claims too (480 per three dozen
# thousand dozen; see the per divisor
# branches in _fold_number_words).
# 05:44 Dec 21: a digit-coefficient /
# digit-ordinal chain divisor claims too
# (480 per 36 thousand dozen, 480 per 3
# dozen thousand dozen, 480 per 2 hundred
# dozen, 480 per 2nd hundred dozen; see
# the digit divisor branches in
# _fold_number_words).
# 06:14 Dec 21: an underscore / apostrophe-
# grouped coefficient chain divisor claims
# too (480 per 1_000 thousand dozen, 480 per
# 1'000th hundred dozen; see the per-divisor
# guard in _protect_count_unit below).
# 06:44 Dec 21: a percent/fraction/
# scientific numerator claims too -- the
# plain numerator already divided (500 per
# thousand dozen/2 is 0.08333..., per
# dozen/2 is 83.33...), and those
# numerators already fold alone (50000% /
# 1000/2 / 5e2 are all 500), but the claim
# required a plain digit left, so the
# divisor claimed piecewise instead
# (50000% per thousand dozen/2 folded to
# 6-2, 1000/2 per dozen/2 to
# 41.66...-2, 5e2 per thousand dozen/2 to
# 5e0.00033..., percent-word / permille /
# permyriad and signed/percent/rate tails
# likewise; probe: 36 of 42 gate trials
# accepted, the signed divisor already
# dividing, blocked member submitted).
# Now the left operand may be a percent /
# permille / permyriad sign or word (per
# cent/mille/myriad included) over a plain
# / scientific / sentinel operand or a
# fraction, a bare fraction, or a
# scientific / sentinel operand, claimed
# as the same exact quotient. A zero
# numerator, a zero fraction denominator,
# a modulo lookalike, a doubled percent
# word, a slash chain, and a malformed
# scientific form stay distinct, as the
# plain spelling leaves them.
# 07:14 Dec 21: a spelled cardinal
# numerator claims too -- the plain
# numerator already divided (500 per
# thousand dozen/2 is 0.08333...) and the
# spelled numerator already folds alone
# (five hundred is 500) and over a
# coefficient-headed or single-unit divisor
# (five hundred per one thousand dozen,
# per dozen/2, per two thousand dozen/2),
# but the claim required a digit left, so
# a bare chain headed by thousand/million
# claimed piecewise instead (five hundred
# per thousand dozen/2 folded to 6-2, five
# per thousand dozen/2 to 0.06-2, five
# thousand per thousand dozen/2 to 60-2,
# twenty-one per thousand dozen/2 to
# 0.252-2, five hundred per million
# dozen/2 to 0.006-2, percent-word and
# signed/percent/rate tails likewise;
# probe: all 42 gate trials accepted,
# blocked member submitted). Now the left
# operand may be a spelled cardinal phrase
# (descending scale groups, an optional
# and-remainder, a/an or a bare scale head,
# zero, an optional sign word, and an
# optional percent/permille/permyriad tail)
# claimed as the same exact quotient. A
# spelled point/fraction numerator, a
# scale chain (five thousand million, five
# million thousand, hundred hundred), a
# double sign, a double-space join, a
# plural stem, and no numerator stay
# distinct, as the plain spelling leaves
# them.
# 07:44 Dec 21: a spelled point/fraction
# numerator claims too -- the plain
# numerator already divided (5.5 per
# thousand dozen/2, 0.5 per thousand
# dozen/2) and the spelled numerator
# already folds alone (five point five is
# 5.5, one half is 0.5, five and a half is
# 5.5, two thirds is 2/3) and over a
# coefficient-headed or single-unit divisor
# (per one thousand dozen, per dozen/2,
# per two thousand dozen/2), but the claim
# took only a spelled cardinal, so a bare
# chain headed by thousand/million claimed
# piecewise instead (five point five per
# thousand dozen/2 folded to 0.066-2, one
# half per thousand dozen/2 to 0.006-2,
# five and a half to 0.066-2, two thirds
# to 0.004, twenty-one hundredths to
# 0.00252-2, percent-word and
# signed/percent/rate tails likewise;
# probe: all 42 gate trials accepted,
# blocked member submitted). Now the left
# operand may also be a spelled
# point-decimal (digit words, oh for zero
# in the point phrase, an optional scale
# tail), a spelled fraction (bare
# half/quarter, a/an plus a denominator,
# a cardinal numerator plus a denominator
# word, compound denominators included,
# an optional scale tail), or a mixed
# cardinal-and-fraction phrase, claimed
# as the same exact quotient. A point
# tail with a tens word (five point
# fifty), a bare point head (point five),
# a second point/fraction tail, a double
# sign, a double-space join, a plural
# stem, and no numerator stay distinct,
# as the plain spelling leaves them.
# 08:14 Dec 21: a composing count-unit
# divisor percent tail claims too (480 per
# dozen dozen%; see _PER_COUNT_UNIT below).
# 08:44 Dec 21: a scale-headed chain
# percent tail claims too (480 per
# thousand dozen%; see _protect_count_unit
# below).
# 09:14 Dec 21: a composing tail after a
# slash denominator in a count-unit chain
# claims too (480 per dozen dozen%/2
# dozen; see _PER_COUNT_UNIT below). A
# plural/lookalike
# stem
# (thousands, thousandx), a denominator word
# (thousandth), a tab/underscore/comma join, a
# slash chain, a zero coefficient or
# denominator, and distinct values stay
# distinct. Bounded as at 06:14: a canonical
# mantissa past 2000 digits stays piecewise.
_SPELLED_COEF_VALUES = {
    "a": 1, "an": 1, "one": 1, "two": 2,
    "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90}
# 07:14 Dec 21: spelled cardinal phrase for
# the left operand (see above). Single
# space/hyphen joins, as in the unit chain.
# A bare hundred heads only the first group:
# after a scale group it is a chain
# multiplier (one thousand hundred is
# 100000, never 1100), so later groups and
# the remainder take a/an or a coefficient.
_SPELLED_U100 = (
    r"(?:(?:twenty|thirty|forty|fifty|sixty"
    r"|seventy|eighty|ninety)"
    r"(?:[ \-](?:one|two|three|four|five|six"
    r"|seven|eight|nine))?"
    r"|one|two|three|four|five|six|seven"
    r"|eight|nine|ten|eleven|twelve|thirteen"
    r"|fourteen|fifteen|sixteen|seventeen"
    r"|eighteen|nineteen)")
_SPELLED_U1000_REM = (
    r"(?:(?:a|an|" + _SPELLED_U100 + r")"
    r"[ \-]hundred(?:[ \-]and)?"
    r"(?:[ \-]" + _SPELLED_U100 + r")?"
    r"|" + _SPELLED_U100 + r")")
_SPELLED_U1000 = (
    r"(?:hundred(?:[ \-]and)?"
    r"(?:[ \-]" + _SPELLED_U100 + r")?"
    r"|" + _SPELLED_U1000_REM + r")")
_SPELLED_SCALE = (
    r"(?:thousand|million|billion|trillion"
    r"|quadrillion)")
_SPELLED_CARDINAL = (
    r"(?:(?:(?:" + _SPELLED_U1000 + r"|a|an)"
    r"[ \-]" + _SPELLED_SCALE
    + r"|" + _SPELLED_SCALE + r")"
    r"(?:[ \-](?:and[ \-])?(?:"
    + _SPELLED_U1000_REM + r"|a|an)"
    r"[ \-]" + _SPELLED_SCALE + r")*"
    r"(?:[ \-](?:and[ \-])?"
    + _SPELLED_U1000_REM + r")?"
    r"|" + _SPELLED_U1000 + r"|zero)")
# 07:44 Dec 21: spelled point/fraction
# numerator grammar (see above). Digit
# words only after point (oh is zero in
# the point phrase, as standalone); the
# denominator words mirror
# _FRACTION_DENOMINATORS plus compound
# tens-plus-unit denominators
# (twenty-first = 21).
_SPELLED_DIGIT = (
    r"(?:zero|oh|one|two|three|four|five"
    r"|six|seven|eight|nine)")
_SPELLED_DENOM = (
    r"(?:(?:twenty|thirty|forty|fifty|sixty"
    r"|seventy|eighty|ninety)[ \-]"
    r"(?:first|second|third|fourth|fifth"
    r"|sixth|seventh|eighth|ninth)s?"
    r"|half|halves|(?:third|quarter|fourth"
    r"|fifth|sixth|seventh|eighth|ninth"
    r"|tenth|eleventh|twelfth|thirteenth"
    r"|fourteenth|fifteenth|sixteenth"
    r"|seventeenth|eighteenth|nineteenth"
    r"|twentieth|thirtieth|fortieth"
    r"|fiftieth|sixtieth|seventieth"
    r"|eightieth|ninetieth|hundredth"
    r"|thousandth|millionth|billionth"
    r"|trillionth|quadrillionth)s?)")
_SPELLED_NUM_SCALE = (
    r"(?:hundred|thousand|million|billion"
    r"|trillion|quadrillion)")
_SPELLED_LEFT = (
    r"(?:(?P<u_sp_card>" + _SPELLED_CARDINAL
    + r")(?:[ \-]point[ \-]"
      r"(?P<u_sp_digits>" + _SPELLED_DIGIT
      + r"(?:[ \-]" + _SPELLED_DIGIT + r")*)"
      r"(?:[ \-](?P<u_sp_pt_scale>"
      + _SPELLED_NUM_SCALE + r"))?"
      r"|[ \-](?P<u_sp_den>" + _SPELLED_DENOM
      + r")(?:[ \-](?P<u_sp_den_scale>"
      + _SPELLED_NUM_SCALE + r"))?"
      r"|[ \-]and[ \-](?:(?P<u_sp_mx_num>"
      + _SPELLED_CARDINAL + r")[ \-]"
      r"(?P<u_sp_mx_den>" + _SPELLED_DENOM + r")"
      r"|(?:a|an)[ \-](?P<u_sp_mx_den2>"
      + _SPELLED_DENOM + r")"
      r"|(?P<u_sp_mx_bare>half|quarter))"
      r"(?:[ \-](?P<u_sp_mx_scale>"
      + _SPELLED_NUM_SCALE + r"))?)?"
    r"|oh[ \-]point[ \-]"
      r"(?P<u_sp_oh_digits>" + _SPELLED_DIGIT
      + r"(?:[ \-]" + _SPELLED_DIGIT + r")*)"
      r"(?:[ \-](?P<u_sp_oh_scale>"
      + _SPELLED_NUM_SCALE + r"))?"
    r"|(?:a|an)[ \-](?P<u_sp_a_den>"
      + _SPELLED_DENOM + r")"
      r"(?:[ \-](?P<u_sp_a_scale>"
      + _SPELLED_NUM_SCALE + r"))?"
    r"|(?P<u_sp_bare>half|quarter)"
      r"(?:[ \-](?P<u_sp_bare_scale>"
      + _SPELLED_NUM_SCALE + r"))?)")
_PER_FRACTION_UNIT = re.compile(
    r"(?<![0-9./\u2044\u2215\u00f7])(?<!\d[,_'])"
    # 06:44 Dec 21: the left operand may be a
    # percent/fraction/scientific numerator
    # (see above), not only a plain digit.
    r"(?:"
    + _operand_pattern("lpn")
    + r"[ ]*[/\u2044\u2215\u00f7][ ]*"
    + _operand_pattern("lpd")
    + r"(?P<u_pct_frac>[ ]*[%\u066a\u2030\u2031]"
      r"(?![0-9%\u066a\u2030\u2031])"
      r"|[ \-](?:percent|permille|permyriad)s?"
      r"(?![0-9a-z])"
      r"|[ \-]per[ \-](?:cent|mille|myriad)s?"
      r"(?![0-9a-z]))"
    r"|" + _operand_pattern("lpo")
    + r"(?P<u_pct>[ ]*[%\u066a\u2030\u2031]"
      r"(?![0-9%\u066a\u2030\u2031])"
      r"|[ \-](?:percent|permille|permyriad)s?"
      r"(?![0-9a-z])"
      r"|[ \-]per[ \-](?:cent|mille|myriad)s?"
      r"(?![0-9a-z]))"
    r"|" + _operand_pattern("lfn")
    + r"[ ]*[/\u2044\u2215\u00f7][ ]*"
    + _operand_pattern("lfd")
    + r"|(?P<u_left_sci>(?:[0-9]+(?:\.[0-9]+)?"
      r"|\.[0-9]+)e[+\-\u2212]?[0-9]+)"
      r"|(?P<u_left_sent>" + _SCI_SENTINEL + r")"
      r"|(?P<u_left>[0-9]{1,3}(?:[ ,_'][0-9]{3})+"
      r"(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
      r"(?:(?:st|nd|rd|th)(?:s|ly)?)?"
    # 07:14 Dec 21: or a spelled cardinal
    # numerator (see above), sign word and
    # percent tail included; 07:44: a
    # spelled point/fraction/mixed
    # numerator too.
    r"|(?:(?P<u_left_sign>minus|negative|plus)"
      r"(?:[ ]+|-))?"
      r"(?P<u_left_spelled>" + _SPELLED_LEFT
      + r")"
      r"(?P<u_spelled_pct>[ ]*[%\u066a\u2030\u2031]"
      r"(?![0-9%\u066a\u2030\u2031])"
      r"|[ \-](?:percent|permille|permyriad)s?"
      r"(?![0-9a-z])"
      r"|[ \-]per[ \-](?:cent|mille|myriad)s?"
      r"(?![0-9a-z]))?)"
    r"[ \-]*(?:parts?[ \-]*)?per"
    r"(?:[ ]+(?:(?P<u_word>minus|negative|plus)"
    r"[ \-]+|(?P<u_sym>[+\-\u2212])[ ]*)?"
    r"|-(?:(?P<u_word2>minus|negative|plus)-)?)"
    # 22:44 Dec 20: the coefficient may be
    # digits (as before), a spelled cardinal /
    # a/an, or absent (bare unit chain).
    r"(?:(?P<u_coef>[0-9]{1,3}(?:[ ,_'][0-9]{3})+"
    r"(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
    r"(?:(?:st|nd|rd|th)(?:s|ly)?)?"
    r"(?P<u_units>(?:[ \-](?:hundred|thousand"
    r"|million|billion|trillion|quadrillion|"
    + _SCI_COUNT_UNIT + r"))+)"
    r"|(?P<u_spelled>(?:twenty|thirty|forty"
    r"|fifty|sixty|seventy|eighty|ninety)"
    r"(?:[ \-](?:one|two|three|four|five|six"
    r"|seven|eight|nine))?|one|two|three|four"
    r"|five|six|seven|eight|nine|ten|eleven"
    r"|twelve|thirteen|fourteen|fifteen|sixteen"
    r"|seventeen|eighteen|nineteen|a|an)"
    r"(?P<u_units2>(?:[ \-](?:hundred|thousand"
    r"|million|billion|trillion|quadrillion|"
    + _SCI_COUNT_UNIT + r"))+)"
    r"|(?P<u_bare_units>(?:hundred|thousand"
    r"|million|billion|trillion|quadrillion|"
    + _SCI_COUNT_UNIT + r")"
    r"(?:[ \-](?:hundred|thousand|million"
    r"|billion|trillion|quadrillion|"
    + _SCI_COUNT_UNIT + r"))*))"
    r"(?![0-9a-z])"
    r"[ ]*[/\u2044\u2215\u00f7][ ]*"
    r"(?P<u_den>[0-9]{1,3}(?:[ ,_'][0-9]{3})+"
    r"(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
    r"(?![0-9a-z])(?!\.[0-9])"
    r"(?![,_'][0-9])"
    # 22:14 Dec 20: the composing tail after
    # the denominator -- a scale/count unit
    # chain and/or an attached percent sign,
    # in either order -- binds the divisor.
    # A protected scale word restored after the
    # words pass is the same tail unit.
    r"(?P<u_tail>(?:[%\u066a\u2030\u2031]"
    r"(?![0-9%\u066a\u2030\u2031])"
    r"|(?:[ ]+|-[ ]*)\ue032?(?:hundred|thousand"
    r"|million|billion|trillion|quadrillion|"
    + _SCI_COUNT_UNIT + r")\ue033?(?![0-9a-z]))*)"
    r"(?![0-9a-z%\u066a\u2030\u2031])(?!\.[0-9])"
    r"(?![ ]*[/\u2044\u2215\u00f7][ ]*[0-9])"
    # A protected composing unit in index form
    # is not consumed; the skeleton refuses a
    # claim that leaves a tail item behind.
    r"(?![ \-]+[\ue030])")
# One composing-tail item, for the skeleton's
# leftover check: a match that ends right
# before such an item backtracked over a tail
# it could not consume whole (slash chain /
# modulo lookalike after it), so the whole
# claim refuses and the form stays piecewise.
_PER_FRACTION_TAIL_ITEM = re.compile(
    r"(?:[%\u066a\u2030\u2031]"
    r"|(?:[ ]+|-[ ]*)\ue032?(?:hundred|thousand"
    r"|million|billion|trillion|quadrillion|"
    + _SCI_COUNT_UNIT + r")\ue033?(?![0-9a-z]))")


def _per_fraction_unit_skeleton(match):
    if _preceded_by_numberish(match):
        return match.group(0)
    if match.groupdict().get(
            "u_left_spelled") is not None:
        # 07:14 Dec 21: a spelled numerator
        # joined to a preceding word/digit/
        # underscore/slash, or carrying a
        # second sign word, stays piecewise
        # (seedfive / seed_five hundred, a
        # slash denominator, minus minus five
        # hundred), as the plain flow leaves it.
        before = match.string[:match.start()]
        if before and (before[-1].isalnum()
                       or before[-1] in "_/%\u066a"
                       "\u2030\u2031\u2044\u2215"
                       "\u00f7"):
            return match.group(0)
        head = re.search(
            r"([a-z]+)[ \-]*$", before)
        if head and head.group(1) in (
                "minus", "negative", "plus",
                # A point-decimal tail is part of
                # the larger spelled number (five
                # point five), never a numerator.
                # 07:44: a denominator tail is
                # likewise part of the larger
                # fraction (one half half), never
                # a second numerator.
                "point", "half", "halves",
                "quarter", "quarters", "third",
                "thirds", "fourth", "fourths",
                "fifth", "fifths", "sixth",
                "sixths", "seventh", "sevenths",
                "eighth", "eighths", "ninth",
                "ninths", "tenth", "tenths",
                "hundredth", "hundredths",
                "thousandth", "thousandths"):
            return match.group(0)
    if _PER_FRACTION_TAIL_ITEM.match(
            match.string, match.end()):
        return match.group(0)
    groups = match.groupdict()
    # 06:44 Dec 21: the left value as an exact
    # rational (mantissa, exponent, denominator
    # mantissa, denominator exponent); a plain
    # digit left is the denominator-1 case.
    def _left_operand(prefix):
        for kind in ("sent", "sci", "plain"):
            text = groups.get(f"{prefix}_{kind}")
            if text is not None:
                return _operand_canonical(kind, text)
        return None

    def _pct_shift(spelling):
        for ch in spelling:
            if ch in _SCI_SIGN_SHIFTS:
                return _SCI_SIGN_SHIFTS[ch]
        word = re.search(
            r"percent|permille|permyriad"
            r"|cent|mille|myriad", spelling).group(0)
        return {"percent": -2, "cent": -2,
                "permille": -3, "mille": -3,
                "permyriad": -4,
                "myriad": -4}[word]

    if groups.get("u_pct_frac") is not None:
        _num = _left_operand("lpn")
        _den = _left_operand("lpd")
        if _den is None:
            return match.group(0)  # zero denominator
        if _num is None:
            return "0"  # zero numerator, as plain
        left = (_num[0],
                str(int(_num[1]) + _pct_shift(
                    groups["u_pct_frac"])),
                _den[0], _den[1])
    elif groups.get("u_pct") is not None:
        _num = _left_operand("lpo")
        if _num is None:
            return "0"  # zero numerator, as plain
        left = (_num[0],
                str(int(_num[1]) + _pct_shift(
                    groups["u_pct"])), "1", "0")
    elif groups.get("lfn_plain") is not None or \
            groups.get("lfn_sci") is not None or \
            groups.get("lfn_sent") is not None:
        _num = _left_operand("lfn")
        _den = _left_operand("lfd")
        if _den is None:
            return match.group(0)  # zero denominator
        if _num is None:
            return "0"  # zero numerator, as plain
        left = (_num[0], _num[1], _den[0], _den[1])
    elif groups.get("u_left_sci") is not None:
        _num = _operand_canonical(
            "sci", groups["u_left_sci"])
        if _num is None:
            return "0"  # zero numerator, as plain
        left = (_num[0], _num[1], "1", "0")
    elif groups.get("u_left_sent") is not None:
        _num = _operand_canonical(
            "sent", groups["u_left_sent"])
        left = (_num[0], _num[1], "1", "0")
    elif groups.get("u_left_spelled") is not None:
        # 07:14 Dec 21: spelled cardinal left,
        # exact integer value; scale groups
        # must descend (a scale chain refuses
        # and stays piecewise). The sign word
        # combines with the divisor sign below.
        # 07:44 Dec 21: a spelled point /
        # fraction / mixed left is the same
        # exact rational value.
        def _cardinal_value(text):
            total, current, last_shift = 0, 0, None
            for word in re.findall(r"[a-z]+", text):
                if word == "and":
                    continue
                if word in ("a", "an"):
                    current += 1
                elif word in _SPELLED_COEF_VALUES:
                    current += _SPELLED_COEF_VALUES[word]
                elif word == "hundred":
                    current = (current or 1) * 100
                elif word == "zero":
                    current = 0
                else:  # thousand..quadrillion
                    shift = _SCI_SCALE_SHIFTS[word]
                    if last_shift is not None and \
                            shift >= last_shift:
                        return None
                    last_shift = shift
                    total += (current or 1) * 10 ** shift
                    current = 0
            return total + current

        def _denominator_value(text):
            words = re.findall(r"[a-z]+", text)
            if len(words) == 2:
                # Compound denominator:
                # twenty-first = 21.
                unit = {"first": 1, "second": 2,
                        "third": 3, "fourth": 4,
                        "fifth": 5, "sixth": 6,
                        "seventh": 7, "eighth": 8,
                        "ninth": 9}
                return (_SPELLED_COEF_VALUES[words[0]]
                        + unit[words[1].rstrip("s")])
            return _FRACTION_DENOMINATORS[words[0]]

        def _fraction_value(num_text, den_text,
                            bare_text):
            if bare_text is not None:
                return Fraction(
                    1, _denominator_value(bare_text))
            if den_text is None:
                return None
            num = (1 if num_text is None
                   else _cardinal_value(num_text))
            if num is None:
                return None
            return Fraction(
                num, _denominator_value(den_text))

        value = None
        scale_word = None
        if groups.get("u_sp_digits") is not None \
                or groups.get(
                    "u_sp_oh_digits") is not None:
            digits_text = (groups.get("u_sp_digits")
                           or groups["u_sp_oh_digits"])
            digit_words = re.findall(
                r"[a-z]+", digits_text)
            if len(digit_words) > 2000:
                return match.group(0)  # bounded
            digits = "".join(
                str(_SPELLED_COEF_VALUES.get(word, 0))
                for word in digit_words)
            head = (0 if groups.get("u_sp_card")
                    is None else _cardinal_value(
                        groups["u_sp_card"]))
            if head is None:
                return match.group(0)
            value = Fraction(head) + Fraction(
                int(digits), 10 ** len(digits))
            scale_word = (groups.get("u_sp_pt_scale")
                          or groups.get(
                              "u_sp_oh_scale"))
        elif groups.get("u_sp_den") is not None:
            value = _fraction_value(
                groups["u_sp_card"],
                groups["u_sp_den"], None)
            scale_word = groups.get("u_sp_den_scale")
        elif groups.get("u_sp_mx_den") is not None \
                or groups.get(
                    "u_sp_mx_den2") is not None \
                or groups.get(
                    "u_sp_mx_bare") is not None:
            head = _cardinal_value(groups["u_sp_card"])
            frac = _fraction_value(
                groups.get("u_sp_mx_num"),
                groups.get("u_sp_mx_den")
                or groups.get("u_sp_mx_den2"),
                groups.get("u_sp_mx_bare"))
            if head is None or frac is None:
                return match.group(0)
            value = head + frac
            scale_word = groups.get("u_sp_mx_scale")
        elif groups.get("u_sp_a_den") is not None:
            value = _fraction_value(
                None, groups["u_sp_a_den"], None)
            scale_word = groups.get("u_sp_a_scale")
        elif groups.get("u_sp_bare") is not None:
            value = _fraction_value(
                None, None, groups["u_sp_bare"])
            scale_word = groups.get("u_sp_bare_scale")
        else:
            card = _cardinal_value(groups["u_sp_card"])
            if card is None:
                return match.group(0)
            value = Fraction(card)
        if value is None:
            return match.group(0)
        if scale_word is not None:
            value *= 10 ** _SCI_SCALE_SHIFTS[scale_word]
        if value == 0:
            return "0"  # zero numerator, as plain
        pct = groups.get("u_spelled_pct")
        left = (str(value.numerator),
                str(_pct_shift(pct) if pct else 0),
                str(value.denominator), "0")
    else:
        _num = _operand_canonical(
            "plain", groups["u_left"])
        if _num is None:
            return "0"  # zero numerator, as plain
        left = (_num[0], _num[1], "1", "0")
    if groups.get("u_coef") is not None:
        coef = _operand_canonical(
            "plain", groups["u_coef"])
    elif groups.get("u_spelled") is not None:
        # 22:44: spelled cardinal / a/an
        # coefficient, exact small integer.
        coef = (str(sum(_SPELLED_COEF_VALUES[word]
                        for word in re.findall(
                            r"[a-z]+",
                            groups["u_spelled"]))),
                "0")
    else:
        coef = ("1", "0")  # bare unit chain
    den = _operand_canonical("plain", groups["u_den"])
    if coef is None or den is None:
        return match.group(0)  # zero divisor, as plain
    if max(len(left[0]), len(left[2]),
           len(coef[0]), len(den[0])) > 2000:
        return match.group(0)  # bounded, piecewise
    count, shift = 1, 0
    # The numerator unit chain and the composing
    # tail chain are both divisor factors; an
    # attached percent sign in the tail shifts
    # the divisor exponent down, as in the plain
    # spelling (/3% binds the divisor).
    tail = groups.get("u_tail") or ""
    shift += sum(_SCI_SIGN_SHIFTS[ch] for ch in tail
                 if ch in _SCI_SIGN_SHIFTS)
    units = (groups.get("u_units")
             or groups.get("u_units2")
             or groups.get("u_bare_units") or "")
    words = re.findall(
        r"[a-z]+", units + " " + tail)
    k = 0
    while k < len(words):
        if words[k] in ("baker", "bakers"):
            count *= 13
            k += 3 if words[k + 1:k + 2] == ["s"] else 2
        elif words[k] == "small":
            count *= 144
            k += 2
        elif words[k] == "great":
            count *= 1728
            k += 2
        elif words[k] in _SCI_SCALE_SHIFTS:
            shift += _SCI_SCALE_SHIFTS[words[k]]
            k += 1
        else:
            count *= _SCI_COUNT_VALUES[words[k]]
            k += 1
    num_mantissa = str(int(left[0]) * int(den[0]))
    den_mantissa = str(
        int(left[2]) * int(coef[0]) * count)
    if max(len(num_mantissa), len(den_mantissa)) > 2000:
        return match.group(0)  # bounded, piecewise
    num_exponent = str(int(left[1]) + int(den[1]))
    den_exponent = str(
        int(left[3]) + int(coef[1]) + shift)
    # 07:14 Dec 21: a spelled numerator sign
    # word flips the divisor sign (minus five
    # hundred per minus thousand dozen/2 is
    # positive, as the plain spelling is).
    sign = "-" if ((groups["u_word"]
                    in ("minus", "negative")
                    or groups["u_word2"]
                    in ("minus", "negative")
                    or groups["u_sym"]
                    in ("-", "\u2212"))
                   != (groups.get("u_left_sign")
                       in ("minus", "negative"))) \
        else ""
    canon = _rational_canonical(
        num_mantissa, num_exponent,
        den_mantissa, den_exponent)
    if canon is not None:
        return sign + f"{canon[0]}e{canon[1]}/{canon[2]}" \
            .translate(_RAT_ENCODE)
    # Terminating (or bounded): claim the exact
    # decimal sentinel only when it really
    # terminates, as _rat_rescaled does.
    a, b = int(num_mantissa), int(den_mantissa)
    common = _gcd(a, b)
    a //= common
    b //= common
    rest, twos, fives = b, 0, 0
    while rest % 2 == 0:
        rest //= 2
        twos += 1
    while rest % 5 == 0:
        rest //= 5
        fives += 1
    if rest != 1:
        return match.group(0)  # bounded, piecewise
    places = max(twos, fives)
    mantissa = str(a * 2 ** (places - twos)
                   * 5 ** (places - fives))
    stripped = mantissa.rstrip("0")
    exponent = _exponent_difference(
        num_exponent, den_exponent,
        (len(mantissa) - len(stripped)) - places)
    if exponent is None:
        return match.group(0)
    return sign + f"{stripped}e{exponent}" \
        .translate(_SCI_ENCODE)


# Operand per-count quotient (06:14 Dec 20). A
# sentinel numerator per count unit claimed since
# 03:44, but a scientific/plain numerator past the
# float range crashed the late per-count pass
# (1e400 per dozen raised OverflowError). Claim the
# exact rational in the composition loop when the
# quotient is non-terminating past the float range;
# terminating and in-range forms return untouched and
# keep their existing plain flow exactly. Spacing
# mirrors the plain per-count pass (joined forms fold
# there); a sentinel numerator keeps the 03:44 flow.
_OPERAND_PER_COUNT = re.compile(
    r"(?<![0-9./\u2044\u2215\u00f7])(?<!\d[,_'])"
    + _operand_pattern("p")
    + r"[ \-_]*"
      r"(?:parts?[ \-_]*)?per[ \-_]*(?P<p_unit>"
      + _SCI_COUNT_UNIT + r")"
      r"(?![0-9a-z%\u066a\u2030\u2031])")


def _operand_per_count_skeleton(match):
    if _after_slash(match):
        return match.group(0)
    groups = match.groupdict()
    for kind in ("sent", "sci", "plain"):
        text = groups[f"p_{kind}"]
        if text is not None:
            break
    if kind == "sent":
        return match.group(0)
    operand = _operand_canonical(kind, text)
    if operand is None:
        return match.group(0)
    rational = _rational_claim(
        operand[0], operand[1],
        str(_sci_count_value(groups["p_unit"])), "0")
    return match.group(0) if rational is None else rational


# One radix literal (01:14): 0x hex, 0b binary, 0o octal (prefix
# and hex digits already casefolded and confusable-folded by the
# time this runs, so a Cyrillic-kha spelling folds too). The
# trailing-digit guard keeps an invalid digit for the radix
# (0b10102, 0o178) from half-folding; a prefix with no valid
# digits (0xZZ) never matches. Guards keep dotted chains
# (0x10.5) and separator-joined pairs untouched.
_RADIX = re.compile(
    r"(?<![0-9.])(?<!\d[,_'])"
    r"0(?:x([0-9a-f]+)|b([01]+)|o([0-7]+))"
    r"(?![0-9])(?!\.[0-9])")


def _radix_skeleton(match):
    for digits, base in zip(match.groups(), (16, 2, 8)):
        if digits is not None:
            break
    if len(digits) > 999:
        # Left as spelled: expanding a thousand-digit literal
        # would mint a huge identity from one token.
        return match.group(0)
    return str(int(digits, base))


# One hex-float token (22:14): 0x, hex mantissa (whole and/or
# fraction digits around an optional point), p, signed decimal
# binary exponent -- 0x1.8p1 is 3, 0x1p4 is 16, 0x.8p1 is 1,
# 0x1.8p-1 is 0.75 (prefix, digits, and p already casefolded and
# confusable-folded by the time this runs). The p exponent is
# required: a bare dotted hex form (0x10.5) stays a dotted chain,
# as before. Guards keep dotted tails (0x1.8p1.5),
# separator-joined pairs, and joined-letter lookalikes
# (0x1.8p1x, 0x1.8p1th, 0x1.8pp1) untouched; a mantissa with no
# hex digits (0x.p1) or an exponent with no digits (0x1.8p)
# never matches. This pass runs before number words (see
# _normalize_numbers) so the exact value flows through every
# later pass like its plain spelling (0x1.8p1 dozen = 36,
# 0x1.8p1 thousand = 3000, 0x1.8p1% = 0.03, 0x1.8p1/2 = 1.5).
# 04:44 Dec 20: exponents past +-999 canonicalize instead of
# staying as spelled (0x1p1000 never matched 2**1000 spelled
# out, 0x1p-1000 never matched its exact decimal, and a hex
# mantissa of 5**1000 at p1000 never matched 1e1000; probe:
# all 30 gate trials accepted, blocked member submitted).
# The exact dyadic value claims like its plain spelling,
# sentinel-encoded when its canonical decimal exponent is
# past +-999 so the composition loop in _normalize_numbers
# applies to it too (that hex dozen = 12e1000); a zero
# mantissa is 0 at any exponent. The expansion stays
# bounded: a mantissa past 999 hex digits (as before) or an
# effective binary exponent (p less four per fraction digit)
# past +-3999 stays as spelled rather than minting a huge
# identity from a short token (0x1p100000) -- residual. The
# exponent text is read by length first, so an exponent with
# thousands of digits stays spelled instead of hitting the
# int-conversion limit.
_HEX_FLOAT = re.compile(
    r"(?<![0-9.])(?<!\d[,_'])"
    r"0x([0-9a-f]+(?:\.[0-9a-f]*)?|\.[0-9a-f]+)p"
    r"([+\-\u2212]?[0-9]+)"
    r"(?![0-9a-z])(?!\.[0-9])(?![,_'][0-9])")


def _hex_float_skeleton(match):
    mantissa = match.group(1)
    digits = mantissa.replace(".", "")
    if len(digits) > 999:
        return match.group(0)
    if not digits.strip("0"):
        return "0"
    exponent_text = match.group(2).replace("\u2212", "-")
    exponent_digits = exponent_text.lstrip("+-").lstrip("0")
    if len(exponent_digits) > 4:
        # Past the expansion bound whatever the fraction
        # length (at most 999 digits) could offset.
        return match.group(0)
    whole, _, frac = mantissa.partition(".")
    exponent = int(exponent_text)
    if abs(exponent - 4 * len(frac)) > 3999:
        return match.group(0)
    value = Fraction(int(whole + frac, 16), 16 ** len(frac))
    if exponent >= 0:
        value *= 2 ** exponent
    else:
        value /= 2 ** -exponent
    skeleton = _value_skeleton(value)
    canon = _canonical_scientific(skeleton, "0")
    if canon is not None and len(canon[1].lstrip("-")) > 3:
        return f"{canon[0]}e{canon[1]}".translate(_SCI_ENCODE)
    return skeleton


# One mixed number (01:44): whole number, space(s), fraction
# (same slash set as _FRACTION; a spaced vulgar fraction NFKC-
# respells to this shape). Space only -- the hyphen form
# (1-1/2) is also subtraction and stays as spelled. Guards
# keep slash chains (1 1/2/3), dotted chains, and separator-
# joined pairs untouched; a zero denominator is left as
# spelled (the fraction pass below leaves it too).
_MIXED = re.compile(
    r"(?<![0-9./\u2044\u2215\u00f7])(?<!\d[,_'])"
    r"([0-9]+)[ ]+([0-9]+)\s*[/\u2044\u2215\u00f7]\s*([0-9]+)"
    r"(?![0-9])(?!\.[0-9])(?!\s*[/\u2044\u2215\u00f7]\s*[0-9])")


def _mixed_skeleton(match):
    denominator = int(match.group(3))
    if not denominator:
        return match.group(0)
    return _value_skeleton(
        int(match.group(1))
        + Fraction(int(match.group(2)), denominator))


# One percent-word token (01:44): number, optional space or
# hyphen, the word percent / per cent / per-cent (plural
# allowed; casefolded and confusable-folded by the time this
# runs, so a Cyrillic-e spelling folds too). The trailing
# guard keeps lookalike words (percentile, percentage, per
# center, per centum) from half-folding; guards also keep
# dotted chains and separator-joined pairs untouched.
_PERCENT_WORD = re.compile(
    r"(?<![0-9.])(?<!\d[,_'])"
    r"([0-9]+(?:\.[0-9]+)?|\.[0-9]+)[ \-]*"
    r"(?:percent|per[ \-]+cent)s?"
    r"(?![0-9a-z%\u066a\u2030\u2031])")


def _percent_word_skeleton(match):
    return _value_skeleton(Fraction(match.group(1)) / 100)


# One permille/permyriad-word token (02:14): number, optional
# space or hyphen, the word permille / per mille (divisor
# 1000) or permyriad / per myriad (divisor 10000) -- the word
# forms of the signs _PERCENT already folds. Plural allowed;
# casefolded and confusable-folded by the time this runs, so
# a Cyrillic-e spelling folds too. The trailing guard keeps
# lookalike words (permill, permilleage, per million) from
# half-folding; guards also keep dotted chains and
# separator-joined pairs untouched.
_PERMILLE_WORD = re.compile(
    r"(?<![0-9.])(?<!\d[,_'])"
    r"([0-9]+(?:\.[0-9]+)?|\.[0-9]+)[ \-]*"
    r"(permille|per[ \-]+mille|permyriad|per[ \-]+myriad)s?"
    r"(?![0-9a-z%\u066a\u2030\u2031])")


def _permille_word_skeleton(match):
    divisor = 10000 if "myriad" in match.group(2) else 1000
    return _value_skeleton(Fraction(match.group(1)) / divisor)


# One per-scale-word token (04:14; thousand/ppt 06:14;
# myriad 20:14, cent/mille 20:44 Dec 20): number,
# optional space or hyphen, (parts) per
# thousand/million/billion/trillion/quadrillion/myriad/
# cent/mille (joined,
# spaced, or hyphenated, plural allowed) or the
# abbreviations ppt (parts per thousand) / ppm (per
# million) / ppb (per billion) -- casefolded and
# confusable-folded by the time this runs, so a Cyrillic-e
# spelling folds too. ppt is fixed as parts per thousand;
# per-trillion must spell out "parts per trillion" (/10^12,
# distinct). The trailing guard keeps lookalike words (per
# mill, per millionth, per thousandth, per center, per
# centum, per milleage, ppmx, pptx) from
# half-folding; guards also keep dotted chains and
# separator-joined pairs untouched.
_PER_SCALE_WORD = re.compile(
    r"(?<![0-9.])(?<!\d[,_'])"
    r"([0-9]+(?:\.[0-9]+)?|\.[0-9]+)[ \-]*"
    r"(?:(?:parts?[ \-]*)?per[ \-]*"
    r"(thousand|million|billion|trillion|quadrillion|myriad"
    r"|cent|mille)s?"
    r"|(ppt|ppm|ppb))"
    r"(?![0-9a-z%\u066a\u2030\u2031])")
_PER_SCALE_DIVISORS = {"cent": 10 ** 2, "thousand": 10 ** 3,
                       "mille": 10 ** 3, "myriad": 10 ** 4,
                       "million": 10 ** 6, "billion": 10 ** 9,
                       "trillion": 10 ** 12,
                       "quadrillion": 10 ** 15,
                       "ppt": 10 ** 3, "ppm": 10 ** 6,
                       "ppb": 10 ** 9}


def _per_scale_word_skeleton(match):
    divisor = _PER_SCALE_DIVISORS[match.group(2) or match.group(3)]
    return _value_skeleton(Fraction(match.group(1)) / divisor)


# One per-count-unit token (09:14): number, optional
# space/hyphen/underscore, (parts) per, then a count
# unit (pair/dozen/baker's dozen/gross/small gross/
# great gross/score/century), composing directly
# following units as a multiplied divisor (per pair
# dozen = /24), like the count phrases themselves.
# _fold_number_words leaves a per + unit spelling
# unfolded when a numerator precedes it, so a spelled
# numerator (five hundred per pair) reaches this pass
# as digits; a bare per pair with no numerator still
# folds piecewise (per-2), and a literal per 2 is not
# this spelling and stays piecewise. Per myriad is
# the permille-word divisor (02:14) and is not here.
# Plurals/lookalikes (per pairs, per centuries, per
# paired, per centuryx) never match: the unit words
# are singular and the trailing guard rejects a
# letter/digit/percent sign joined onto the unit.
_PER_COUNT_UNIT_WORD = (
    r"(?:baker['\u2019]?s?[ \-_]*dozen"
    r"|(?:small|great)[ \-_]*gross"
    r"|dozen|gross|score|pair|century)")
# 08:14 Dec 21: a composing count-unit divisor
# percent tail claims too -- a single unit
# already divided with the sign (480 per
# dozen% is 4000, per gross% is
# 333.3333333333333) and a coefficient-headed
# chain already divided (per a dozen dozen%,
# per 12 dozen%, per minus dozen dozen% are
# all 333.3333333333333), but the bare chain
# claim above refused a percent sign after
# the chain, so it backtracked to the first
# unit and the rest folded piecewise (480
# per dozen dozen% folded to 4.8, per pair
# score% to 48, per score pair% to 0.48, per
# dozen gross% to 57.6, per gross dozen% to
# 0.4, permille/permyriad signs and a
# composing/rate tail likewise; probe: all
# 42 gate trials accepted, blocked member
# submitted). Now an attached percent /
# permille / permyriad sign after the chain,
# an optional composing scale/count tail
# after the sign, and an optional slash
# denominator bind the divisor exactly, as
# the coefficient-headed spelling leaves
# them. A percent word or spaced sign (the
# quotient-percent reading), a plural or
# lookalike stem, a doubled sign, a zero
# slash denominator, a slash chain, and an
# underscore/tab tail join stay distinct.
# 08:44 Dec 21: a scale-headed chain
# percent tail claims too (480 per
# thousand dozen%; see _protect_count_unit
# below).
# 09:14 Dec 21: a composing tail after a
# slash denominator in a count-unit chain
# claims too -- the coefficient-headed form
# already divided (480 per a dozen
# dozen%/2 dozen, per one dozen dozen%/2
# dozen, per minus dozen dozen%/2 dozen
# are all 55.55555555555556), a single
# unit already divided (per dozen%/2 dozen
# is 666.6666666666666), the scale-headed
# chain already divided (per thousand
# dozen%/2 dozen is 0.6666666666666666),
# and the tail before the slash already
# divided (per dozen dozen% dozen/2 is
# 55.55555555555556), but the bare chain
# claim took the slash denominator only
# after the composing tail, so a tail
# after the denominator folded piecewise
# (480 per dozen dozen%/2 dozen folded to
# 666.6666666666666-12, per dozen pair%/2
# dozen to 4000-12, per dozen dozen%/2
# thousand rescaled the quotient instead,
# permille/permyriad signs and a rate tail
# likewise; probe: all 42 gate trials
# accepted, blocked member submitted).
# Now the composing scale/count/myriad
# tail after the slash denominator
# protects through the number-words pass
# (see _protect_count_unit) and binds the
# divisor here, in either order around
# the denominator. A percent word or
# spaced sign (the quotient-percent
# reading), a plural or lookalike stem, a
# doubled sign, a zero slash denominator,
# a slash chain after the tail, and an
# underscore/tab tail join stay distinct.
_PER_COUNT_TAIL_WORD = (
    r"(?:hundred|thousand|million|billion"
    r"|trillion|quadrillion|myriad|"
    + _PER_COUNT_UNIT_WORD + r")")
_PER_COUNT_UNIT = re.compile(
    r"(?<![0-9.])(?<!\d[,_'])"
    r"([0-9]+(?:\.[0-9]+)?|\.[0-9]+)[ \-_]*"
    r"(?:parts?[ \-_]*)?per[ \-_]*"
    r"(?:(" + _PER_COUNT_UNIT_WORD
    + r"(?:[ \-_]+" + _PER_COUNT_UNIT_WORD + r")*)"
    # 08:14 Dec 21: the attached percent sign,
    # composing tail, and slash denominator
    # (see above); groups 3, 4, 5.
    r"(?:([%\u066a\u2030\u2031])"
    # 09:14 Dec 21: group 4 is the composing
    # tail in either order -- after the sign
    # (the 08:14 form, slash denominator in
    # group 5) or after a slash denominator
    # carried inside group 4 itself.
    r"((?:[ ]*[/\u2044\u2215\u00f7][ ]*"
    r"(?:[+\-\u2212]?(?:[0-9]{1,3}"
    r"(?:[, '_][0-9]{3})+(?:\.[0-9]+)?"
    r"|[0-9]+(?:\.[0-9]+)?|\.[0-9]+))"
    r"(?:(?:[ ]+|-[ ]*)\ue034?\ue032?"
    + _PER_COUNT_TAIL_WORD
    + r"\ue033?(?![0-9a-z])"
    r"(?:(?:[ ]+|-[ ]*)\ue032?"
    + _PER_COUNT_TAIL_WORD
    + r"\ue033?(?![0-9a-z]))*\ue035?)"
    r"|(?:(?:[ ]+|-[ ]*)\ue034?\ue032?"
    + _PER_COUNT_TAIL_WORD
    + r"\ue033?(?![0-9a-z])"
    r"(?:(?:[ ]+|-[ ]*)\ue032?"
    + _PER_COUNT_TAIL_WORD
    + r"\ue033?(?![0-9a-z]))*\ue035?)?))"
    r"(?:[ ]*[/\u2044\u2215\u00f7][ ]*"
    r"([+\-\u2212]?[0-9]+(?:\.[0-9]+)?"
    r"|[+\-\u2212]?\.[0-9]+))?)?"
    # 09:44: a coefficient count-phrase divisor
    # (per two dozen = /24) reaches this pass as a
    # sentinel exact value emitted by
    # _fold_number_words, which strips the sentinel
    # from caller text first so it cannot be forged
    # -- a literal per 24 stays piecewise.
    r"|\ue001(-?[0-9]+):([0-9]+)\ue001"
    # 08:14 Dec 21: a marked composing tail
    # after the sentinel divisor (the words
    # pass claimed the bare chain percent
    # divisor but not its protected count
    # tail) binds the divisor too; group 8.
    r"((?:(?:[ ]+|-[ ]*)\ue034\ue032?"
    + _PER_COUNT_TAIL_WORD
    + r"\ue033?(?![0-9a-z])"
    r"(?:(?:[ ]+|-[ ]*)\ue032?"
    + _PER_COUNT_TAIL_WORD
    + r"\ue033?(?![0-9a-z]))*\ue035"
    r"(?:[ ]*[/\u2044\u2215\u00f7][ ]*"
    r"([+\-\u2212]?[0-9]+(?:\.[0-9]+)?"
    r"|[+\-\u2212]?\.[0-9]+))?)?))"
    r"(?![0-9a-z%\u066a\u2030\u2031])")
_PER_COUNT_DIVISORS = {"dozen": 12, "gross": 144,
                       "score": 20, "pair": 2,
                       "century": 100,
                       "myriad": 10000}


def _per_count_unit_skeleton(match):
    if match.group(6) is not None:
        divisor = Fraction(int(match.group(6)),
                           int(match.group(7)))
        if not divisor:
            return match.group(0)
        if match.group(8):
            words = re.findall(
                r"[a-z]+", match.group(8))
            k = 0
            while k < len(words):
                if words[k] in ("baker",
                                "bakers"):
                    divisor *= 13
                    k += 3 if words[
                        k + 1:k + 2] == ["s"] \
                        else 2
                elif words[k] == "small":
                    divisor *= 144
                    k += 2
                elif words[k] == "great":
                    divisor *= 1728
                    k += 2
                elif words[k] in _SCI_SCALE_SHIFTS:
                    divisor *= 10 ** \
                        _SCI_SCALE_SHIFTS[words[k]]
                    k += 1
                else:
                    divisor *= _PER_COUNT_DIVISORS[
                        words[k]]
                    k += 1
        if match.group(9) is not None:
            slash_den = Fraction(
                match.group(9).replace(
                    "\u2212", "-"))
            if not slash_den:
                return match.group(0)
            divisor /= slash_den
        return _value_skeleton(
            Fraction(match.group(1)) / divisor)
    if match.group(3) is not None:
        # 08:14 Dec 21: refuse a claim that
        # backtracked over a composing tail it
        # could not consume whole (a doubled
        # sign or slash chain after it, a
        # plural/lookalike tail stem, an
        # underscore/tab tail join), so the
        # form stays piecewise, as the
        # coefficient-headed spelling leaves
        # it.
        rest = match.string[match.end():]
        tail_word = (
            r"(?:hundred|thousand|million"
            r"|billion|trillion|quadrillion"
            r"|myriad|baker|small|great|dozen"
            r"|gross|score|pair|century)")
        if re.match(
                r"(?:[%\u066a\u2030\u2031]"
                r"|[ ]*[/\u2044\u2215\u00f7]"
                r"[ ]*[0-9.])", rest) or re.match(
                r"(?:[ ]+|-[ ]*)\ue032?"
                + tail_word
                + r"\ue033?(?![0-9a-z])", rest) \
                or re.match(
                r"(?:[ \t_\-]+)" + tail_word
                + r"(?![0-9a-z])", rest) \
                or (not match.group(4)
                    and not match.group(5)
                    and re.match(
                        r"(?:[ ]+|-[ ]*)"
                        + tail_word + r"[0-9a-z]",
                        rest)):
            return match.group(0)
        # 09:14 Dec 21: the slash denominator
        # is group 5 after a composing tail,
        # or carried at the head of group 4
        # before the tail; either way a zero
        # denominator refuses the claim.
        _slash = match.group(5)
        if _slash is None and match.group(4):
            _head = re.match(
                r"[ ]*[/\u2044\u2215\u00f7][ ]*"
                r"([+\-\u2212]?(?:[0-9]{1,3}"
                r"(?:[, '_][0-9]{3})+"
                r"(?:\.[0-9]+)?|[0-9]+"
                r"(?:\.[0-9]+)?|\.[0-9]+))",
                match.group(4))
            if _head is not None:
                _slash = re.sub(
                    r"[, '_]", "", _head.group(1))
        if _slash is not None and \
                not Fraction(_slash.replace(
                    "\u2212", "-")):
            return match.group(0)
    divisor = Fraction(1)
    words = re.findall(
        r"[a-z]+",
        match.group(2) + (match.group(4) or ""))
    k = 0
    while k < len(words):
        if words[k] in ("baker", "bakers"):
            divisor *= 13
            k += 3 if words[k + 1:k + 2] == ["s"] else 2
        elif words[k] == "small":
            divisor *= 144
            k += 2
        elif words[k] == "great":
            divisor *= 1728
            k += 2
        elif words[k] in _SCI_SCALE_SHIFTS:
            divisor *= 10 ** _SCI_SCALE_SHIFTS[
                words[k]]
            k += 1
        else:
            divisor *= _PER_COUNT_DIVISORS[words[k]]
            k += 1
    if match.group(3) is not None:
        divisor /= _PERCENT_DIVISORS[
            match.group(3)]
        if _slash is not None:
            divisor /= Fraction(
                _slash.replace("\u2212", "-"))
    return _value_skeleton(
        Fraction(match.group(1)) / divisor)


# 08:44 Dec 20: a count unit after a composition
# tail (50 percent dozen, 1/2% dozen) is protected
# through the number-words pass (see
# _normalize_numbers), which used to fold the bare
# unit to its digit value (12) before the percent
# pass could claim, so the chain stayed piecewise
# (0.5-12, never 6). The percent/permille/per-scale/
# per-count passes then leave a plain decimal before
# the unit, and this pass claims it exactly as the
# words pass claims 0.5 dozen = 6. A literal digit
# or spelled cardinal after the tail (one third
# percent 12 / percent twelve) is not a unit and
# stays a second number, distinct.
_COUNT_UNIT_LATE = re.compile(
    r"(?<![0-9.])(?<!\d[,_'])"
    r"([0-9]+(?:\.[0-9]+)?(?:e[+\-]?[0-9]+)?"
    r"|\.[0-9]+(?:e[+\-]?[0-9]+)?)[ \-]+"
    r"(" + _SCI_COUNT_UNIT + r")(?![0-9a-z])")


def _count_unit_late_skeleton(match):
    return _value_skeleton(
        Fraction(match.group(1))
        * _sci_count_value(match.group(2)))


# 15:14 Dec 20: a scale word after a percent /
# permille / permyriad word (480 per two percent
# thousand, 480 per two per cent thousand) is
# protected through the number-words pass like
# the count unit above and restored marked
# (\ue032..\ue033), so only that protected
# scale word claims here, on the decimal the
# percent passes leave (2.4 thousand is 2400);
# an unprotected decimal-plus-scale spelling
# keeps its existing fold. A sentinel quotient
# claims the marked word in the suffix passes
# above instead.
_SCALE_LATE = re.compile(
    r"(?<![0-9.])(?<!\d[,_'])"
    r"([0-9]+(?:\.[0-9]+)?(?:e[+\-]?[0-9]+)?"
    r"|\.[0-9]+(?:e[+\-]?[0-9]+)?)[ \-]+"
    r"\ue032(hundred|thousand|million|billion"
    r"|trillion|quadrillion)\ue033(?![0-9a-z])")


def _scale_late_skeleton(match):
    return _value_skeleton(
        Fraction(match.group(1))
        * 10 ** _SCI_SCALE_SHIFTS[match.group(2)])


# Spelled-out cardinal numbers (02:44): fifty = 50, twenty-one
# = 21, one hundred and five = 105. Casefolded and confusable-
# folded by the time this runs, so a Cyrillic-e spelling folds
# too. A phrase is word tokens joined by whitespace or a single
# hyphen/underscore (twenty - one is subtraction, not a phrase,
# and a comma list -- twenty, one -- is two numbers); it must
# start and end on a token boundary, so a number word joined
# straight onto letters (prismfifty, someone, none, fiftyish)
# is a word, not a number. Grammar: descending scale groups
# (billion/million/thousand), each group under 1000 (fifteen
# hundred = 1500), an optional "and" before a remainder/final
# group, a/an only as the multiplier of hundred/a scale (a
# hundred, a thousand -- a bare scale word alone stays a word,
# so per million is untouched), an optional sign word, and an
# optional point-decimal tail of digit words (zero point five).
_NUMBER_UNITS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19,
}
_NUMBER_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
_NUMBER_SCALES = {
    "thousand": 10 ** 3, "million": 10 ** 6,
    "billion": 10 ** 9, "trillion": 10 ** 12,
    "quadrillion": 10 ** 15,
}
_NUMBER_SIGNS = {"negative": -1, "minus": -1, "plus": 1}
# Fraction-word denominators (03:14): one half = 1/2, three
# quarters = 3/4, twenty-one hundredths = 21/100. Singular and
# plural both name the denominator after a numerator; bare
# half/quarter (and a/an + denominator: a third, an eighth)
# name the unit fraction. Bare plurals (quarters, halves)
# stay words -- no numerator, no exact value claimed; a bare
# ordinal-shaped word (third, eighth) is not a fraction
# either (03:44: it folds as the ordinal 3/8 instead).
# Compound denominators
# twenty-first..ninety-ninth parse in _fold_number_words.
_FRACTION_DENOMINATORS = {}
for _den_word, _den_value in (
        ("half", 2), ("halves", 2), ("third", 3), ("quarter", 4),
        ("fourth", 4), ("fifth", 5), ("sixth", 6),
        ("seventh", 7), ("eighth", 8), ("ninth", 9),
        ("tenth", 10), ("eleventh", 11), ("twelfth", 12),
        ("thirteenth", 13), ("fourteenth", 14),
        ("fifteenth", 15), ("sixteenth", 16),
        ("seventeenth", 17), ("eighteenth", 18),
        ("nineteenth", 19), ("twentieth", 20),
        ("thirtieth", 30), ("fortieth", 40), ("fiftieth", 50),
        ("sixtieth", 60), ("seventieth", 70), ("eightieth", 80),
        ("ninetieth", 90), ("hundredth", 100),
        ("thousandth", 10 ** 3), ("millionth", 10 ** 6),
        ("billionth", 10 ** 9), ("trillionth", 10 ** 12),
        ("quadrillionth", 10 ** 15)):
    _FRACTION_DENOMINATORS[_den_word] = _den_value
    if not _den_word.endswith("ves"):
        _FRACTION_DENOMINATORS[_den_word + "s"] = _den_value
# Unit ordinals, only as the tail of a compound denominator
# (twenty-first = 21): standalone first/second are ordinals,
# not fraction denominators (03:44: they fold as ordinals in
# _fold_number_words, before the fraction phrase).
_FRACTION_UNIT_ORDINALS = {}
for _ord_word, _ord_value in (
        ("first", 1), ("second", 2), ("third", 3),
        ("fourth", 4), ("fifth", 5), ("sixth", 6),
        ("seventh", 7), ("eighth", 8), ("ninth", 9)):
    _FRACTION_UNIT_ORDINALS[_ord_word] = _ord_value
    _FRACTION_UNIT_ORDINALS[_ord_word + "s"] = _ord_value
# Spelled ordinals (03:44): first = 1, twentieth = 20,
# twenty-first = 21, hundredth = 100, one hundred and
# first = 101. 00:44 (Dec 20): the plural/adverb forms
# (firsts, firstly, thirds, twentiethly, hundredths)
# fold to the same value -- see the variant expansion
# below. A
# numerator plus a denominator word stays a fraction (one
# third = 1/3, two hundredth = 0.02): a numerator form is
# not an ordinal phrase, so the fraction phrase claims it
# and the ordinal reading of that ambiguous form stays
# residual.
_ORDINAL_UNITS = {
    "zeroth": 0, "first": 1, "second": 2, "third": 3,
    "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7,
    "eighth": 8, "ninth": 9, "tenth": 10, "eleventh": 11,
    "twelfth": 12, "thirteenth": 13, "fourteenth": 14,
    "fifteenth": 15, "sixteenth": 16, "seventeenth": 17,
    "eighteenth": 18, "nineteenth": 19,
}
_ORDINAL_TENS = {
    "twentieth": 20, "thirtieth": 30, "fortieth": 40,
    "fiftieth": 50, "sixtieth": 60, "seventieth": 70,
    "eightieth": 80, "ninetieth": 90,
}
_ORDINAL_SCALES = {
    "hundredth": 100, "thousandth": 10 ** 3,
    "millionth": 10 ** 6, "billionth": 10 ** 9,
    "trillionth": 10 ** 12, "quadrillionth": 10 ** 15,
}
# 00:44 (Dec 20): ordinal plurals/adverbs fold to the
# singular value (firsts/firstly = 1, thirds/thirdly
# = 3, twentieths/twentiethly = 20, hundredths/
# hundredthly = 100, zeroths/zerothly = 0), expanded
# into the same tables so every context that already
# reads an ordinal (per divisor/coefficient, percent,
# digit scale, a per numerator, a bare-scale
# predecessor) reads the variant too. The plural of a
# denominator ordinal (thirds..nineteenths,
# twentieths..ninetieths) is also a fraction
# denominator after a numerator, so ordinal_tail /
# ordinal_at refuse it exactly where that fraction
# reading already claimed the phrase (twenty thirds
# = 20/3, hundred thirds = 100/3, two thirds = 2/3);
# firsts/seconds are not denominators and compose
# freely (twenty-firsts = 21). Digit ordinal
# plurals/adverbs (1sts, 1stly) fold too since
# 01:14 (Dec 20) -- see _ORDINAL_SUFFIX.
_ORDINAL_PLURAL_DENOMINATORS = {
    _w + "s" for _table in (_ORDINAL_UNITS, _ORDINAL_TENS)
    for _w, _v in _table.items() if _v >= 3}
for _table in (_ORDINAL_UNITS, _ORDINAL_TENS,
               _ORDINAL_SCALES):
    for _w, _v in list(_table.items()):
        _table[_w + "s"] = _v
        _table[_w + "ly"] = _v
_WORD_TOKEN = re.compile(r"[a-z]+")


def _spelled_value_skeleton(value):
    # 07:44 Dec 20: a non-terminating value this pass
    # folds (one third, one and one third, one
    # seventh dozen, 1 third) claims the rational
    # sentinel token the plain quotient claims, not
    # the float skeleton -- this pass runs after the
    # composition loop, so the float was rescaled by
    # a following percent/per-count/scale composition
    # and one third percent never matched 1/300.
    # The rational compositions run again after this
    # pass (see _normalize_numbers); an unconsumed
    # token decodes to the float skeleton, so one
    # third alone is unchanged. A terminating value
    # (half, three quarters) and a bounded-out value
    # keep the exact/float skeleton as before. The
    # sign rides outside the unsigned token, as the
    # plain signed quotient spells it.
    canon = _rational_canonical(
        str(abs(value.numerator)), "0",
        str(value.denominator), "0")
    if canon is None:
        return _value_skeleton(value)
    token = f"{canon[0]}e{canon[1]}/{canon[2]}".translate(
        _RAT_ENCODE)
    return ("-" if value.numerator < 0 else "") + token


def _fold_number_words(text):
    # 09:44: the per-coefficient-divisor sentinel is
    # internal only; strip it from caller text first
    # so a forged sentinel cannot mint a divisor.
    text = text.replace("\ue001", "")
    tokens = [(m.group(), m.start(), m.end())
              for m in _WORD_TOKEN.finditer(text)]

    def joined(i, j):
        # Tokens i..j-1 form one phrase only if every gap is
        # whitespace or a single hyphen/underscore.
        return all(
            text[tokens[k][2]:tokens[k + 1][1]] in ("-", "_")
            or text[tokens[k][2]:tokens[k + 1][1]].isspace()
            # 05:14: the apostrophe in baker's dozen is
            # part of the unit, not a phrase break.
            or (tokens[k][0] == "baker"
                and tokens[k + 1][0] == "s"
                and text[tokens[k][2]:tokens[k + 1][1]]
                in ("'", "\u2019"))
            for k in range(i, j - 1))

    # 23:14: oh-for-zero inside a digit sequence
    # (one oh one, oh seven, oh point five, one
    # point oh five). Alias the token label to
    # "zero" -- offsets stay the caller's, so
    # joined() gaps and replacement spans are
    # unchanged -- only in a joined chain of
    # digit words / "oh" / "point" containing a
    # real digit word, or joined straight onto a
    # digit character (1 oh, oh 1). Standalone
    # "oh" (interjection), "oh oh" / "double oh"
    # with no digit word, "oh percent", a comma
    # list, and "twenty oh" stay words.
    _digit_words = {w for w, v in _NUMBER_UNITS.items()
                    if v <= 9}
    _chain_words = _digit_words | {"oh", "point"}
    _i = 0
    while _i < len(tokens):
        if tokens[_i][0] not in _chain_words:
            _i += 1
            continue
        _j = _i
        while _j + 1 < len(tokens) \
                and tokens[_j + 1][0] in _chain_words \
                and joined(_j, _j + 2):
            _j += 1
        _chain = [tokens[k][0] for k in range(_i, _j + 1)]
        if "oh" in _chain and any(
                w in _digit_words for w in _chain):
            for k in range(_i, _j + 1):
                if tokens[k][0] == "oh":
                    tokens[k] = ("zero", tokens[k][1],
                                 tokens[k][2])
        _i = _j + 1
    for _k, (_w, _s, _e) in enumerate(tokens):
        if _w == "oh" and (
                re.search(r"[0-9][ \-_]$", text[:_s])
                or re.match(r"[ \-_][0-9]", text[_e:])):
            tokens[_k] = ("zero", _s, _e)

    def word(i):
        return tokens[i][0] if i < len(tokens) else None

    def under100(i, stop=None):
        # stop (00:44 Dec 21): token index the
        # parse must not reach, so a divisor
        # prefix before a spelled slash
        # denominator parses without swallowing
        # the denominator as a final group.
        def w(j):
            return word(j) if stop is None \
                or j < stop else None
        if w(i) in _NUMBER_TENS:
            if (w(i + 1) in _NUMBER_UNITS
                    and 1 <= _NUMBER_UNITS[w(i + 1)] <= 9
                    and joined(i, i + 2)):
                return (_NUMBER_TENS[w(i)]
                        + _NUMBER_UNITS[w(i + 1)], i + 2)
            return _NUMBER_TENS[w(i)], i + 1
        if w(i) in _NUMBER_UNITS:
            return _NUMBER_UNITS[w(i)], i + 1
        return None

    def under1000(i, stop=None):
        def w(j):
            return word(j) if stop is None \
                or j < stop else None
        # (a/an | under-100 multiplier) hundred [and] [under100],
        # else a plain under100. A zero multiplier never combines
        # (zero hundred stays two tokens).
        if w(i) in ("a", "an") and w(i + 1) == "hundred" \
                and joined(i, i + 2):
            value, j = 100, i + 2
        elif w(i) == "hundred":
            # Bare scale word (00:14 Dec 20): hundred
            # alone is 100, like a hundred / one
            # hundred, with the same optional
            # remainder (hundred and five, hundred
            # five) -- it survived as a word while
            # every coefficient spelling folded.
            value, j = 100, i + 1
        else:
            head = under100(i, stop)
            if head is None:
                return None
            value, j = head
            if not (value and w(j) == "hundred"
                    and joined(i, j + 1)):
                return value, j
            value, j = value * 100, j + 1
        # Optional remainder, with or without "and"; "and" is
        # consumed only when a remainder actually follows it.
        k = j + 1 if w(j) == "and" and joined(j, j + 1) else j
        rest = under100(k, stop) if joined(j, k + 1) else None
        if rest is not None and joined(i, rest[1]):
            return value + rest[0], rest[1]
        return value, j

    def cardinal(i, stop=None):
        def w(j):
            return word(j) if stop is None \
                or j < stop else None
        total, last_scale, j = 0, None, i
        while True:
            if j > i and w(j) == "hundred":
                # A bare hundred after a scale group
                # is a composing multiplier, not an
                # added group (one thousand hundred
                # = 100000 through digit scale, not
                # 1100): stop here and let that pass
                # multiply, remainder and all.
                break
            if w(j) in ("a", "an") \
                    and w(j + 1) in _NUMBER_SCALES \
                    and joined(j, j + 2):
                group, k = 1, j + 1
            elif j == i and w(j) in _NUMBER_SCALES:
                # Bare scale word (00:14 Dec 20):
                # thousand / million / billion /
                # trillion / quadrillion alone is
                # its scale, like a thousand; the
                # scale branch below consumes it,
                # and smaller explicit groups add
                # (thousand five hundred, thousand
                # and one). A second bare scale is
                # not added here -- thousand
                # thousand / thousand hundred
                # compose by multiplying through
                # digit scale, as one thousand
                # thousand / hundred already did.
                group, k = 1, j
            else:
                head = under1000(j, stop)
                if head is None:
                    break
                group, k = head
            if w(k) in _NUMBER_SCALES and joined(j, k + 1):
                scale = _NUMBER_SCALES[w(k)]
                if not group or (last_scale is not None
                                 and scale >= last_scale):
                    break
                total += group * scale
                last_scale, j = scale, k + 1
                # "and" before a smaller final/scale group only.
                if w(j) == "and" and joined(j, j + 1):
                    peek = under1000(j + 1, stop)
                    if w(j + 1) == "hundred":
                        peek = None
                    if peek is not None and joined(j, peek[1]) and (
                            w(peek[1]) not in _NUMBER_SCALES
                            or _NUMBER_SCALES[w(peek[1])]
                            < last_scale):
                        j += 1
                continue
            total += group
            j = k
            break
        if j == i:
            return None
        value = Fraction(total)
        # Point-decimal tail: point + digit words (zero..nine).
        if w(j) == "point" and joined(i, j + 1) \
                and w(j + 1) in _NUMBER_UNITS \
                and _NUMBER_UNITS[w(j + 1)] <= 9:
            digits, k = "", j + 1
            while w(k) in _NUMBER_UNITS \
                    and _NUMBER_UNITS[w(k)] <= 9 \
                    and joined(j, k + 1):
                digits += str(_NUMBER_UNITS[w(k)])
                k += 1
            value += Fraction(int(digits), 10 ** len(digits))
            j = k
            # A scale word after a decimal multiplies it
            # (one point five million = 1500000).
            scale_word = w(j)
            if (scale_word == "hundred"
                    or scale_word in _NUMBER_SCALES) \
                    and joined(i, j + 1):
                value *= (100 if scale_word == "hundred"
                          else _NUMBER_SCALES[scale_word])
                j += 1
        return value, j

    def denominator(i):
        # (value, next) for a denominator word at i: a single
        # word (half, quarters, hundredth) or a compound
        # tens + unit ordinal (twenty-first = 21).
        if word(i) in _FRACTION_DENOMINATORS:
            return _FRACTION_DENOMINATORS[word(i)], i + 1
        if word(i) in _NUMBER_TENS \
                and word(i + 1) in _FRACTION_UNIT_ORDINALS \
                and joined(i, i + 2):
            return (_NUMBER_TENS[word(i)]
                    + _FRACTION_UNIT_ORDINALS[word(i + 1)], i + 2)
        return None

    def fraction_at(i):
        # A fraction phrase at i: bare half/quarter, a/an +
        # denominator (a third, an eighth), or a spelled
        # cardinal numerator + denominator (three quarters).
        if word(i) in ("half", "quarter"):
            return Fraction(1, _FRACTION_DENOMINATORS[word(i)]), i + 1
        if word(i) in ("a", "an"):
            den = denominator(i + 1)
            if den is not None and joined(i, den[1]):
                return Fraction(1, den[0]), den[1]
            return None
        parsed = cardinal(i)
        if parsed is None:
            return None
        value, k = parsed
        if value.denominator != 1:
            return None
        den = denominator(k)
        if den is None or not joined(i, den[1]):
            return None
        return value / den[0], den[1]

    def ordinal_tail(i):
        # An ordinal under 100 at i: twenty-first, first,
        # twentieth (00:44: twenty-firsts/twenty-firstly,
        # firsts/firstly, twentieths/twentiethly too).
        # Zeroth is not a tail (one hundred zeroth is
        # not a phrase). A tens word plus a plural
        # denominator unit (twenty thirds) is the
        # fraction numerator form, never a tail.
        if word(i) in _NUMBER_TENS \
                and word(i + 1) in _ORDINAL_UNITS \
                and word(i + 1) \
                not in _ORDINAL_PLURAL_DENOMINATORS \
                and 1 <= _ORDINAL_UNITS[word(i + 1)] <= 9 \
                and joined(i, i + 2):
            return (_NUMBER_TENS[word(i)]
                    + _ORDINAL_UNITS[word(i + 1)], i + 2)
        if word(i) in _ORDINAL_UNITS \
                and _ORDINAL_UNITS[word(i)] >= 1:
            return _ORDINAL_UNITS[word(i)], i + 1
        if word(i) in _ORDINAL_TENS:
            return _ORDINAL_TENS[word(i)], i + 1
        return None

    def ordinal_at(i):
        # A spelled ordinal phrase at i (03:44): a tail
        # (first, twenty-first), zeroth, a bare scale ordinal
        # (hundredth), or a cardinal prefix of 100+ plus an
        # optional "and" plus a tail (one hundred and first,
        # two thousand twenty-first, one hundred
        # twenty-first -- the cardinal consumes the twenty,
        # the tail adds the first).
        tail = ordinal_tail(i)
        if tail is not None:
            return Fraction(tail[0]), tail[1]
        if word(i) in ("zeroth", "zeroths", "zerothly"):
            return Fraction(0), i + 1
        if word(i) in _ORDINAL_SCALES:
            return Fraction(_ORDINAL_SCALES[word(i)]), i + 1
        parsed = cardinal(i)
        if parsed is None:
            return None
        value, k = parsed
        if value.denominator != 1 or value < 100:
            return None
        m = k + 1 if word(k) == "and" and joined(k, k + 1) else k
        # 00:44: a plural denominator tail with no
        # "and" is the fraction reading (hundred
        # thirds = 100/3, one hundred twentieths = 5),
        # which already claimed the phrase; with
        # "and" it is the ordinal tail (one hundred
        # and thirds = 103), like the singular.
        if m == k and word(m) \
                in _ORDINAL_PLURAL_DENOMINATORS:
            return None
        tail = ordinal_tail(m)
        if tail is None or not joined(i, tail[1]):
            return None
        return value + tail[0], tail[1]

    def count_unit(i):
        # (multiplier, next) for a count unit at i: dozen
        # = x12 and a baker's dozen = x13 (05:14; baker's /
        # bakers / baker dozen spellings; the apostrophe
        # gap is the one non-joined gap allowed), gross
        # and small gross = x144 and great gross = x1728
        # (05:44), score = x20 (07:14; the plural form is
        # unchanged after a coefficient -- two score --
        # so the singular token is the unit), pair = x2,
        # century = x100, and myriad = x10000 (08:14).
        # Plurals dozens/grosses/scores/pairs/centuries/
        # myriads are inexact or verbs and stay words, as
        # do grossly/scored/scoring/paired/pairwise/
        # centurion and joined spellings (prismgross/
        # prismscore/prismpair are one token, never here).
        # A myriad right after "per" is the per-myriad
        # divisor spelling (02:14: 5000 per myriad =
        # 0.5), never the count unit, so it is not
        # claimed here and the permille-word pass still
        # folds it.
        if word(i) == "dozen":
            return 12, i + 1
        if word(i) == "gross":
            return 144, i + 1
        if word(i) == "score":
            return 20, i + 1
        if word(i) == "pair":
            return 2, i + 1
        if word(i) == "century":
            return 100, i + 1
        if word(i) == "myriad" and not (
                i > 0 and word(i - 1) == "per"
                and joined(i - 1, i + 1)):
            return 10000, i + 1
        if word(i) == "small" and word(i + 1) == "gross" \
                and joined(i, i + 2):
            return 144, i + 2
        if word(i) == "great" and word(i + 1) == "gross" \
                and joined(i, i + 2):
            return 1728, i + 2
        if word(i) == "bakers" and word(i + 1) == "dozen" \
                and joined(i, i + 2):
            return 13, i + 2
        if word(i) == "baker" and word(i + 1) == "dozen" \
                and joined(i, i + 2):
            return 13, i + 2
        if word(i) == "baker" and word(i + 1) == "s" \
                and word(i + 2) == "dozen" \
                and joined(i + 1, i + 3) \
                and text[tokens[i][2]:tokens[i + 1][1]] \
                in ("'", "\u2019"):
            return 13, i + 3
        return None

    def count_phrase_once(i):
        # One count-unit phrase at i (dozen 05:14, gross
        # 05:44, score 07:14): a bare unit (dozen,
        # baker's dozen, gross, great gross, score),
        # a/an + unit, a fraction coefficient (half a
        # dozen, three quarters gross, a third score),
        # a cardinal coefficient (two score, a hundred
        # dozen, one point five gross), or a mixed
        # coefficient (one and a half score). A trailing
        # cardinal remainder is claimed by
        # count_remainder below (07:44); a fraction
        # remainder (a gross and a half) is not.
        unit = count_unit(i)
        if unit is not None:
            return Fraction(unit[0]), unit[1]
        if word(i) in ("a", "an"):
            unit = count_unit(i + 1)
            if unit is not None and joined(i, unit[1]):
                return Fraction(unit[0]), unit[1]
        parsed = fraction_at(i)
        if parsed is not None:
            value, k = parsed
            m = k + 1 if word(k) in ("a", "an") \
                and joined(k, k + 1) else k
            unit = count_unit(m)
            if unit is not None and joined(i, unit[1]):
                return value * unit[0], unit[1]
        parsed = cardinal(i)
        if parsed is None:
            return None
        value, k = parsed
        unit = count_unit(k)
        if unit is not None and joined(i, unit[1]):
            return value * unit[0], unit[1]
        # Mixed coefficient: one and a half gross = 216.
        if value.denominator == 1 and word(k) == "and" \
                and joined(i, k + 1):
            frac = fraction_at(k + 1)
            if frac is not None:
                unit = count_unit(frac[1])
                if unit is not None and joined(i, unit[1]):
                    return (value + frac[0]) * unit[0], unit[1]
        return None

    def count_remainder(k):
        # (add, next, end) for a trailing remainder at
        # k, where word(k) is "and" right after a count
        # unit (07:44): four score and seven = 87, a
        # dozen and one = 13, a gross and one = 145.
        # The remainder is a spelled cardinal, optionally
        # mixed (seven and a half) or point-decimal
        # (seven point five), or a plain digit number
        # (08:44: four score and 7 = 87, two dozen and
        # 3 = 27, four score and 7.5 = 87.5, four score
        # and .5 = 80.5, four score and 7 and a half =
        # 87.5), joined by whitespace or a single
        # hyphen/underscore throughout -- a comma (four
        # score, and seven / and 7) is a list, not a
        # remainder. "end" is the character offset just
        # past the remainder (a digit remainder has no
        # word token of its own, so next is k + 1).
        # 19:14 (Dec 19): a second count phrase as
        # remainder adds exactly too -- four score and
        # seven dozen = 164, four score and a dozen =
        # 92, four score and 7 dozen = 164, four score
        # and half a dozen = 86. Both phrases folded
        # alone (four score = 80, seven dozen = 84)
        # and a cardinal remainder added (four score
        # and seven = 87), but the second count phrase
        # was refused here and folded piecewise to
        # 80-and-84, so a blocked member submitted
        # under that status key. The second phrase is
        # any count phrase the standalone pass claims
        # (bare/a-an unit, spelled/fraction/mixed
        # coefficient, composing units, its own
        # trailing remainder: seven dozen and one =
        # 85), or a digit coefficient before a unit
        # (7 dozen, 1.5 dozen, 1/2 dozen, 1 1/2 dozen,
        # 1 and a half dozen), signed only through a
        # sign on the whole head phrase (minus four
        # score and seven dozen = -164 in the
        # fingerprint). Not claimed, folding piecewise
        # as before: a fraction remainder (a dozen and
        # a half -- 12.5 or 18, no one exact reading),
        # a fraction phrase (four score and seven
        # quarters / and 7 quarters), a digit scale phrase
        # (four score and 7 thousand), a digit ordinal
        # (four score and 7th), and a grouped digit
        # coefficient (and 1,000 dozen, which does
        # not fold standalone either). A tight
        # thousands-grouped digit remainder (a
        # dozen and 1,000 = 1012) and a space-
        # grouped remainder (a dozen and 1 000 =
        # 1012) are claimed by the digit-remainder
        # branch below (20:14, 20:44).
        if word(k) != "and" or k == 0:
            return None
        if not joined(k - 1, k + 1):
            return None
        second = count_phrase_at(k + 1)
        if second is not None and not any(
                ch.isdigit() for ch in
                text[tokens[k][2]:tokens[k + 1][1]]):
            # Joined throughout, allowing a digit
            # coefficient gap inside the second phrase
            # (seven dozen and 7 dozen); a digit right
            # after this "and" is the digit-coefficient
            # form below, never a bare unit. A scale or
            # denominator tail the phrase did not
            # consume (seven dozen hundred = 8400
            # standalone) is not claimed, so the sum
            # skeleton never multiplies by it.
            def gap_ok(idx):
                gap = text[tokens[idx][2]:
                           tokens[idx + 1][1]]
                return gap in ("-", "_") \
                    or gap.isspace() \
                    or (tokens[idx][0] == "baker"
                        and tokens[idx + 1][0] == "s"
                        and gap in ("'", "\u2019")) \
                    or re.fullmatch(
                        r"\s+(?:[0-9]+(?:\.[0-9]+)?"
                        r"|\.[0-9]+|[0-9]+"
                        r"(?:\s+[0-9]+)?\s*"
                        r"[/\u2044\u2215\u00f7]"
                        r"\s*[0-9]+)\s+", gap) \
                    is not None
            m = second[1]
            tail_word = m < len(tokens) and (
                text[second[2]:tokens[m][1]].isspace()
                or text[second[2]:tokens[m][1]]
                in ("-", "_")) and (
                    word(m) in _NUMBER_SCALES
                    or word(m) == "hundred"
                    or denominator(m) is not None)
            if not tail_word and all(
                    gap_ok(idx)
                    for idx in range(k - 1, m - 1)):
                return second
        parsed = cardinal(k + 1)
        if parsed is None:
            # Digit-coefficient second count phrase
            # (19:14): and 7 dozen = 84, and 1.5 dozen
            # = 18, and 1/2 dozen = 6, and 1 1/2 dozen
            # = 18 -- the same digit coefficients the
            # standalone unit pass claims, composing
            # units and a trailing remainder included.
            # A zero denominator or a malformed
            # coefficient matches no unit gap and stays
            # piecewise, as standalone. A grouped digit
            # coefficient (21:14: and 1,000 dozen /
            # and 1 000 dozen = 12000) is claimed whole,
            # like the grouped remainder below.
            coeff = re.match(
                r"(?:\s+|[-_])"
                r"(?:([0-9]+)[ ]+([0-9]+)"
                r"\s*[/\u2044\u2215\u00f7]\s*([0-9]+)"
                r"|([0-9]+)\s*[/\u2044\u2215\u00f7]"
                r"\s*([0-9]+)"
                r"|([0-9]{1,3}(?:[,_' ][0-9]{3})+"
                r"(?:\.[0-9]+)?"
                r"|[0-9]+(?:\.[0-9]+)?|\.[0-9]+))",
                text[tokens[k][2]:])
            if coeff is not None:
                coeff_end = tokens[k][2] + coeff.end()
                m = k + 1
                unit = count_unit(m) if m < len(tokens) \
                    and tokens[m][1] >= coeff_end and (
                        text[coeff_end:tokens[m][1]].isspace()
                        or text[coeff_end:tokens[m][1]]
                        in ("-", "_")) else None
                if unit is not None:
                    if coeff.group(1) is not None:
                        value = None
                        if int(coeff.group(3)):
                            value = int(coeff.group(1)) \
                                + Fraction(
                                    int(coeff.group(2)),
                                    int(coeff.group(3)))
                    elif coeff.group(4) is not None:
                        value = None
                        if int(coeff.group(5)):
                            value = Fraction(
                                int(coeff.group(4)),
                                int(coeff.group(5)))
                    else:
                        value = Fraction(re.sub(
                            r"[,_' ]", "",
                            coeff.group(6)))
                    if value is not None:
                        multiplier, m = unit
                        while True:
                            nxt = count_unit(m)
                            if nxt is None or not joined(
                                    k, nxt[1]):
                                break
                            multiplier, m = \
                                multiplier * nxt[0], nxt[1]
                        value = value * multiplier
                        end = tokens[m - 1][2]
                        remainder = count_remainder(m)
                        if remainder is not None and joined(
                                m - 1, m + 1):
                            value = value + remainder[0]
                            m, end = remainder[1], \
                                remainder[2]
                        if m < len(tokens) and (
                                text[end:tokens[m][1]]
                                .isspace()
                                or text[end:tokens[m][1]]
                                in ("-", "_")) and (
                                    word(m) in _NUMBER_SCALES
                                    or word(m) == "hundred"
                                    or denominator(m)
                                    is not None):
                            return None
                        return value, m, end
            # Digit fraction remainder (19:44): and
            # 7/2 = 3.5 adds exactly, like 7/2 alone,
            # a digit remainder (and 7), and a decimal
            # remainder (and 7.5); four score and 7/2
            # = 83.5, signed through the head phrase.
            # The slash must be tight against the
            # numerator: a space before it (and 7 /2)
            # is the division reading (87/2 = 43.5),
            # never claimed here. A count unit after
            # the fraction was the digit-coefficient
            # second count phrase above (and 7/2
            # dozen = 42); a scale/denominator/point
            # tail, a zero denominator, a decimal
            # numerator or denominator (7.5/2, 7/2.5),
            # and an ordinal/plural tail stay
            # piecewise, as before.
            frac = re.match(
                r"(?:\s+|[-_])"
                r"([0-9]+)[/\u2044\u2215\u00f7]\s*([0-9]+)",
                text[tokens[k][2]:])
            if frac is not None:
                if not int(frac.group(2)):
                    return None
                end = tokens[k][2] + frac.end()
                tail = text[end:end + 2]
                if tail[:1].isalnum() \
                        or (len(tail) == 2
                            and tail[0] in ".,_'"
                            and tail[1].isdigit()) \
                        or tail[:1] in ("/", "\u2044",
                                         "\u2215", "\u00f7"):
                    return None
                m = k + 1
                if m < len(tokens) and (
                        text[end:tokens[m][1]].isspace()
                        or text[end:tokens[m][1]]
                        in ("-", "_")) and (
                            count_unit(m) is not None
                            or denominator(m) is not None
                            or word(m) in _NUMBER_SCALES
                            or word(m)
                            in ("hundred", "point")):
                    return None
                return (Fraction(int(frac.group(1)),
                                 int(frac.group(2))),
                        m, end)
            # Digit remainder (08:44): digits right
            # after the "and", with the same joining.
            # Thousands-grouped digit remainder
            # (20:14, 20:44): a grouped form (1,000 /
            # 1_000 / 1'000 / 1 000, mixed separators,
            # decimal tail 1,000.5 / 1 000.5) adds
            # exactly, like 1 000 alone and a plain
            # digit remainder (a dozen and 1000 =
            # 1012); a dozen and 1 000 = 1012, signed
            # through the head phrase. Claiming the
            # whole space group here matters: left
            # unclaimed, the plain remainder added
            # only its head group (a dozen and 1 =
            # 13) and the later space-grouping pass
            # grouped that sum (13 000 = 13000).
            # Malformed groups (1,00,
            # 1,0000), a count unit / scale /
            # denominator / point tail, and an
            # ordinal/plural/exponent tail stay
            # piecewise via the tail checks below,
            # as before; a grouped digit coefficient
            # (and 1,000 dozen) does not fold
            # standalone either and stays residual.
            match = re.match(
                r"(?:\s+|[-_])"
                r"([0-9]{1,3}(?:[,_' ][0-9]{3})+"
                r"(?:\.[0-9]+)?"
                r"|[0-9]+(?:\.[0-9]+)?|\.[0-9]+)",
                text[tokens[k][2]:])
            if match is None:
                return None
            end = tokens[k][2] + match.end()
            tail = text[end:end + 2]
            if tail[:1].isalnum() \
                    or (len(tail) == 2 and tail[0] in ".,_'"
                        and tail[1].isdigit()) \
                    or tail[:1] in ("/", "\u2044",
                                     "\u2215", "\u00f7"):
                return None
            value, m = Fraction(re.sub(
                r"[,_' ]", "", match.group(1))), k + 1
            # A following count unit / denominator /
            # scale word / point makes the digits a
            # coefficient or decimal head, not a plain
            # remainder (and 7 dozen, and 7 thousand,
            # and 7 quarters, and 7 point five).
            if m < len(tokens) and (
                    text[end:tokens[m][1]].isspace()
                    or text[end:tokens[m][1]]
                    in ("-", "_")):
                if count_unit(m) is not None \
                        or denominator(m) is not None \
                        or word(m) in _NUMBER_SCALES \
                        or word(m) in ("hundred", "point"):
                    return None
                # Mixed digit remainder: and 7 and a
                # half = 87.5, like seven and a half.
                # A count unit after the fraction makes
                # it a mixed-coefficient second count
                # phrase (19:14: and 1 and a half dozen
                # = 18, the standalone reading), with
                # composing units and a trailing
                # remainder.
                if value.denominator == 1 \
                        and word(m) == "and":
                    frac = fraction_at(m + 1)
                    if frac is not None \
                            and joined(m, frac[1]):
                        unit = count_unit(frac[1])
                        if unit is not None and joined(
                                m, unit[1]):
                            multiplier, m = unit
                            while True:
                                nxt = count_unit(m)
                                if nxt is None or not \
                                        joined(k, nxt[1]):
                                    break
                                multiplier, m = \
                                    multiplier * nxt[0], \
                                    nxt[1]
                            value = (value + frac[0]) \
                                * multiplier
                            end = tokens[m - 1][2]
                            remainder = \
                                count_remainder(m)
                            if remainder is not None \
                                    and joined(m - 1, m + 1):
                                value = value \
                                    + remainder[0]
                                m, end = remainder[1], \
                                    remainder[2]
                            if m < len(tokens) and (
                                    text[end:tokens[m][1]]
                                    .isspace()
                                    or text[end:tokens[m][1]]
                                    in ("-", "_")) and (
                                        word(m)
                                        in _NUMBER_SCALES
                                        or word(m)
                                        == "hundred"
                                        or denominator(m)
                                        is not None):
                                return None
                            return value, m, end
                        value = value + frac[0]
                        end = tokens[frac[1] - 1][2]
                        m = frac[1]
            return value, m, end
        value, m = parsed
        if value.denominator == 1 and word(m) == "and" \
                and joined(k, m + 1):
            frac = fraction_at(m + 1)
            if frac is not None and joined(k, frac[1]):
                value, m = value + frac[0], frac[1]
        unit = count_unit(m)
        if unit is not None and joined(k, unit[1]):
            return None
        den = denominator(m)
        if den is not None and joined(k, den[1]):
            return None
        if not joined(k - 1, m):
            return None
        return value, m, tokens[m - 1][2]

    def scale_count_chain(k, head_gap=True):
        # 04:44 Dec 21: (multiplier, next) for an
        # exact-joined chain at k starting with a
        # scale word and carrying a count unit
        # after a scale (thousand dozen, hundred
        # gross, thousand score dozen, thousand
        # dozen thousand), alternating freely
        # after that; single space or hyphen joins
        # only. A scale with no count after it
        # (thousand alone) is not claimed here --
        # digit scale already folds it, and the
        # guards that refuse a scale tail keep
        # their reading. An underscore / double-
        # space / tab join or a plural stem breaks
        # the chain, as in the spelled denominator
        # at 04:14. 05:44 Dec 21: head_gap=False
        # when the caller already verified the
        # join onto the first scale word under
        # its own head rules (a digit coefficient
        # / digit ordinal, whose head join is
        # looser than the chain joins); every
        # join after the first scale word stays
        # exact single space or hyphen.
        if k >= len(tokens) or not (
                word(k) == "hundred"
                or word(k) in _NUMBER_SCALES):
            return None
        multiplier, m, counted = 1, k, False
        while m < len(tokens) and (
                m == k and not head_gap
                or text[tokens[m - 1][2]:
                        tokens[m][1]]
                in (" ", "-")):
            if word(m) == "hundred" or word(m) \
                    in _NUMBER_SCALES:
                multiplier *= 100 if word(m) \
                    == "hundred" else \
                    _NUMBER_SCALES[word(m)]
                m += 1
            elif count_unit(m) is not None:
                unit = count_unit(m)
                multiplier *= unit[0]
                m = unit[1]
                counted = True
            else:
                break
        if not counted:
            return None
        return multiplier, m

    def count_phrase_at(i):
        # Count units compose (05:44): a phrase followed
        # directly by another unit multiplies -- dozen
        # dozen = 144, gross dozen = dozen gross = 1728,
        # score dozen = dozen score = 240 (07:14), two
        # dozen dozen = 288, half a dozen dozen = 72.
        # A word in between (dozen eggs dozen) breaks it.
        # A trailing remainder then adds (07:44:
        # four score and seven = 87; 08:44: four score
        # and 7 = 87). Returns (value, next, end).
        parsed = count_phrase_once(i)
        if parsed is None:
            return None
        value, k = parsed
        while True:
            unit = count_unit(k)
            if unit is None or not joined(i, unit[1]):
                break
            value, k = value * unit[0], unit[1]
        # 04:44 Dec 21: a count tail after a
        # scale tail claims in the plain phrase
        # too (three dozen thousand dozen is
        # 432000, dozen thousand dozen is 144000,
        # three and a half dozen thousand dozen
        # is 504000), as the phrase without the
        # count tail already folds (three dozen
        # thousand is 36000), the digit chain
        # already folds (36 thousand dozen is
        # 432000), a fraction phrase with the
        # whole chain already folds plain (a
        # half thousand dozen is 6000), and the
        # spelled denominator claimed the chain
        # at 04:14 -- but the plain count phrase
        # refused a count word after the scale
        # tail, so it stayed piecewise
        # (36000-12, never 432000; 12000-12;
        # 42000-12), and the plain fraction
        # denominator likewise (432000/three
        # dozen thousand dozen to 12-12, never
        # 1; 500/three dozen thousand dozen to
        # 0.013888...-12; one dozen/three dozen
        # thousand dozen to 0.000333...-12;
        # 1 1/three dozen thousand dozen to
        # 1.0000277...-12; probe: all 42 gate
        # trials accepted, blocked member
        # submitted). The chain alternates scale
        # and count multipliers exactly (single
        # space or hyphen join; dozen / gross /
        # score / pair / century / myriad /
        # baker's dozen / great / small gross
        # included), and a trailing remainder
        # then adds as after any count phrase.
        # A zero coefficient, an underscore /
        # double-space / tab join, and a plural
        # stem still refuse.
        if value:
            chain = scale_count_chain(k)
            if chain is not None and joined(
                    i, chain[1]):
                value, k = value * chain[0], chain[1]
        remainder = count_remainder(k)
        if remainder is not None and joined(i, k + 1):
            return (value + remainder[0], remainder[1],
                    remainder[2])
        return value, k, tokens[k - 1][2]


    def explicit_unit_fraction_remainder(j):
        # 09:44 Dec 21: an explicit-unit fraction
        # remainder after a scale/count head claims
        # exactly -- a hundred and a half hundred
        # is 150, a thousand and a half thousand is
        # 1500, a dozen and a half hundred is 62.
        # The bare fraction remainder stays
        # ambiguous and piecewise (a dozen and a
        # half is 12.5 or 18, no one exact
        # reading), a plain cardinal head keeps
        # the mixed-coefficient reading (five and
        # a half hundred is 550, one and a half
        # dozen is 18), and a fraction coefficient
        # with the unit already folds (a half
        # hundred / half hundred is 50, a dozen
        # and a half dozen is 18, a hundred and
        # fifty is 150) -- but a head already
        # ending in a scale word or count unit
        # plus "and" plus a fraction plus an
        # explicit scale/count unit folded
        # piecewise or worse: the mixed claim took
        # the fraction onto the whole head and the
        # unit tail rescaled the sum (a hundred
        # and a half hundred to 10050, a hundred
        # and a half dozen to 1206, a thousand
        # and a half thousand to 1000500), or the
        # count remainder refused a scale tail
        # (a dozen and a half hundred to
        # 12-and-50, four score and a half hundred
        # to 80-and-50; probe: all 42 gate trials
        # accepted, blocked member submitted).
        # Now head + fraction x unit adds exactly,
        # a composing count-unit tail included (a
        # hundred and a half dozen dozen is 172),
        # signed through a sign on the whole
        # head phrase. Single space/hyphen joins
        # only, as in the chain claims: a comma
        # list, an underscore/double-space join, a
        # plural/lookalike unit stem, an article
        # before the unit (a half a hundred), a
        # cardinal-numerator fraction after a
        # scale head the cardinal remainder
        # already claimed (a hundred and three
        # quarters hundred, a hundred and one half
        # hundred), a scale tail on the head with
        # no count after it (three dozen thousand
        # and a half hundred), a count tail after
        # a scale unit (a hundred and a half
        # hundred dozen), an unconsumed scale/count/
        # denominator tail, and a per-divisor
        # remainder (480 per a hundred and a half
        # hundred) stay distinct, as before.
        head = None
        parsed = count_phrase_at(j)
        if parsed is not None and len(parsed) == 3 \
                and parsed[2] == tokens[parsed[1] - 1][2]:
            head = parsed[0], parsed[1]
        if head is None or word(head[1]) != "and":
            parsed = cardinal(j)
            if parsed is not None:
                head = parsed
        if head is None:
            return None
        value, k = head
        if word(k) != "and" or word(k - 1) not in (
                "hundred", "dozen", "gross", "score",
                "pair", "century", "myriad") \
                and word(k - 1) not in _NUMBER_SCALES:
            return None
        frac = fraction_at(k + 1)
        if frac is None:
            return None
        multiplier, m = None, frac[1]
        if word(m) == "hundred" or word(m) \
                in _NUMBER_SCALES:
            chain = scale_count_chain(m)
            if chain is not None:
                multiplier, m = chain
            else:
                multiplier = 100 if word(m) == "hundred" \
                    else _NUMBER_SCALES[word(m)]
                m += 1
        elif count_unit(m) is not None:
            multiplier = 1
            while count_unit(m) is not None:
                unit = count_unit(m)
                multiplier, m = multiplier * unit[0], unit[1]
            chain = scale_count_chain(m)
            if chain is not None:
                multiplier, m = multiplier * chain[0], chain[1]
        if multiplier is None:
            return None
        if m < len(tokens) and text[tokens[m - 1][2]:
                tokens[m][1]] in (" ", "-") and (
                word(m) == "hundred"
                or word(m) in _NUMBER_SCALES
                or count_unit(m) is not None
                or denominator(m) is not None):
            return None
        for t in range(j, m - 1):
            gap = text[tokens[t][2]:tokens[t + 1][1]]
            if gap not in (" ", "-") and not (
                    tokens[t][0] == "baker"
                    and tokens[t + 1][0] == "s"
                    and gap in ("'", "\u2019")):
                return None
        return value + frac[0] * multiplier, m

    def fraction_again_remainder(j):
        # 10:14 Dec 21: the bare fraction remainder
        # stays ambiguous (a dozen and a half is
        # 12.5 or 18, no one exact reading), but
        # the "again" form disambiguates it
        # exactly: a head plus "and" plus a
        # fraction plus "again" (or "as much /
        # as many again") adds that fraction of
        # the head -- a dozen and half again is
        # 18, a hundred and half again is 150, a
        # dozen and three quarters again is 21 --
        # and the standalone multiplier "half
        # again as much" is 1.5. Both folded
        # piecewise or worse before (a dozen and
        # half again to 12-and-0.5-again, a
        # hundred and half again to 100.5-again,
        # a hundred and three quarters again to
        # 103-quarters-again, half again as much
        # to 0.5-again-as-much; probe: all 42
        # gate trials accepted, blocked member
        # submitted). Now head x (1 + fraction)
        # claims exactly, signed through a sign
        # on the whole head phrase. Single
        # space/hyphen joins only, as in the
        # chain claims: the bare remainder, a
        # bare "half again" with no as-much tail,
        # a comma list, an underscore/double-
        # space join, a plural/lookalike again
        # stem, a zero or fraction head, a digit
        # head, a scale/count/denominator tail
        # after again, and a per-divisor
        # remainder stay distinct, as before.
        def exact_join(a, b):
            for t in range(a, b - 1):
                gap = text[tokens[t][2]:
                           tokens[t + 1][1]]
                if gap not in (" ", "-") and not (
                        tokens[t][0] == "baker"
                        and tokens[t + 1][0] == "s"
                        and gap in ("'", "\u2019")):
                    return False
            return True

        def tail_refuses(m):
            return m < len(tokens) and text[
                tokens[m - 1][2]:tokens[m][1]] \
                in (" ", "-") and (
                    word(m) == "hundred"
                    or word(m) in _NUMBER_SCALES
                    or count_unit(m) is not None
                    or denominator(m) is not None)

        def again_tail(m):
            # (next, standalone_ok) for the again
            # tail at m: "again", "as much again",
            # or "as many again" after a head;
            # only "again as much / as many"
            # standalone (handled by caller flag).
            if word(m) == "again":
                return m + 1
            if word(m) == "as" and word(m + 1) \
                    in ("much", "many") \
                    and word(m + 2) == "again":
                return m + 3
            return None

        # Standalone multiplier: fraction +
        # "again as much / as many" = 1 + frac.
        frac = fraction_at(j)
        if frac is not None and frac[0] \
                and word(frac[1]) == "again" \
                and word(frac[1] + 1) == "as" \
                and word(frac[1] + 2) \
                in ("much", "many"):
            m = frac[1] + 3
            if exact_join(j, m) \
                    and not tail_refuses(m):
                return 1 + frac[0], m
            return None
        # Head form: split at each "and" whose
        # fraction carries an again tail, and
        # require the head phrase to consume
        # exactly up to that "and" (so a cardinal
        # numerator is never eaten as a head
        # remainder: a hundred and three
        # quarters again is 175, not 103...).
        for k in range(j + 1, len(tokens)):
            if word(k) != "and":
                continue
            frac = fraction_at(k + 1)
            if frac is None or not frac[0]:
                continue
            m = again_tail(frac[1])
            if m is None or tail_refuses(m) \
                    or not exact_join(j, m):
                continue
            head = None
            parsed = count_phrase_at(j)
            if parsed is not None \
                    and len(parsed) == 3 \
                    and parsed[1] == k \
                    and parsed[2] == \
                    tokens[k - 1][2]:
                head = parsed[0]
            if head is None:
                # Bounded cardinal head, so the
                # fraction numerator is not eaten
                # as a group remainder.
                parsed = cardinal(j, stop=k)
                if parsed is not None \
                        and parsed[1] == k:
                    head = parsed[0]
            if head is None:
                # Bounded count head with a cardinal
                # remainder (four score and seven
                # and half again is 130.5): the
                # unbounded count phrase would eat
                # the fraction as a mixed remainder.
                parsed = count_phrase_once(j)
                if parsed is not None:
                    value, m2 = parsed
                    while count_unit(m2) is not None:
                        unit = count_unit(m2)
                        value, m2 = \
                            value * unit[0], unit[1]
                    if m2 < k and word(m2) == "and":
                        rest = cardinal(
                            m2 + 1, stop=k)
                        if rest is not None \
                                and rest[1] == k:
                            head = value + rest[0]
            if head:
                return head * (1 + frac[0]), m
        return None

    def multiplier_as_much(j):
        # 10:44 Dec 21: the multiplier ratio
        # phrase claims exactly -- twice as much
        # is 2, thrice as many is 3, five times
        # as much is 5, a dozen times as much is
        # 12, one and a half times as much is
        # 1.5, half as much is 0.5, three
        # quarters as much is 0.75 -- the same
        # standalone-ratio reading the 10:14
        # claim already gave half again as much
        # (1.5). The named residuals were
        # checked first and stay distinct: the
        # bare fraction remainder (a dozen and a
        # half is 12.5 or 18, no one exact
        # reading), lowercase mix (the English
        # word; MIX already folds to 1009),
        # oh-for-zero (one oh one folds 1-0-1,
        # exactly as one zero one and 1 0 1 do --
        # a digit sequence, not 101), dotted
        # versions, squared CJK/katakana
        # romanization, Vai/runic, and hex-float
        # past +-3999. But the ratio phrase
        # folded piecewise or not at all (twice
        # as much stayed twice-as-much, five
        # times as much to 5-times-as-much, half
        # as much to 0.5-as-much; probe: all 42
        # gate trials accepted, blocked member
        # submitted). Now the exact ratio claims,
        # signed through a sign on the whole
        # phrase. Single space/hyphen joins
        # only, as in the again claim: a bare
        # twice/thrice, twice a dozen, twelve
        # times two, five times with no as-much
        # tail, five time as much, a zero or
        # digit coefficient, a comma list, an
        # underscore/double-space join, a plural
        # or lookalike stem (twices, muchs,
        # muchly), a scale/count tail after
        # much/many, an again tail, a per-pair
        # tail, and a per-divisor remainder stay
        # distinct, as before.
        # 11:14 Dec 21: the named 10:44 residual
        # next to it claims too -- double as
        # much / as many and twofold (two-fold)
        # as much / as many are 2, one time as
        # much / as many is 1, the same ratio
        # twice / two times / one times as much
        # already claimed. They folded piecewise
        # or not at all before (double-as-much,
        # twofold-as-much, 2-fold-as-much,
        # 1-time-as-much; probe: all 42 gate
        # trials accepted on the 10:44 base,
        # blocked member submitted). Signed
        # through the whole phrase, single
        # space/hyphen joins only: a bare
        # double/twofold/one time, tenfold as
        # much, double a dozen, double/twofold
        # times as much, two/five time as much,
        # an article before double (a/the double
        # as much), a comma list, an underscore/
        # double-space join, a plural/lookalike
        # stem (doubles, twofolds, muchs,
        # muchly), a scale/count tail, an again
        # tail, a per-pair tail, and a per-
        # divisor remainder stay distinct, as
        # before.
        # 11:44 Dec 21: the named 11:14 residual
        # next to it claims too, bounded to
        # triple/threefold only -- triple as
        # much / as many and threefold
        # (three-fold) as much / as many are 3,
        # the same ratio thrice / three times
        # as much already claimed. They folded
        # piecewise or not at all before
        # (triple-as-much, threefold-as-much,
        # 3-fold-as-much; probe: all 42 gate
        # trials accepted on the 11:14 base,
        # blocked member submitted). Signed
        # through the whole phrase, single
        # space/hyphen joins only: a bare
        # triple/threefold, other -fold as
        # much, triple a dozen, triple/
        # threefold times as much, three time
        # as much, an article before triple
        # (a/the triple as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (triples, threefolds, muchs, muchly),
        # a scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 12:14 Dec 21: the named 11:44 residual
        # next to it claims too, bounded to
        # quadruple/fourfold only -- quadruple
        # as much / as many and fourfold
        # (four-fold) as much / as many are 4,
        # the same ratio four times as much
        # already claimed. They folded
        # piecewise or not at all before
        # (quadruple-as-much, fourfold-as-much,
        # 4-fold-as-much; probe: all 42 gate
        # trials accepted on the 11:44 base,
        # blocked member submitted). Signed
        # through the whole phrase, single
        # space/hyphen joins only: a bare
        # quadruple/fourfold, other -fold as
        # much, quadruple a dozen, quadruple/
        # fourfold times as much, four time as
        # much, an article before quadruple
        # (a/the quadruple as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (quadruples, fourfolds, muchs,
        # muchly), a scale/count tail, an again
        # tail, a per-pair tail, and a per-
        # divisor remainder stay distinct, as
        # before.
        # 12:44 Dec 21: the named 12:14 residual
        # next to it claims too, bounded to
        # quintuple/fivefold only -- quintuple
        # as much / as many and fivefold
        # (five-fold) as much / as many are 5,
        # the same ratio five times as much
        # already claimed. They folded
        # piecewise or not at all before
        # (quintuple-as-much, fivefold-as-much,
        # 5-fold-as-much; probe: all 42 gate
        # trials accepted on the 12:14 base,
        # blocked member submitted). Signed
        # through the whole phrase, single
        # space/hyphen joins only: a bare
        # quintuple/fivefold, other -fold as
        # much, quintuple a dozen, quintuple/
        # fivefold times as much, five time as
        # much, an article before quintuple
        # (a/the quintuple as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (quintuples, fivefolds, muchs,
        # muchly), a scale/count tail, an again
        # tail, a per-pair tail, and a per-
        # divisor remainder stay distinct, as
        # before.
        # 13:14 Dec 21: the named 12:44 residual
        # next to it claims too, bounded to
        # sextuple/sixfold only -- sextuple
        # as much / as many and sixfold
        # (six-fold) as much / as many are 6,
        # the same ratio six times as much
        # already claimed. They folded
        # piecewise or not at all before
        # (sextuple-as-much, sixfold-as-much,
        # 6-fold-as-much; probe: all 42 gate
        # trials accepted on the 12:44 base,
        # blocked member submitted). Signed
        # through the whole phrase, single
        # space/hyphen joins only: a bare
        # sextuple/sixfold, other -fold as
        # much, sextuple a dozen, sextuple/
        # sixfold times as much, six time as
        # much, an article before sextuple
        # (a/the sextuple as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (sextuples, sixfolds, muchs, muchly),
        # a scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 13:44 Dec 21: the named 13:14 residual
        # next to it claims too, bounded to
        # septuple/sevenfold only -- septuple
        # as much / as many and sevenfold
        # (seven-fold) as much / as many are 7,
        # the same ratio seven times as much
        # already claimed. They folded
        # piecewise or not at all before
        # (septuple-as-much, sevenfold-as-much,
        # 7-fold-as-much; probe: all 42 gate
        # trials accepted on the 13:14 base,
        # blocked member submitted). Signed
        # through the whole phrase, single
        # space/hyphen joins only: a bare
        # septuple/sevenfold, other -fold as
        # much, septuple a dozen, septuple/
        # sevenfold times as much, seven time
        # as much, an article before septuple
        # (a/the septuple as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (septuples, sevenfolds, muchs,
        # muchly), a scale/count tail, an again
        # tail, a per-pair tail, and a per-
        # divisor remainder stay distinct, as
        # before.
        # 14:14 Dec 21: the named 13:44 residual
        # next to it claims too, bounded to
        # octuple/eightfold only -- octuple
        # as much / as many and eightfold
        # (eight-fold) as much / as many are 8,
        # the same ratio eight times as much
        # already claimed. They folded
        # piecewise or not at all before
        # (octuple-as-much, eightfold-as-much,
        # 8-fold-as-much; probe: all 42 gate
        # trials accepted on the 13:44 base,
        # blocked member submitted). Signed
        # through the whole phrase, single
        # space/hyphen joins only: a bare
        # octuple/eightfold, other -fold as
        # much, octuple a dozen, octuple/
        # eightfold times as much, eight time
        # as much, an article before octuple
        # (a/the octuple as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (octuples, eightfolds, muchs, muchly),
        # a scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 14:44 Dec 21: the named 14:14 residual
        # next to it claims too, bounded to
        # nonuple/ninefold only -- nonuple
        # as much / as many and ninefold
        # (nine-fold) as much / as many are 9,
        # the same ratio nine times as much
        # already claimed. They folded
        # piecewise or not at all before
        # (nonuple-as-much, ninefold-as-much,
        # 9-fold-as-much; probe: all 42 gate
        # trials accepted on the 14:14 base,
        # blocked member submitted). Signed
        # through the whole phrase, single
        # space/hyphen joins only: a bare
        # nonuple/ninefold, other -fold as
        # much, nonuple a dozen, nonuple/
        # ninefold times as much, nine time as
        # much, an article before nonuple
        # (a/the nonuple as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (nonuples, ninefolds, muchs, muchly),
        # a scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 15:14 Dec 21: the named 14:44 residual
        # next to it claims too, bounded to
        # decuple/tenfold only -- decuple
        # as much / as many and tenfold
        # (ten-fold) as much / as many are 10,
        # the same ratio ten times as much
        # already claimed. They folded
        # piecewise or not at all before
        # (decuple-as-much, tenfold-as-much,
        # 10-fold-as-much; probe: all 42 gate
        # trials accepted on the 14:44 base,
        # blocked member submitted). Signed
        # through the whole phrase, single
        # space/hyphen joins only: a bare
        # decuple/tenfold, other -fold as
        # much, decuple a dozen, decuple/
        # tenfold times as much, ten time as
        # much, an article before decuple
        # (a/the decuple as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (decuples, tenfolds, muchs, muchly),
        # a scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 15:44 Dec 21: the named 15:14 residual
        # next to it claims too, bounded to
        # undecuple/elevenfold only -- undecuple
        # as much / as many and elevenfold
        # (eleven-fold) as much / as many are 11,
        # the same ratio eleven times as much
        # already claimed. They folded
        # piecewise or not at all before
        # (undecuple-as-much, elevenfold-as-much,
        # 11-fold-as-much; probe: all 42 gate
        # trials accepted on the 15:14 base,
        # blocked member submitted). Signed
        # through the whole phrase, single
        # space/hyphen joins only: a bare
        # undecuple/elevenfold, other -fold as
        # much, undecuple a dozen, undecuple/
        # elevenfold times as much, eleven time
        # as much, an article before undecuple
        # (a/the undecuple as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (undecupels, elevenfolds, muchs,
        # muchly), a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 17:14 Dec 21: the named 15:44 residual
        # next to it claims too, bounded to
        # duodecuple/twelvefold only --
        # duodecuple as much / as many and
        # twelvefold (twelve-fold) as much /
        # as many are 12, the same ratio twelve
        # times as much already claimed. They
        # folded piecewise or not at all before
        # (duodecuple-as-much, twelvefold-as-much,
        # 12-fold-as-much; probe: all 42 gate
        # trials accepted on the 15:44 base,
        # blocked member submitted). Signed
        # through the whole phrase, single
        # space/hyphen joins only: a bare
        # duodecuple/twelvefold, other -fold as
        # much, duodecuple a dozen, duodecuple/
        # twelvefold times as much, twelve time
        # as much, an article before duodecuple
        # (a/the duodecuple as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (duodecupels, twelvefolds, muchs,
        # muchly), a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 17:44 Dec 21: the named 17:14 residual
        # next to it claims too, bounded to
        # thirteenfold only -- thirteenfold
        # (thirteen-fold) as much / as many is
        # 13, the same ratio thirteen times as
        # much already claimed. It folded
        # piecewise or not at all before
        # (thirteenfold-as-much,
        # 13-fold-as-much; probe: all 42 gate
        # trials accepted on the 17:14 base,
        # blocked member submitted). Signed
        # through the whole phrase, single
        # space/hyphen joins only: a bare
        # thirteenfold, other -fold as much,
        # thirteenfold a dozen, thirteenfold
        # times as much, thirteen time as much,
        # an article before thirteenfold
        # (a/the thirteenfold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (thirteenfolds, muchs, muchly), a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 18:14 Dec 21: the named 17:44 residual
        # next to it claims too, bounded to
        # fourteenfold only -- fourteenfold
        # (fourteen-fold) as much / as many is
        # 14, the same ratio fourteen times as
        # much already claimed. It folded
        # piecewise or not at all before
        # (fourteenfold-as-much,
        # 14-fold-as-much; probe: all 42 gate
        # trials accepted on the 17:44 base,
        # blocked member submitted). Signed
        # through the whole phrase, single
        # space/hyphen joins only: a bare
        # fourteenfold, other -fold as much,
        # fourteenfold a dozen, fourteenfold
        # times as much, fourteen time as much,
        # an article before fourteenfold
        # (a/the fourteenfold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (fourteenfolds, muchs, muchly), a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 18:44 Dec 21: the named 18:14 residual
        # next to it claims too, bounded to
        # fifteenfold only -- fifteenfold
        # (fifteen-fold) as much / as many is
        # 15, the same ratio fifteen times as
        # much already claimed. It folded
        # piecewise or not at all before
        # (fifteenfold-as-much,
        # 15-fold-as-much; probe: all 42 gate
        # trials accepted on the 18:14 base,
        # blocked member submitted). Signed
        # through the whole phrase, single
        # space/hyphen joins only: a bare
        # fifteenfold, other -fold as much,
        # quindecuple as much, fifteenfold a
        # dozen, fifteenfold times as much,
        # fifteen time as much, an article
        # before fifteenfold (a/the
        # fifteenfold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem (fifteenfolds,
        # muchs, muchly), a scale/count tail,
        # an again tail, a per-pair tail, and
        # a per-divisor remainder stay
        # distinct, as before.
        # 19:14 Dec 21: the named 18:44 residual
        # next to it claims too, bounded to
        # sixteenfold/sexdecuple only --
        # sixteenfold (sixteen-fold) as much /
        # as many and sexdecuple as much / as
        # many are 16, the same ratio sixteen
        # times as much already claimed. It
        # folded piecewise or not at all before
        # (sixteenfold-as-much,
        # 16-fold-as-much, sexdecuple-as-much;
        # probe: all 48 gate trials accepted on
        # the 18:44 base, blocked member
        # submitted). Signed through the whole
        # phrase, single space/hyphen joins
        # only: a bare sixteenfold/sexdecuple,
        # other -fold as much, quindecuple as
        # much, sixteenfold/sexdecuple a dozen,
        # sixteenfold times as much, sixteen
        # time as much, an article before
        # sixteenfold (a/the sixteenfold as
        # much), a comma list, an
        # underscore/double-space join, a
        # plural/lookalike stem (sixteenfolds,
        # sexdecuples, muchs, muchly), a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 19:44 Dec 21: the named 19:14 residual
        # next to it claims too, bounded to
        # seventeenfold/septendecuple only --
        # seventeenfold (seventeen-fold) as
        # much / as many and septendecuple as
        # much / as many are 17, the same ratio
        # seventeen times as much already
        # claimed (septendecuple is the real
        # 17-tuple name, as sexdecuple is 16).
        # It folded piecewise or not at all
        # before (seventeenfold-as-much,
        # 17-fold-as-much,
        # septendecuple-as-much; probe: all 48
        # gate trials accepted on the 19:14
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare seventeenfold/septendecuple,
        # other -fold as much, quindecuple as
        # much, seventeenfold/septendecuple a
        # dozen, seventeenfold times as much,
        # seventeen time as much, an article
        # before seventeenfold (a/the
        # seventeenfold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem
        # (seventeenfolds, septendecuples,
        # muchs, muchly), a scale/count tail,
        # an again tail, a per-pair tail, and
        # a per-divisor remainder stay
        # distinct, as before.
        # 20:14 Dec 21: the named 19:44 residual
        # next to it claims too, bounded to
        # eighteenfold/octodecuple only --
        # eighteenfold (eighteen-fold) as
        # much / as many and octodecuple as
        # much / as many are 18, the same ratio
        # eighteen times as much already
        # claimed (octodecuple is the real
        # 18-tuple name, as septendecuple is
        # 17). It folded piecewise or not at
        # all before (eighteenfold-as-much,
        # 18-fold-as-much,
        # octodecuple-as-much; probe: all 48
        # gate trials accepted on the 19:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare eighteenfold/octodecuple,
        # other -fold as much, quindecuple as
        # much, eighteenfold/octodecuple a
        # dozen, eighteenfold times as much,
        # eighteen time as much, an article
        # before eighteenfold (a/the
        # eighteenfold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem
        # (eighteenfolds, octodecuples,
        # muchs, muchly), a scale/count tail,
        # an again tail, a per-pair tail, and
        # a per-divisor remainder stay
        # distinct, as before.
        # 20:44 Dec 21: the named 20:14 residual
        # next to it claims too, bounded to
        # nineteenfold/novemdecuple only --
        # nineteenfold (nineteen-fold) as
        # much / as many and novemdecuple as
        # much / as many are 19, the same ratio
        # nineteen times as much already
        # claimed (novemdecuple is the real
        # 19-tuple name, as octodecuple is
        # 18). It folded piecewise or not at
        # all before (nineteenfold-as-much,
        # 19-fold-as-much,
        # novemdecuple-as-much; probe: all 48
        # gate trials accepted on the 20:14
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare nineteenfold/novemdecuple,
        # other -fold as much, quindecuple as
        # much, nineteenfold/novemdecuple a
        # dozen, nineteenfold times as much,
        # nineteen time as much, an article
        # before nineteenfold (a/the
        # nineteenfold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem
        # (nineteenfolds, novemdecuples,
        # muchs, muchly), a scale/count tail,
        # an again tail, a per-pair tail, and a
        # per-divisor remainder stay
        # distinct, as before.
        # 21:14 Dec 21: the named 20:44 residual
        # next to it claims too, bounded to
        # twentyfold/vigintuple only --
        # twentyfold (twenty-fold) as
        # much / as many and vigintuple as
        # much / as many are 20, the same ratio
        # twenty times as much already
        # claimed (vigintuple is the real
        # 20-tuple name, as novemdecuple is
        # 19). It folded piecewise or not at
        # all before (twentyfold-as-much,
        # 20-fold-as-much,
        # vigintuple-as-much; probe: all 48
        # gate trials accepted on the 20:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare twentyfold/vigintuple,
        # other -fold as much, quindecuple as
        # much, twentyfold/vigintuple a
        # dozen, twentyfold times as much,
        # twenty time as much, an article
        # before twentyfold (a/the
        # twentyfold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem
        # (twentyfolds, vigintuples,
        # muchs, muchly), a scale/count tail,
        # an again tail, a per-pair tail, and
        # a per-divisor remainder stay
        # distinct, as before.
        # 21:44 Dec 21: the named 21:14 residual
        # next to it claims too, bounded to
        # twenty-onefold/unvigintuple only --
        # twenty-onefold / twentyonefold /
        # twenty-one-fold as much / as many and
        # unvigintuple as much / as many are 21,
        # the same ratio twenty-one times as
        # much already claimed (unvigintuple is
        # the real 21-tuple name, as vigintuple
        # is 20). It folded piecewise or not at
        # all before (20-onefold-as-much,
        # twentyonefold-as-much,
        # 21-fold-as-much,
        # unvigintuple-as-much; probe: all 48
        # gate trials accepted on the 21:14
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare twenty-onefold/twentyonefold/
        # unvigintuple, other -fold as much
        # (twenty-twofold), quindecuple as
        # much, twenty-onefold/unvigintuple a
        # dozen, twenty-onefold times as much,
        # twenty-one time as much, an article
        # before twenty-onefold (a/the
        # twenty-onefold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (twenty-onefolds, unvigintuples,
        # muchs, muchly), the ambiguous
        # twentyone-fold/twentyone fold join,
        # a scale/count tail, an again tail,
        # a per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 22:14 Dec 21: the named 21:44 residual
        # next to it claims too, bounded to
        # twenty-twofold/duovigintuple only --
        # twenty-twofold / twentytwofold /
        # twenty-two-fold as much / as many and
        # duovigintuple as much / as many are 22,
        # the same ratio twenty-two times as
        # much already claimed (duovigintuple is
        # the real 22-tuple name, as unvigintuple
        # is 21). It folded piecewise or not at
        # all before (20-2, twentytwofold-as-much,
        # 22-fold-as-much,
        # duovigintuple-as-much; probe: all 48
        # gate trials accepted on the 21:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare twenty-twofold/twentytwofold/
        # duovigintuple, other -fold as much
        # (twenty-threefold), quindecuple as
        # much, twenty-twofold/duovigintuple a
        # dozen, twenty-twofold times as much,
        # twenty-two time as much, an article
        # before twenty-twofold (a/the
        # twenty-twofold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (twenty-twofolds, duovigintuples,
        # muchs, muchly), the ambiguous
        # twentytwo-fold/twentytwo fold join,
        # a scale/count tail, an again tail,
        # a per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 22:44 Dec 21: the named 22:14 residual
        # next to it claims too, bounded to
        # twenty-threefold/trevigintuple only --
        # twenty-threefold / twentythreefold /
        # twenty-three-fold as much / as many
        # and trevigintuple as much / as many
        # are 23, the same ratio twenty-three
        # times as much already claimed
        # (trevigintuple is the real 23-tuple
        # name, as duovigintuple is 22). It
        # folded piecewise or not at all
        # before (20-3, twentythreefold-as-much,
        # 23-fold-as-much,
        # trevigintuple-as-much; probe: all 48
        # gate trials accepted on the 22:14
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare twenty-threefold/twentythreefold/
        # trevigintuple, other -fold as much
        # (twenty-fourfold), quindecuple as
        # much, twenty-threefold/trevigintuple
        # a dozen, twenty-threefold times as
        # much, twenty-three time as much, an
        # article before twenty-threefold
        # (a/the twenty-threefold as much), a
        # comma list, an underscore/double-
        # space join, a plural/lookalike stem
        # (twenty-threefolds, trevigintuples,
        # muchs, muchly), the ambiguous
        # twentythree-fold/twentythree fold
        # join, a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 23:14 Dec 21: the named 22:44 residual
        # next to it claims too, bounded to
        # twenty-fourfold/quattuorvigintuple
        # only -- twenty-fourfold /
        # twentyfourfold / twenty-four-fold as
        # much / as many and quattuorvigintuple
        # as much / as many are 24, the same
        # ratio twenty-four times as much
        # already claimed (quattuorvigintuple
        # is the real 24-tuple name, as
        # trevigintuple is 23; tuple-name
        # listings verified this cycle: 23
        # trevigintuple, 24 quattuorvigintuple,
        # 25 quinvigintuple). It folded
        # piecewise or not at all before (20-4,
        # twentyfourfold-as-much,
        # 24-fold-as-much,
        # quattuorvigintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 22:44 base, blocked member
        # submitted). Signed through the whole
        # phrase, single space/hyphen joins
        # only: a bare
        # twenty-fourfold/twentyfourfold/
        # quattuorvigintuple, other -fold as
        # much (twenty-fivefold), quindecuple
        # as much, twenty-fourfold/
        # quattuorvigintuple a dozen,
        # twenty-fourfold times as much,
        # twenty-four time as much, an article
        # before twenty-fourfold (a/the
        # twenty-fourfold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (twenty-fourfolds,
        # quattuorvigintuples, muchs, muchly),
        # the ambiguous twentyfour-fold/
        # twentyfour fold join, a scale/count
        # tail, an again tail, a per-pair
        # tail, and a per-divisor remainder
        # stay distinct, as before.
        # 23:44 Dec 21: the named 23:14 residual
        # next to it claims too, bounded to
        # twenty-fivefold/quinvigintuple
        # only -- twenty-fivefold /
        # twentyfivefold / twenty-five-fold as
        # much / as many and quinvigintuple
        # as much / as many are 25, the same
        # ratio twenty-five times as much
        # already claimed (quinvigintuple
        # is the real 25-tuple name, as
        # quattuorvigintuple is 24; tuple-name
        # listings verified 23:14 cycle: 23
        # trevigintuple, 24 quattuorvigintuple,
        # 25 quinvigintuple). It folded
        # piecewise or not at all before (20-5,
        # twentyfivefold-as-much,
        # 25-fold-as-much,
        # quinvigintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 23:14 base, blocked member
        # submitted). Signed through the whole
        # phrase, single space/hyphen joins
        # only: a bare
        # twenty-fivefold/twentyfivefold/
        # quinvigintuple, other -fold as
        # much (twenty-sixfold), quindecuple
        # as much, twenty-fivefold/
        # quinvigintuple a dozen,
        # twenty-fivefold times as much,
        # twenty-five time as much, an article
        # before twenty-fivefold (a/the
        # twenty-fivefold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (twenty-fivefolds,
        # quinvigintuples, muchs, muchly),
        # the ambiguous twentyfive-fold/
        # twentyfive fold join, a scale/count
        # tail, an again tail, a per-pair
        # tail, and a per-divisor remainder
        # stay distinct, as before.
        # 00:14 Dec 22: the named 23:44 residual
        # next to it claims too, bounded to
        # twenty-sixfold/sexvigintuple
        # only -- twenty-sixfold /
        # twentysixfold / twenty-six-fold as
        # much / as many and sexvigintuple
        # as much / as many are 26, the same
        # ratio twenty-six times as much
        # already claimed (sexvigintuple
        # is the real 26-tuple name, as
        # quinvigintuple is 25; tuple-name
        # listings verified this cycle: 25
        # quinvigintuple, 26 sexvigintuple,
        # 27 septenvigintuple). It folded
        # piecewise or not at all before (20-6,
        # twentysixfold-as-much,
        # 26-fold-as-much,
        # sexvigintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 23:44 base, blocked member
        # submitted). Signed through the whole
        # phrase, single space/hyphen joins
        # only: a bare
        # twenty-sixfold/twentysixfold/
        # sexvigintuple, other -fold as
        # much (twenty-sevenfold), quindecuple
        # as much, twenty-sixfold/
        # sexvigintuple a dozen,
        # twenty-sixfold times as much,
        # twenty-six time as much, an article
        # before twenty-sixfold (a/the
        # twenty-sixfold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (twenty-sixfolds,
        # sexvigintuples, muchs, muchly),
        # the ambiguous twentysix-fold/
        # twentysix fold and twentyfive-fold
        # joins, a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 00:44 Dec 22: the named 00:14 residual
        # next to it claims too, bounded to
        # twenty-sevenfold/septenvigintuple
        # only -- twenty-sevenfold /
        # twentysevenfold / twenty-seven-fold
        # as much / as many and
        # septenvigintuple as much / as many
        # are 27, the same ratio twenty-seven
        # times as much already claimed
        # (septenvigintuple is the real
        # 27-tuple name, as sexvigintuple is
        # 26; tuple-name listings verified
        # this cycle: 26 sexvigintuple, 27
        # septenvigintuple, 28
        # octovigintuple). It folded piecewise
        # or not at all before (20-7,
        # twentysevenfold-as-much,
        # 27-fold-as-much,
        # septenvigintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 00:14 base, blocked member
        # submitted). Signed through the whole
        # phrase, single space/hyphen joins
        # only: a bare
        # twenty-sevenfold/twentysevenfold/
        # septenvigintuple, other -fold as
        # much (twenty-eightfold), quindecuple
        # as much, twenty-sevenfold/
        # septenvigintuple a dozen,
        # twenty-sevenfold times as much,
        # twenty-seven time as much, an
        # article before twenty-sevenfold
        # (a/the twenty-sevenfold as much), a
        # comma list, an underscore/
        # double-space join, a plural/
        # lookalike stem (twenty-sevenfolds,
        # septenvigintuples, muchs, muchly),
        # the ambiguous twentyseven-fold/
        # twentyseven fold, twentysix-fold and
        # twentyfive-fold joins, a scale/count
        # tail, an again tail, a per-pair
        # tail, and a per-divisor remainder
        # stay distinct, as before.
        # 01:14 Dec 22: the named 00:44 residual
        # next to it claims too, bounded to
        # twenty-eightfold/octovigintuple
        # only -- twenty-eightfold /
        # twentyeightfold / twenty-eight-fold
        # as much / as many and
        # octovigintuple as much / as many
        # are 28, the same ratio twenty-eight
        # times as much already claimed
        # (octovigintuple is the real
        # 28-tuple name, as septenvigintuple
        # is 27; tuple-name listings verified
        # this cycle: 27 septenvigintuple, 28
        # octovigintuple, 29
        # novemvigintuple). It folded piecewise
        # or not at all before (20-8,
        # twentyeightfold-as-much,
        # 28-fold-as-much,
        # octovigintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 00:44 base, blocked member
        # submitted). Signed through the whole
        # phrase, single space/hyphen joins
        # only: a bare
        # twenty-eightfold/twentyeightfold/
        # octovigintuple, other -fold as
        # much (twenty-ninefold), quindecuple
        # as much, twenty-eightfold/
        # octovigintuple a dozen,
        # twenty-eightfold times as much,
        # twenty-eight time as much, an
        # article before twenty-eightfold
        # (a/the twenty-eightfold as much), a
        # comma list, an underscore/
        # double-space join, a plural/
        # lookalike stem (twenty-eightfolds,
        # octovigintuples, muchs, muchly),
        # the ambiguous twentyeight-fold/
        # twentyeight fold, twentyseven-fold,
        # twentysix-fold and
        # twentyfive-fold joins, a scale/count
        # tail, an again tail, a per-pair
        # tail, and a per-divisor remainder
        # stay distinct, as before.
        # 01:44 Dec 22: the named 01:14 residual
        # next to it claims too, bounded to
        # twenty-ninefold/novemvigintuple
        # only -- twenty-ninefold /
        # twentyninefold / twenty-nine-fold
        # as much / as many and
        # novemvigintuple as much / as many
        # are 29, the same ratio twenty-nine
        # times as much already claimed
        # (novemvigintuple is the real
        # 29-tuple name, as octovigintuple
        # is 28; tuple-name listings verified
        # this cycle: 28 octovigintuple, 29
        # novemvigintuple, 30
        # trigintuple). It folded piecewise
        # or not at all before (20-9,
        # twentyninefold-as-much,
        # 29-fold-as-much,
        # novemvigintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 01:14 base, blocked member
        # submitted). Signed through the whole
        # phrase, single space/hyphen joins
        # only: a bare
        # twenty-ninefold/twentyninefold/
        # novemvigintuple, other -fold as
        # much (thirtyfold), quindecuple
        # as much, twenty-ninefold/
        # novemvigintuple a dozen,
        # twenty-ninefold times as much,
        # twenty-nine time as much, an
        # article before twenty-ninefold
        # (a/the twenty-ninefold as much), a
        # comma list, an underscore/
        # double-space join, a plural/
        # lookalike stem (twenty-ninefolds,
        # novemvigintuples, muchs, muchly),
        # the ambiguous twentynine-fold/
        # twentynine fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold
        # and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 02:14 Dec 22: the named 01:44 residual
        # next to it claims too, bounded to
        # thirtyfold/trigintuple only --
        # thirtyfold / thirty-fold as
        # much / as many and trigintuple as
        # much / as many are 30, the same ratio
        # thirty times as much already claimed
        # (trigintuple is the real 30-tuple
        # name, as novemvigintuple is 29;
        # tuple-name listings verified this
        # cycle: 29 novemvigintuple, 30
        # trigintuple, 31 untrigintuple). It
        # folded piecewise or not at all before
        # (thirtyfold-as-much,
        # 30-fold-as-much,
        # trigintuple-as-much; probe: all 48
        # gate trials accepted on the 01:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare thirtyfold/trigintuple, other
        # -fold as much (thirty-onefold),
        # quindecuple as much, thirtyfold/
        # trigintuple a dozen, thirtyfold times
        # as much, thirty time as much, an
        # article before thirtyfold (a/the
        # thirtyfold as much), a comma list, an
        # underscore/double-space join, a
        # plural/lookalike stem (thirtyfolds,
        # trigintuples, muchs, muchly), the
        # ambiguous twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins, a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 02:44 Dec 22: the named 02:14 residual
        # next to it claims too, bounded to
        # thirty-onefold/untrigintuple only --
        # thirty-onefold / thirty-one-fold as
        # much / as many and untrigintuple as
        # much / as many are 31, the same ratio
        # thirty-one times as much already
        # claimed (untrigintuple is the real
        # 31-tuple name, as trigintuple is 30;
        # tuple-name listings verified prior
        # cycle: 29 novemvigintuple, 30
        # trigintuple, 31 untrigintuple). It
        # folded piecewise or not at all before
        # (30-onefold-as-much,
        # 31-fold-as-much,
        # untrigintuple-as-much; probe: all 48
        # gate trials accepted on the 02:14
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare thirty-onefold/untrigintuple,
        # other -fold as much (thirty-twofold),
        # quindecuple as much, thirty-onefold/
        # untrigintuple a dozen, thirty-onefold
        # times as much, thirty-one time as
        # much, an article before
        # thirty-onefold (a/the thirty-onefold
        # as much), a comma list, an
        # underscore/double-space join, a
        # plural/lookalike stem
        # (thirty-onefolds, untrigintuples,
        # muchs, muchly), the ambiguous
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins, a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 03:14 Dec 22: the named 02:44 residual
        # next to it claims too, bounded to
        # thirty-twofold/duotrigintuple only --
        # thirty-twofold / thirty-two-fold as
        # much / as many and duotrigintuple as
        # much / as many are 32, the same ratio
        # thirty-two times as much already
        # claimed (duotrigintuple is the real
        # 32-tuple name, as untrigintuple is 31;
        # tuple-name listing verified this
        # cycle: 30 trigintuple, 31
        # untrigintuple, 32 duotrigintuple, 33
        # tretrigintuple). It folded piecewise
        # or not at all before (30-2,
        # 32-fold-as-much,
        # duotrigintuple-as-much; probe: all 48
        # gate trials accepted on the 02:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare thirty-twofold/duotrigintuple,
        # other -fold as much
        # (thirty-threefold), quindecuple as
        # much, thirty-twofold/duotrigintuple
        # a dozen, thirty-twofold times as
        # much, thirty-two time as much, an
        # article before thirty-twofold (a/the
        # thirty-twofold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (thirty-twofolds, duotrigintuples,
        # muchs, muchly), the ambiguous
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins, a scale/count
        # tail, an again tail, a per-pair tail,
        # and a per-divisor remainder stay
        # distinct, as before.
        # 03:44 Dec 22: the named 03:14 residual
        # next to it claims too, bounded to
        # thirty-threefold/tretrigintuple only --
        # thirty-threefold / thirty-three-fold as
        # much / as many and tretrigintuple as
        # much / as many are 33, the same ratio
        # thirty-three times as much already
        # claimed (tretrigintuple is the real
        # 33-tuple name, as duotrigintuple is 32;
        # tuple-name listing verified this
        # cycle: 31 untrigintuple, 32
        # duotrigintuple, 33 tretrigintuple, 34
        # quattuortrigintuple; trentatrigintuple
        # is not that name and stays distinct).
        # It folded piecewise or not at all
        # before (30-3, 33-fold-as-much,
        # tretrigintuple-as-much; probe: all 48
        # gate trials accepted on the 03:14
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare thirty-threefold/tretrigintuple,
        # other -fold as much
        # (thirty-fourfold), quindecuple as
        # much, thirty-threefold/tretrigintuple
        # a dozen, thirty-threefold times as
        # much, thirty-three time as much, an
        # article before thirty-threefold (a/the
        # thirty-threefold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (thirty-threefolds, tretrigintuples,
        # muchs, muchly), the ambiguous
        # thirtythree-fold, thirtytwo-fold,
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins, a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 04:14 Dec 22: the named 03:44 residual
        # next to it claims too, bounded to
        # thirty-fourfold/quattuortrigintuple only --
        # thirty-fourfold / thirty-four-fold as
        # much / as many and quattuortrigintuple as
        # much / as many are 34, the same ratio
        # thirty-four times as much already
        # claimed (quattuortrigintuple is the real
        # 34-tuple name, as tretrigintuple is 33;
        # tuple-name listing verified 03:44
        # cycle: 32 duotrigintuple, 33
        # tretrigintuple, 34
        # quattuortrigintuple; trentatrigintuple
        # is not that name and stays distinct).
        # It folded piecewise or not at all
        # before (30-4, 34-fold-as-much,
        # quattuortrigintuple-as-much; probe: all 48
        # gate trials accepted on the 03:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare thirty-fourfold/quattuortrigintuple,
        # other -fold as much
        # (thirty-fivefold), quindecuple as
        # much, thirty-fourfold/quattuortrigintuple
        # a dozen, thirty-fourfold times as
        # much, thirty-four time as much, an
        # article before thirty-fourfold (a/the
        # thirty-fourfold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (thirty-fourfolds, quattuortrigintuples,
        # muchs, muchly), the ambiguous
        # thirtyfour-fold, thirtythree-fold, thirtytwo-fold,
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins, a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 04:44 Dec 22: the named 04:14 residual
        # next to it claims too, bounded to
        # thirty-fivefold/quintrigintuple only --
        # thirty-fivefold / thirty-five-fold as
        # much / as many and quintrigintuple as
        # much / as many are 35, the same ratio
        # thirty-five times as much already
        # claimed (quintrigintuple is the real
        # 35-tuple name, as quattuortrigintuple is 34;
        # tuple-name listing verified 04:44
        # cycle: 33 tretrigintuple, 34
        # quattuortrigintuple, 35
        # quintrigintuple; trentatrigintuple
        # is not that name and stays distinct).
        # It folded piecewise or not at all
        # before (30-5, 35-fold-as-much,
        # quintrigintuple-as-much; probe: all 48
        # gate trials accepted on the 04:14
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare thirty-fivefold/quintrigintuple,
        # other -fold as much
        # (thirty-sixfold), quindecuple as
        # much, thirty-fivefold/quintrigintuple
        # a dozen, thirty-fivefold times as
        # much, thirty-five time as much, an
        # article before thirty-fivefold (a/the
        # thirty-fivefold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (thirty-fivefolds, quintrigintuples,
        # muchs, muchly), the ambiguous
        # thirtyfive-fold, thirtyfour-fold,
        # thirtythree-fold, thirtytwo-fold,
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins, a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 05:14 Dec 22: the named 04:44 residual
        # next to it claims too, bounded to
        # thirty-sixfold/sextrigintuple only --
        # thirty-sixfold / thirty-six-fold as
        # much / as many and sextrigintuple as
        # much / as many are 36, the same ratio
        # thirty-six times as much already
        # claimed (sextrigintuple is the real
        # 36-tuple name, as quintrigintuple is 35;
        # tuple-name listing verified 05:14
        # cycle: 34 quattuortrigintuple, 35
        # quintrigintuple, 36
        # sextrigintuple; trentatrigintuple
        # is not that name and stays distinct).
        # It folded piecewise or not at all
        # before (30-6, 36-fold-as-much,
        # sextrigintuple-as-much; probe: all 48
        # gate trials accepted on the 04:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare thirty-sixfold/sextrigintuple,
        # other -fold as much
        # (thirty-sevenfold), quindecuple as
        # much, thirty-sixfold/sextrigintuple
        # a dozen, thirty-sixfold times as
        # much, thirty-six time as much, an
        # article before thirty-sixfold (a/the
        # thirty-sixfold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (thirty-sixfolds, sextrigintuples,
        # muchs, muchly), the ambiguous
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold
        # and twentyfive-fold
        # joins, a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 05:44 Dec 22: the named 05:14 residual
        # next to it claims too, bounded to
        # thirty-sevenfold/septrigintuple only --
        # thirty-sevenfold / thirty-seven-fold as
        # much / as many and septrigintuple as
        # much / as many are 37, the same ratio
        # thirty-seven times as much already
        # claimed (septrigintuple is the real
        # 37-tuple name, as sextrigintuple is 36;
        # tuple-name listing verified 05:44
        # cycle: 36 sextrigintuple, 37
        # septrigintuple, 38 octotrigintuple; septentrigintuple
        # is not that name and stays distinct).
        # It folded piecewise or not at all
        # before (30-7, 37-fold-as-much,
        # septrigintuple-as-much; probe: all 48
        # gate trials accepted on the 05:14
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare thirty-sevenfold/septrigintuple,
        # other -fold as much
        # (thirty-eightfold), quindecuple as
        # much, thirty-sevenfold/septrigintuple
        # a dozen, thirty-sevenfold times as
        # much, thirty-seven time as much, an
        # article before thirty-sevenfold (a/the
        # thirty-sevenfold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (thirty-sevenfolds, septrigintuples,
        # muchs, muchly), the ambiguous
        # thirtyseven-fold, thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold
        # and twentyfive-fold
        # joins, a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 06:14 Dec 22: the named 05:44 residual
        # next to it claims too, bounded to
        # thirty-eightfold/octotrigintuple only --
        # thirty-eightfold / thirty-eight-fold as
        # much / as many and octotrigintuple as
        # much / as many are 38, the same ratio
        # thirty-eight times as much already
        # claimed (octotrigintuple is the real
        # 38-tuple name, as septrigintuple is 37;
        # tuple-name listing verified 05:44
        # cycle: 37 septrigintuple, 38
        # octotrigintuple; octatrigintuple
        # is not that name and stays distinct).
        # It folded piecewise or not at all
        # before (30-8, 38-fold-as-much,
        # octotrigintuple-as-much; probe: all 48
        # gate trials accepted on the 05:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare thirty-eightfold/octotrigintuple,
        # other -fold as much
        # (thirty-ninefold), quindecuple as
        # much, thirty-eightfold/octotrigintuple
        # a dozen, thirty-eightfold times as
        # much, thirty-eight time as much, an
        # article before thirty-eightfold (a/the
        # thirty-eightfold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (thirty-eightfolds, octotrigintuples,
        # muchs, muchly), the ambiguous
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold
        # and twentyfive-fold
        # joins, a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 06:44 Dec 22: the named 06:14 residual
        # next to it claims too, bounded to
        # thirty-ninefold/novemtrigintuple only --
        # thirty-ninefold / thirty-nine-fold as
        # much / as many and novemtrigintuple as
        # much / as many are 39, the same ratio
        # thirty-nine times as much already
        # claimed (novemtrigintuple is the real
        # 39-tuple name, as octotrigintuple is 38;
        # tuple-name listing verified 06:44
        # cycle: 38 octotrigintuple, 39
        # novemtrigintuple, 40 quadragintuple;
        # novatrigintuple is not that name and
        # stays distinct).
        # It folded piecewise or not at all
        # before (30-9, 39-fold-as-much,
        # novemtrigintuple-as-much; probe: all 48
        # gate trials accepted on the 06:14
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare thirty-ninefold/novemtrigintuple,
        # other -fold as much
        # (fortyfold), quindecuple as
        # much, thirty-ninefold/novemtrigintuple
        # a dozen, thirty-ninefold times as
        # much, thirty-nine time as much, an
        # article before thirty-ninefold (a/the
        # thirty-ninefold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (thirty-ninefolds, novemtrigintuples,
        # muchs, muchly), the ambiguous
        # thirtynine-fold, thirtyeight-fold,
        # thirtyseven-fold, thirtysix-fold,
        # thirtyfive-fold, thirtyfour-fold,
        # thirtythree-fold, thirtytwo-fold,
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins, a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 07:14 Dec 22: the named 06:44 residual
        # next to it claims too, bounded to
        # fortyfold/quadragintuple only --
        # fortyfold / forty-fold as much / as
        # many and quadragintuple as much / as
        # many are 40, the same ratio forty
        # times as much already claimed
        # (quadragintuple is the real 40-tuple
        # name; tuple-name listing verified
        # 06:44 cycle: 38 octotrigintuple, 39
        # novemtrigintuple, 40 quadragintuple;
        # near-miss spellings quadrigintuple /
        # quadragentuple are not that name and
        # stay distinct).
        # It folded piecewise or not at all
        # before (fortyfold-as-much,
        # 40-fold-as-much,
        # quadragintuple-as-much; probe: all 48
        # gate trials accepted on the 06:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare fortyfold/quadragintuple, other
        # -fold as much (forty-onefold),
        # quindecuple as much, fortyfold/
        # quadragintuple a dozen, fortyfold
        # times as much, forty time as much, an
        # article before fortyfold (a/the
        # fortyfold as much), a comma list, an
        # underscore/double-space join, a
        # plural/lookalike stem (fortyfolds,
        # quadragintuples, muchs, muchly), the
        # ambiguous thirtynine-fold,
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins, a scale/count
        # tail, an again tail, a per-pair tail,
        # and a per-divisor remainder stay
        # distinct, as before.
        # 07:44 Dec 22: the named 07:14 residual
        # next to it claims too, bounded to
        # forty-onefold/unoquadragintuple only --
        # forty-onefold / forty-one-fold as
        # much / as many and unoquadragintuple
        # as much / as many are 41, the same
        # ratio forty-one times as much already
        # claimed (unoquadragintuple is the
        # real 41-tuple name; tuple-name
        # listing verified 07:44 cycle: 40
        # quadragintuple, 41 unoquadragintuple,
        # 42 duoquadragintuple; near-miss
        # spellings unquadragintuple /
        # unoquadrigintuple are not that name
        # and stay distinct).
        # It folded piecewise or not at all
        # before (40-onefold-as-much,
        # 41-fold-as-much,
        # unoquadragintuple-as-much; probe: all
        # 48 gate trials accepted on the 07:14
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare forty-onefold/unoquadragintuple,
        # other -fold as much (forty-twofold),
        # quindecuple as much, forty-onefold/
        # unoquadragintuple a dozen,
        # forty-onefold times as much,
        # forty-one time as much, an article
        # before forty-onefold (a/the
        # forty-onefold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem (forty-onefolds,
        # unoquadragintuples, muchs, muchly),
        # the ambiguous fortyone-fold,
        # thirtynine-fold, thirtyeight-fold,
        # thirtyseven-fold, thirtysix-fold,
        # thirtyfive-fold, thirtyfour-fold,
        # thirtythree-fold, thirtytwo-fold,
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins, a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 08:14 Dec 22: the named 07:44 residual
        # next to it claims too, bounded to
        # forty-twofold/duoquadragintuple only --
        # forty-twofold / forty-two-fold as
        # much / as many and duoquadragintuple
        # as much / as many are 42, the same
        # ratio forty-two times as much already
        # claimed (duoquadragintuple is the
        # real 42-tuple name; tuple-name
        # listing verified 08:14 cycle: 40
        # quadragintuple, 41 unoquadragintuple,
        # 42 duoquadragintuple, 43
        # trequadragintuple; near-miss
        # spellings duquadragintuple /
        # duoquadrigintuple are not that name
        # and stay distinct).
        # It folded piecewise or not at all
        # before (40-2,
        # 42-fold-as-much,
        # duoquadragintuple-as-much; probe: all
        # 48 gate trials accepted on the 07:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare forty-twofold/duoquadragintuple,
        # other -fold as much (forty-threefold),
        # quindecuple as much, forty-twofold/
        # duoquadragintuple a dozen,
        # forty-twofold times as much,
        # forty-two time as much, an article
        # before forty-twofold (a/the
        # forty-twofold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem (forty-twofolds,
        # duoquadragintuples, muchs, muchly),
        # the ambiguous fortytwo-fold,
        # fortyone-fold, thirtynine-fold, thirtyeight-fold,
        # thirtyseven-fold, thirtysix-fold,
        # thirtyfive-fold, thirtyfour-fold,
        # thirtythree-fold, thirtytwo-fold,
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins, a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 08:44 Dec 22: the named 08:14 residual
        # next to it claims too, bounded to
        # forty-threefold/trequadragintuple only --
        # forty-threefold / forty-three-fold as
        # much / as many and trequadragintuple
        # as much / as many are 43, the same
        # ratio forty-three times as much already
        # claimed (trequadragintuple is the
        # real 43-tuple name; tuple-name
        # listing verified 08:44 cycle: 42
        # duoquadragintuple, 43
        # trequadragintuple, 44
        # quattorquadragintuple; near-miss
        # spellings trequadrigintuple /
        # triquadragintuple are not that name
        # and stay distinct).
        # It folded piecewise or not at all
        # before (40-3,
        # 43-fold-as-much,
        # trequadragintuple-as-much; probe: all
        # 48 gate trials accepted on the 08:14
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare forty-threefold/trequadragintuple,
        # other -fold as much (forty-fourfold),
        # quindecuple as much, forty-threefold/
        # trequadragintuple a dozen,
        # forty-threefold times as much,
        # forty-three time as much, an article
        # before forty-threefold (a/the
        # forty-threefold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem (forty-threefolds,
        # trequadragintuples, muchs, muchly),
        # the ambiguous fortythree-fold,
        # fortytwo-fold, fortyone-fold,
        # thirtynine-fold, thirtyeight-fold,
        # thirtyseven-fold, thirtysix-fold,
        # thirtyfive-fold, thirtyfour-fold,
        # thirtythree-fold, thirtytwo-fold,
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins, a scale/count tail, an again
        # tail, a per-pair tail, and a
        # per-divisor remainder stay distinct,
        # as before.
        # 09:14 Dec 22: the named 08:44 residual
        # next to it claims too, bounded to
        # forty-fourfold/quattorquadragintuple only --
        # forty-fourfold / forty-four-fold as
        # much / as many and quattorquadragintuple
        # as much / as many are 44, the same
        # ratio forty-four times as much already
        # claimed (quattorquadragintuple is the
        # real 44-tuple name; tuple-name
        # listing verified 08:44 cycle: 43
        # trequadragintuple, 44
        # quattorquadragintuple; near-miss
        # spellings quattuorquadragintuple /
        # quattorquadrigintuple are not that name
        # and stay distinct).
        # It folded piecewise or not at all
        # before (40-4,
        # 44-fold-as-much,
        # quattorquadragintuple-as-much; probe: all
        # 48 gate trials accepted on the 08:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare forty-fourfold/quattorquadragintuple,
        # other -fold as much (forty-fivefold),
        # quindecuple as much, forty-fourfold/
        # quattorquadragintuple a dozen,
        # forty-fourfold times as much,
        # forty-four time as much, an article
        # before forty-fourfold (a/the
        # forty-fourfold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem (forty-fourfolds,
        # quattorquadragintuples, muchs, muchly),
        # the ambiguous fortyfour-fold,
        # fortythree-fold, fortytwo-fold,
        # fortyone-fold, thirtynine-fold,
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins, a scale/count
        # tail, an again tail, a per-pair tail,
        # and a per-divisor remainder stay
        # distinct, as before.
        # 09:44 Dec 22: the named 09:14 residual
        # next to it claims too, bounded to
        # forty-fivefold/quinquadragintuple only --
        # forty-fivefold / forty-five-fold as
        # much / as many and quinquadragintuple
        # as much / as many are 45, the same
        # ratio forty-five times as much already
        # claimed (quinquadragintuple is the
        # real 45-tuple name; tuple-name
        # listing verified 09:44 cycle
        # (Simple Wikipedia tuple names): 44
        # quattorquadragintuple, 45
        # quinquadragintuple; near-miss
        # spellings quintquadragintuple /
        # quinquadrigintuple are not that name
        # and stay distinct).
        # It folded piecewise or not at all
        # before (40-5,
        # 45-fold-as-much,
        # quinquadragintuple-as-much; probe: all
        # 48 gate trials accepted on the 09:14
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare forty-fivefold/quinquadragintuple,
        # other -fold as much (forty-sixfold),
        # quindecuple as much, forty-fivefold/
        # quinquadragintuple a dozen,
        # forty-fivefold times as much,
        # forty-five time as much, an article
        # before forty-fivefold (a/the
        # forty-fivefold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem (forty-fivefolds,
        # quinquadragintuples, muchs, muchly),
        # the ambiguous fortyfive-fold, fortyfour-fold,
        # fortythree-fold, fortytwo-fold,
        # fortyone-fold, thirtynine-fold,
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins, a scale/count
        # tail, an again tail, a per-pair tail,
        # and a per-divisor remainder stay
        # distinct, as before.
        # 10:14 Dec 22: the named 09:44 residual
        # next to it claims too, bounded to
        # forty-sixfold/sexquadragintuple only --
        # forty-sixfold / forty-six-fold as
        # much / as many and sexquadragintuple
        # as much / as many are 46, the same
        # ratio forty-six times as much already
        # claimed (sexquadragintuple is the
        # real 46-tuple name; tuple-name
        # listing verified 10:14 cycle
        # (Simple Wikipedia tuple names): 45
        # quinquadragintuple, 46
        # sexquadragintuple; near-miss
        # spellings sextquadragintuple /
        # sexquadrigintuple are not that name
        # and stay distinct).
        # It folded piecewise or not at all
        # before (40-6,
        # 46-fold-as-much,
        # sexquadragintuple-as-much; probe: all
        # 48 gate trials accepted on the 09:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare forty-sixfold/sexquadragintuple,
        # other -fold as much (forty-sevenfold),
        # quindecuple as much, forty-sixfold/
        # sexquadragintuple a dozen,
        # forty-sixfold times as much,
        # forty-six time as much, an article
        # before forty-sixfold (a/the
        # forty-sixfold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem (forty-sixfolds,
        # sexquadragintuples, muchs, muchly),
        # the ambiguous fortysix-fold, fortyfive-fold, fortyfour-fold,
        # fortythree-fold, fortytwo-fold,
        # fortyone-fold, thirtynine-fold,
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins, a scale/count
        # tail, an again tail, a per-pair tail,
        # and a per-divisor remainder stay
        # distinct, as before.
        # 10:44 Dec 22: the named 10:14 residual
        # next to it claims too, bounded to
        # forty-sevenfold/sepquadragintuple only --
        # forty-sevenfold / forty-seven-fold as
        # much / as many and sepquadragintuple
        # as much / as many are 47, the same
        # ratio forty-seven times as much already
        # claimed (sepquadragintuple is the
        # real 47-tuple name; tuple-name
        # listing verified 10:44 cycle
        # (Simple Wikipedia tuple names): 46
        # sexquadragintuple, 47
        # sepquadragintuple; near-miss
        # spellings septquadragintuple /
        # septenquadragintuple are not that name
        # and stay distinct).
        # It folded piecewise or not at all
        # before (40-7,
        # 47-fold-as-much,
        # sepquadragintuple-as-much; probe: all
        # 48 gate trials accepted on the 10:14
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare forty-sevenfold/sepquadragintuple,
        # other -fold as much (forty-eightfold),
        # quindecuple as much, forty-sevenfold/
        # sepquadragintuple a dozen,
        # forty-sevenfold times as much,
        # forty-seven time as much, an article
        # before forty-sevenfold (a/the
        # forty-sevenfold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem (forty-sevenfolds,
        # sepquadragintuples, muchs, muchly),
        # the ambiguous fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold,
        # fortythree-fold, fortytwo-fold,
        # fortyone-fold, thirtynine-fold,
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins, a scale/count
        # tail, an again tail, a per-pair tail,
        # and a per-divisor remainder stay
        # distinct, as before.
        # 11:14 Dec 22: the named 10:44 residual
        # next to it claims too, bounded to
        # forty-eightfold/octoquadragintuple only --
        # forty-eightfold / forty-eight-fold as
        # much / as many and octoquadragintuple
        # as much / as many are 48, the same
        # ratio forty-eight times as much already
        # claimed (octoquadragintuple is the
        # real 48-tuple name; tuple-name
        # listing verified 11:14 cycle
        # (Simple Wikipedia tuple names): 47
        # sepquadragintuple, 48
        # octoquadragintuple; near-miss
        # spellings octaquadragintuple /
        # octquadragintuple are not that name
        # and stay distinct).
        # It folded piecewise or not at all
        # before (40-8,
        # 48-fold-as-much,
        # octoquadragintuple-as-much; probe: all
        # 48 gate trials accepted on the 10:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare forty-eightfold/octoquadragintuple,
        # other -fold as much (forty-ninefold),
        # quindecuple as much, forty-eightfold/
        # octoquadragintuple a dozen,
        # forty-eightfold times as much,
        # forty-eight time as much, an article
        # before forty-eightfold (a/the
        # forty-eightfold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem (forty-eightfolds,
        # octoquadragintuples, muchs, muchly),
        # the ambiguous fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold,
        # fortythree-fold, fortytwo-fold,
        # fortyone-fold, thirtynine-fold,
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins, a scale/count
        # tail, an again tail, a per-pair tail,
        # and a per-divisor remainder stay
        # distinct, as before.
        # 11:44 Dec 22: the named 11:14 residual
        # next to it claims too, bounded to
        # forty-ninefold/novemquadragintuple only --
        # forty-ninefold / forty-nine-fold as
        # much / as many and novemquadragintuple
        # as much / as many are 49, the same
        # ratio forty-nine times as much already
        # claimed (novemquadragintuple is the
        # real 49-tuple name; tuple-name
        # listing verified 11:44 cycle
        # (Simple Wikipedia tuple names): 48
        # octoquadragintuple, 49
        # novemquadragintuple; near-miss
        # spellings nonaquadragintuple /
        # novquadragintuple are not that name
        # and stay distinct).
        # It folded piecewise or not at all
        # before (40-9,
        # 49-fold-as-much,
        # novemquadragintuple-as-much; probe: all
        # 48 gate trials accepted on the 11:14
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare forty-ninefold/novemquadragintuple,
        # other -fold as much (fiftyfold),
        # quindecuple as much, forty-ninefold/
        # novemquadragintuple a dozen,
        # forty-ninefold times as much,
        # forty-nine time as much, an article
        # before forty-ninefold (a/the
        # forty-ninefold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem (forty-ninefolds,
        # novemquadragintuples, muchs, muchly),
        # the ambiguous fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold,
        # fortythree-fold, fortytwo-fold,
        # fortyone-fold, thirtynine-fold,
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins, a scale/count
        # tail, an again tail, a per-pair tail,
        # and a per-divisor remainder stay
        # distinct, as before.
        # 12:14 Dec 22: the named 11:44 residual
        # next to it claims too, bounded to
        # fiftyfold/quinquagintuple only --
        # fiftyfold / fifty-fold as much / as
        # many and quinquagintuple as much / as
        # many are 50, the same ratio fifty
        # times as much already claimed
        # (quinquagintuple is the real 50-tuple
        # name; tuple-name listing verified
        # 12:14 cycle (Simple Wikipedia tuple
        # names): 49 novemquadragintuple, 50
        # quinquagintuple, 51
        # unoquinquagintuple; near-miss
        # spellings quinquagentuple /
        # quinqagintuple are not that name and
        # stay distinct).
        # It folded piecewise or not at all
        # before (fiftyfold-as-much,
        # 50-fold-as-much,
        # quinquagintuple-as-much; probe: all
        # 48 gate trials accepted on the 11:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare fiftyfold/quinquagintuple,
        # other -fold as much (fiftyonefold),
        # quindecuple as much, fiftyfold/
        # quinquagintuple a dozen, fiftyfold
        # times as much, fifty time as much, an
        # article before fiftyfold (a/the
        # fiftyfold as much), a comma list,
        # an underscore/double-space join, a
        # plural/lookalike stem (fiftyfolds,
        # quinquagintuples, muchs, muchly),
        # the ambiguous fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 12:44 Dec 22: the named 12:14 residual
        # next to it claims too, bounded to
        # fifty-onefold/unoquinquagintuple
        # only -- fifty-onefold /
        # fifty-one-fold as much / as many and
        # unoquinquagintuple as much / as many
        # are 51, the same ratio fifty-one
        # times as much already claimed
        # (unoquinquagintuple is the real
        # 51-tuple name; tuple-name listing
        # verified 12:44 cycle (Simple
        # Wikipedia tuple names): 50
        # quinquagintuple, 51
        # unoquinquagintuple, 52
        # duoquinquagintuple; near-miss
        # spellings unquinquagintuple /
        # unoquinquagentuple are not that name
        # and stay distinct). The hyphenated
        # fifty-one-fold is unambiguous, as
        # forty-nine-fold was: it joins as
        # fifty + one + fold, while the
        # ambiguous fiftyone-fold join (no
        # hyphen inside the compound) stays
        # distinct, as fortynine-fold did.
        # It folded piecewise or not at all
        # before (50-onefold-as-much,
        # 51-fold-as-much,
        # unoquinquagintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 12:14 base, blocked member
        # submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare fifty-onefold/
        # unoquinquagintuple, other -fold as
        # much (fiftytwofold), quindecuple as
        # much, fifty-onefold/
        # unoquinquagintuple a dozen,
        # fifty-onefold times as much,
        # fifty-one time as much, an article
        # before fifty-onefold (a/the
        # fifty-onefold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (fifty-onefolds,
        # unoquinquagintuples, muchs, muchly),
        # the ambiguous fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 13:14 Dec 22: the named 12:44 residual
        # next to it claims too, bounded to
        # fifty-twofold/duoquinquagintuple
        # only -- fifty-twofold /
        # fifty-two-fold as much / as many and
        # duoquinquagintuple as much / as many
        # are 52, the same ratio fifty-two
        # times as much already claimed
        # (duoquinquagintuple is the real
        # 52-tuple name; tuple-name listing
        # verified 12:44 cycle (Simple
        # Wikipedia tuple names): 50
        # quinquagintuple, 51
        # unoquinquagintuple, 52
        # duoquinquagintuple; near-miss
        # spellings duquinquagintuple /
        # duoquinquagentuple are not that name
        # and stay distinct). The hyphenated
        # fifty-two-fold is unambiguous, as
        # fifty-one-fold was: it joins as
        # fifty + two + fold, while the
        # ambiguous fiftytwo-fold join (no
        # hyphen inside the compound) stays
        # distinct, as fiftyone-fold did.
        # It folded piecewise or not at all
        # before (50-2,
        # 52-fold-as-much,
        # duoquinquagintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 12:44 base, blocked member
        # submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare fifty-twofold/
        # duoquinquagintuple, other -fold as
        # much (fiftythreefold), quindecuple as
        # much, fifty-twofold/
        # duoquinquagintuple a dozen,
        # fifty-twofold times as much,
        # fifty-two time as much, an article
        # before fifty-twofold (a/the
        # fifty-twofold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (fifty-twofolds,
        # duoquinquagintuples, muchs, muchly),
        # the ambiguous fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 13:44 Dec 22: the named 13:14 residual
        # next to it claims too, bounded to
        # fifty-threefold/trequinquagintuple
        # only -- fifty-threefold /
        # fifty-three-fold as much / as many and
        # trequinquagintuple as much / as many
        # are 53, the same ratio fifty-three
        # times as much already claimed
        # (trequinquagintuple is the real
        # 53-tuple name; tuple-name listing
        # verified 13:44 cycle (Simple
        # Wikipedia tuple names): 51
        # unoquinquagintuple, 52
        # duoquinquagintuple, 53
        # trequinquagintuple; near-miss
        # spellings triquinquagintuple /
        # trequinquagentuple are not that name
        # and stay distinct). The hyphenated
        # fifty-three-fold is unambiguous, as
        # fifty-two-fold was: it joins as
        # fifty + three + fold, while the
        # ambiguous fiftythree-fold join (no
        # hyphen inside the compound) stays
        # distinct, as fiftytwo-fold did.
        # It folded piecewise or not at all
        # before (50-3,
        # 53-fold-as-much,
        # trequinquagintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 13:14 base, blocked member
        # submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare fifty-threefold/
        # trequinquagintuple, other -fold as
        # much (fiftyfourfold), quindecuple as
        # much, fifty-threefold/
        # trequinquagintuple a dozen,
        # fifty-threefold times as much,
        # fifty-three time as much, an article
        # before fifty-threefold (a/the
        # fifty-threefold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (fifty-threefolds,
        # trequinquagintuples, muchs, muchly),
        # the ambiguous fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 14:14 Dec 22: the named 13:44 residual
        # next to it claims too, bounded to
        # fifty-fourfold/quattorquinquagintuple
        # only -- fifty-fourfold /
        # fifty-four-fold as much / as many and
        # quattorquinquagintuple as much / as many
        # are 54, the same ratio fifty-four
        # times as much already claimed
        # (quattorquinquagintuple is the real
        # 54-tuple name; tuple-name listing
        # verified 14:14 cycle (Simple
        # Wikipedia tuple names): 52
        # duoquinquagintuple, 53
        # trequinquagintuple, 54
        # quattorquinquagintuple; near-miss
        # spellings quattuorquinquagintuple /
        # quattorquinquagentuple are not that name
        # and stay distinct). The hyphenated
        # fifty-four-fold is unambiguous, as
        # fifty-three-fold was: it joins as
        # fifty + four + fold, while the
        # ambiguous fiftyfour-fold join (no
        # hyphen inside the compound) stays
        # distinct, as fiftythree-fold did.
        # It folded piecewise or not at all
        # before (50-4,
        # 54-fold-as-much,
        # quattorquinquagintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 13:44 base, blocked member
        # submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare fifty-fourfold/
        # quattorquinquagintuple, other -fold as
        # much (fiftyfivefold), quindecuple as
        # much, fifty-fourfold/
        # quattorquinquagintuple a dozen,
        # fifty-fourfold times as much,
        # fifty-four time as much, an article
        # before fifty-fourfold (a/the
        # fifty-fourfold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (fifty-fourfolds,
        # quattorquinquagintuples, muchs, muchly),
        # the ambiguous fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 14:44 Dec 22: the named 14:14 residual
        # next to it claims too, bounded to
        # fifty-fivefold/quinquinquagintuple
        # only -- fifty-fivefold /
        # fifty-five-fold as much / as many and
        # quinquinquagintuple as much / as many
        # are 55, the same ratio fifty-five
        # times as much already claimed
        # (quinquinquagintuple is the real
        # 55-tuple name; tuple-name listing
        # verified 14:44 cycle (Simple
        # Wikipedia tuple names): 53
        # trequinquagintuple, 54
        # quattorquinquagintuple, 55
        # quinquinquagintuple, 56
        # sexquinquagintuple; near-miss
        # spellings quinquequinquagintuple /
        # quinquinquagentuple are not that name
        # and stay distinct). The hyphenated
        # fifty-five-fold is unambiguous, as
        # fifty-four-fold was: it joins as
        # fifty + five + fold, while the
        # ambiguous fiftyfive-fold join (no
        # hyphen inside the compound) stays
        # distinct, as fiftyfour-fold did.
        # It folded piecewise or not at all
        # before (50-5,
        # 55-fold-as-much,
        # quinquinquagintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 14:14 base, blocked member
        # submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare fifty-fivefold/
        # quinquinquagintuple, other -fold as
        # much (fiftysixfold), quindecuple as
        # much, fifty-fivefold/
        # quinquinquagintuple a dozen,
        # fifty-fivefold times as much,
        # fifty-five time as much, an article
        # before fifty-fivefold (a/the
        # fifty-fivefold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (fifty-fivefolds,
        # quinquinquagintuples, muchs, muchly),
        # the ambiguous fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 15:14 Dec 22: the named 14:44 residual
        # next to it claims too, bounded to
        # fifty-sixfold/sexquinquagintuple
        # only -- fifty-sixfold /
        # fifty-six-fold as much / as many and
        # sexquinquagintuple as much / as many
        # are 56, the same ratio fifty-six
        # times as much already claimed
        # (sexquinquagintuple is the real
        # 56-tuple name; tuple-name listing
        # verified 15:14 cycle (Simple
        # Wikipedia tuple names): 54
        # quattorquinquagintuple, 55
        # quinquinquagintuple, 56
        # sexquinquagintuple, 57
        # sepquinquagintuple; near-miss
        # spellings sexaquinquagintuple /
        # sexquinquagentuple are not that name
        # and stay distinct). The hyphenated
        # fifty-six-fold is unambiguous, as
        # fifty-five-fold was: it joins as
        # fifty + six + fold, while the
        # ambiguous fiftysix-fold join (no
        # hyphen inside the compound) stays
        # distinct, as fiftyfive-fold did.
        # It folded piecewise or not at all
        # before (50-6,
        # 56-fold-as-much,
        # sexquinquagintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 14:44 base, blocked member
        # submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare fifty-sixfold/
        # sexquinquagintuple, other -fold as
        # much (fiftysevenfold), quindecuple as
        # much, fifty-sixfold/
        # sexquinquagintuple a dozen,
        # fifty-sixfold times as much,
        # fifty-six time as much, an article
        # before fifty-sixfold (a/the
        # fifty-sixfold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (fifty-sixfolds,
        # sexquinquagintuples, muchs, muchly),
        # the ambiguous fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 15:44 Dec 22: the named 15:14 residual
        # next to it claims too, bounded to
        # fifty-sevenfold/sepquinquagintuple
        # only -- fifty-sevenfold /
        # fifty-seven-fold as much / as many and
        # sepquinquagintuple as much / as many
        # are 57, the same ratio fifty-seven
        # times as much already claimed
        # (sepquinquagintuple is the real
        # 57-tuple name; tuple-name listing
        # verified 15:44 cycle (Simple
        # Wikipedia tuple names): 55
        # quinquinquagintuple, 56
        # sexquinquagintuple, 57
        # sepquinquagintuple, 58
        # octoquinquagintuple; near-miss
        # spellings sepaquinquagintuple /
        # sepquinquagentuple are not that name
        # and stay distinct). The hyphenated
        # fifty-seven-fold is unambiguous, as
        # fifty-six-fold was: it joins as
        # fifty + seven + fold, while the
        # ambiguous fiftyseven-fold join (no
        # hyphen inside the compound) stays
        # distinct, as fiftysix-fold did.
        # It folded piecewise or not at all
        # before (50-7,
        # 57-fold-as-much,
        # sepquinquagintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 15:14 base, blocked member
        # submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare fifty-sevenfold/
        # sepquinquagintuple, other -fold as
        # much (fiftyeightfold), quindecuple as
        # much, fifty-sevenfold/
        # sepquinquagintuple a dozen,
        # fifty-sevenfold times as much,
        # fifty-seven time as much, an article
        # before fifty-sevenfold (a/the
        # fifty-sevenfold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (fifty-sevenfolds,
        # sepquinquagintuples, muchs, muchly),
        # the ambiguous fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 16:14 Dec 22: the named 15:44 residual
        # next to it claims too, bounded to
        # fifty-eightfold/octoquinquagintuple
        # only -- fifty-eightfold /
        # fifty-eight-fold as much / as many and
        # octoquinquagintuple as much / as many
        # are 58, the same ratio fifty-eight
        # times as much already claimed
        # (octoquinquagintuple is the real
        # 58-tuple name; tuple-name listing
        # verified 16:14 cycle (Simple
        # Wikipedia tuple names): 56
        # sexquinquagintuple, 57
        # sepquinquagintuple, 58
        # octoquinquagintuple, 59
        # novemquinquagintuple; near-miss
        # spellings octaquinquagintuple /
        # octoquinquagentuple are not that name
        # and stay distinct). The hyphenated
        # fifty-eight-fold is unambiguous, as
        # fifty-seven-fold was: it joins as
        # fifty + eight + fold, while the
        # ambiguous fiftyeight-fold join (no
        # hyphen inside the compound) stays
        # distinct, as fiftyseven-fold did.
        # It folded piecewise or not at all
        # before (50-8,
        # 58-fold-as-much,
        # octoquinquagintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 15:44 base, blocked member
        # submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare fifty-eightfold/
        # octoquinquagintuple, other -fold as
        # much (fiftyninefold), quindecuple as
        # much, fifty-eightfold/
        # octoquinquagintuple a dozen,
        # fifty-eightfold times as much,
        # fifty-eight time as much, an article
        # before fifty-eightfold (a/the
        # fifty-eightfold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (fifty-eightfolds,
        # octoquinquagintuples, muchs, muchly),
        # the ambiguous fiftyeight-fold, fiftyseven-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 16:44 Dec 22: the named 16:14 residual
        # next to it claims too, bounded to
        # fifty-ninefold/novemquinquagintuple
        # only -- fifty-ninefold /
        # fifty-nine-fold as much / as many and
        # novemquinquagintuple as much / as many
        # are 59, the same ratio fifty-nine
        # times as much already claimed
        # (novemquinquagintuple is the real
        # 59-tuple name; tuple-name listing
        # verified 16:44 cycle (Simple
        # Wikipedia tuple names): 57
        # sepquinquagintuple, 58
        # octoquinquagintuple, 59
        # novemquinquagintuple, 60
        # sexagintuple; near-miss
        # spellings novenquinquagintuple /
        # novemquinquagentuple are not that name
        # and stay distinct). The hyphenated
        # fifty-nine-fold is unambiguous, as
        # fifty-eight-fold was: it joins as
        # fifty + nine + fold, while the
        # ambiguous fiftynine-fold join (no
        # hyphen inside the compound) stays
        # distinct, as fiftyeight-fold did.
        # It folded piecewise or not at all
        # before (50-9,
        # 59-fold-as-much,
        # novemquinquagintuple-as-much; probe:
        # all 48 gate trials accepted on the
        # 16:14 base, blocked member
        # submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare fifty-ninefold/
        # novemquinquagintuple, other -fold as
        # much (sixtifold), quindecuple as
        # much, fifty-ninefold/
        # novemquinquagintuple a dozen,
        # fifty-ninefold times as much,
        # fifty-nine time as much, an article
        # before fifty-ninefold (a/the
        # fifty-ninefold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (fifty-ninefolds,
        # novemquinquagintuples, muchs, muchly),
        # the ambiguous fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 17:14 Dec 22: the named 16:44 residual
        # next to it claims too, bounded to
        # sixtyfold/sexagintuple only --
        # sixtyfold / sixty-fold as much / as
        # many and sexagintuple as much / as
        # many are 60, the same ratio sixty
        # times as much already claimed
        # (sexagintuple is the real 60-tuple
        # name; tuple-name listing re-verified
        # 17:14 cycle (Simple Wikipedia tuple
        # names): 59 novemquinquagintuple, 60
        # sexagintuple, 61 unosexagintuple;
        # near-miss sexagentuple is not that
        # name and stays distinct; sixtyfold /
        # sixty-fold is the modern form,
        # sixtifold the Middle English form,
        # so sixtifold stays distinct as an
        # archaic near-miss, not claimed).
        # It folded piecewise or not at all
        # before (sixtyfold-as-much,
        # 60-fold-as-much,
        # sexagintuple-as-much; probe: all 48
        # gate trials accepted on the 16:44
        # base, blocked member submitted).
        # Signed through the whole phrase,
        # single space/hyphen joins only: a
        # bare sixtyfold/sexagintuple, other
        # -fold as much (sixty-onefold,
        # unosexagintuple, septuagintuple),
        # sixtifold as much, quindecuple as
        # much, sixtyfold/sexagintuple a
        # dozen, sixtyfold times as much,
        # sixty time as much, an article
        # before sixtyfold (a/the sixtyfold
        # as much), a comma list, an
        # underscore/double-space join, a
        # plural/lookalike stem (sixtyfolds,
        # sexagintuples, muchs, muchly), the
        # ambiguous sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 17:44 Dec 22: the named 17:14 residual
        # next to it claims too, bounded to
        # sixty-onefold/unosexagintuple only --
        # sixty-onefold / sixty-one-fold as
        # much / as many and unosexagintuple
        # as much / as many are 61, the same
        # ratio sixty-one times as much
        # already claimed (unosexagintuple is
        # the real 61-tuple name; tuple-name
        # listing re-verified 17:44 cycle
        # (Simple Wikipedia tuple names): 60
        # sexagintuple, 61 unosexagintuple,
        # 62 duosexagintuple; near-miss
        # unosexagentuple / unsexagintuple
        # are not that name and stay distinct;
        # sixtifold stays distinct as the
        # Middle English form, not claimed).
        # It folded piecewise or not at all
        # before (60-onefold-as-much,
        # 61-fold-as-much,
        # sixtyonefold-as-much,
        # unosexagintuple-as-much; probe: all
        # 48 gate trials accepted on the
        # 17:14 base, blocked member
        # submitted). Signed through the
        # whole phrase, single space/hyphen
        # joins only: a bare
        # sixty-onefold/unosexagintuple,
        # other -fold as much (sixty-twofold,
        # duosexagintuple, septuagintuple),
        # sixtifold as much, quindecuple as
        # much, sixty-onefold/unosexagintuple
        # a dozen, sixty-onefold times as
        # much, sixty-one time as much, an
        # article before sixty-onefold (a/the
        # sixty-onefold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (sixty-onefolds, unosexagintuples,
        # muchs, muchly), the ambiguous sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 18:14 Dec 22: the named 17:44 residual
        # next to it claims too, bounded to
        # sixty-twofold/duosexagintuple only --
        # sixty-twofold / sixty-two-fold as
        # much / as many and duosexagintuple
        # as much / as many are 62, the same
        # ratio sixty-two times as much
        # already claimed (duosexagintuple is
        # the real 62-tuple name; tuple-name
        # listing re-verified 18:14 cycle
        # (Simple Wikipedia tuple names): 61
        # unosexagintuple, 62
        # duosexagintuple, 63
        # tresexagintuple; near-miss
        # duosexagentuple / dosexagintuple
        # are not that name and stay distinct;
        # sixtifold stays distinct as the
        # Middle English form, not claimed).
        # It folded piecewise or not at all
        # before (60-2, 62-fold-as-much,
        # sixtytwofold-as-much,
        # duosexagintuple-as-much; probe: all
        # 48 gate trials accepted on the
        # 17:44 base, blocked member
        # submitted). Signed through the
        # whole phrase, single space/hyphen
        # joins only: a bare
        # sixty-twofold/duosexagintuple,
        # other -fold as much (sixty-threefold,
        # tresexagintuple, septuagintuple),
        # sixtifold as much, quindecuple as
        # much, sixty-twofold/duosexagintuple
        # a dozen, sixty-twofold times as
        # much, sixty-two time as much, an
        # article before sixty-twofold (a/the
        # sixty-twofold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (sixty-twofolds, duosexagintuples,
        # muchs, muchly), the ambiguous sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        # 18:44 Dec 22: the named 18:14 residual
        # next to it claims too, bounded to
        # sixty-threefold/tresexagintuple only --
        # sixty-threefold / sixty-three-fold as
        # much / as many and tresexagintuple
        # as much / as many are 63, the same
        # ratio sixty-three times as much
        # already claimed (tresexagintuple is
        # the real 63-tuple name; tuple-name
        # listing re-verified 18:44 cycle
        # (Simple Wikipedia tuple names): 62
        # duosexagintuple, 63
        # tresexagintuple, 64
        # quattorsexagintuple; near-miss
        # tresexagentuple / tesexagintuple
        # are not that name and stay distinct;
        # sixtifold stays distinct as the
        # Middle English form, not claimed).
        # It folded piecewise or not at all
        # before (60-3, 63-fold-as-much,
        # sixtythreefold-as-much,
        # tresexagintuple-as-much; probe: all
        # 48 gate trials accepted on the
        # 18:14 base, blocked member
        # submitted). Signed through the
        # whole phrase, single space/hyphen
        # joins only: a bare
        # sixty-threefold/tresexagintuple,
        # other -fold as much (sixty-fourfold,
        # quattorsexagintuple, septuagintuple),
        # sixtifold as much, quindecuple as
        # much, sixty-threefold/tresexagintuple
        # a dozen, sixty-threefold times as
        # much, sixty-three time as much, an
        # article before sixty-threefold (a/the
        # sixty-threefold as much), a comma
        # list, an underscore/double-space
        # join, a plural/lookalike stem
        # (sixty-threefolds, tresexagintuples,
        # muchs, muchly), the ambiguous sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins, a
        # scale/count tail, an again tail, a
        # per-pair tail, and a per-divisor
        # remainder stay distinct, as before.
        def exact_join(a, b):
            for t in range(a, b - 1):
                gap = text[tokens[t][2]:
                           tokens[t + 1][1]]
                if gap not in (" ", "-") and not (
                        tokens[t][0] == "baker"
                        and tokens[t + 1][0] == "s"
                        and gap in ("'", "\u2019")):
                    return False
            return True

        def tail_refuses(m):
            return m < len(tokens) and text[
                tokens[m - 1][2]:tokens[m][1]] \
                in (" ", "-") and (
                    word(m) == "again"
                    or word(m) == "hundred"
                    or word(m) in _NUMBER_SCALES
                    or count_unit(m) is not None
                    or denominator(m) is not None)

        def claim(value, m):
            if value and exact_join(j, m) \
                    and not tail_refuses(m):
                return value, m
            return None

        # twice / thrice as much / as many.
        if word(j) in ("twice", "thrice") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(
                2 if word(j) == "twice" else 3,
                j + 3)
        # 11:14: double / twofold as much /
        # as many is 2; one time as much / as
        # many is 1 (two-fold joins as two +
        # fold, one-time as one + time).
        if word(j) in ("double", "twofold") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(2, j + 3)
        if word(j) == "two" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(2, j + 4)
        if word(j) == "one" and word(j + 1) \
                == "time" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(1, j + 4)
        # 11:44: triple / threefold as much /
        # as many is 3 (three-fold joins as
        # three + fold). Bounded: other -fold
        # stay distinct.
        if word(j) in ("triple", "threefold") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(3, j + 3)
        if word(j) == "three" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(3, j + 4)
        # 12:14: quadruple / fourfold as much /
        # as many is 4 (four-fold joins as
        # four + fold). Bounded: other -fold
        # stay distinct.
        if word(j) in ("quadruple", "fourfold") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(4, j + 3)
        if word(j) == "four" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(4, j + 4)
        # 12:44: quintuple / fivefold as much /
        # as many is 5 (five-fold joins as
        # five + fold). Bounded: other -fold
        # stay distinct.
        if word(j) in ("quintuple", "fivefold") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(5, j + 3)
        if word(j) == "five" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(5, j + 4)
        # 13:14: sextuple / sixfold as much /
        # as many is 6 (six-fold joins as
        # six + fold). Bounded: other -fold
        # stay distinct.
        if word(j) in ("sextuple", "sixfold") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(6, j + 3)
        if word(j) == "six" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(6, j + 4)
        # 13:44: septuple / sevenfold as much /
        # as many is 7 (seven-fold joins as
        # seven + fold). Bounded: other -fold
        # stay distinct.
        if word(j) in ("septuple", "sevenfold") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(7, j + 3)
        if word(j) == "seven" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(7, j + 4)
        # 14:14: octuple / eightfold as much /
        # as many is 8 (eight-fold joins as
        # eight + fold). Bounded: other -fold
        # stay distinct.
        if word(j) in ("octuple", "eightfold") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(8, j + 3)
        if word(j) == "eight" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(8, j + 4)
        # 14:44: nonuple / ninefold as much /
        # as many is 9 (nine-fold joins as
        # nine + fold). Bounded: other -fold
        # stay distinct.
        if word(j) in ("nonuple", "ninefold") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(9, j + 3)
        if word(j) == "nine" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(9, j + 4)
        # 15:14: decuple / tenfold as much /
        # as many is 10 (ten-fold joins as
        # ten + fold). Bounded: other -fold
        # stay distinct.
        if word(j) in ("decuple", "tenfold") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(10, j + 3)
        if word(j) == "ten" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(10, j + 4)
        # 15:44: undecuple / elevenfold as
        # much / as many is 11 (eleven-fold
        # joins as eleven + fold). Bounded:
        # other -fold stay distinct.
        if word(j) in ("undecuple",
                       "elevenfold") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(11, j + 3)
        if word(j) == "eleven" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(11, j + 4)
        # 17:14: duodecuple / twelvefold as
        # much / as many is 12 (twelve-fold
        # joins as twelve + fold). Bounded:
        # other -fold stay distinct.
        if word(j) in ("duodecuple",
                       "twelvefold") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(12, j + 3)
        if word(j) == "twelve" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(12, j + 4)
        # 17:44: thirteenfold as much / as many
        # is 13 (thirteen-fold joins as
        # thirteen + fold). Bounded: other
        # -fold stay distinct.
        if word(j) == "thirteenfold" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(13, j + 3)
        if word(j) == "thirteen" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(13, j + 4)
        # 18:14: fourteenfold as much / as many
        # is 14 (fourteen-fold joins as
        # fourteen + fold). Bounded: other
        # -fold stay distinct.
        if word(j) == "fourteenfold" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(14, j + 3)
        if word(j) == "fourteen" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(14, j + 4)
        # 18:44: fifteenfold as much / as many
        # is 15 (fifteen-fold joins as
        # fifteen + fold). Bounded: other
        # -fold and quindecuple stay distinct.
        if word(j) == "fifteenfold" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(15, j + 3)
        if word(j) == "fifteen" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(15, j + 4)
        # 19:14: sixteenfold/sexdecuple as
        # much / as many is 16 (sixteen-fold
        # joins as sixteen + fold). Bounded:
        # other -fold and quindecuple stay
        # distinct.
        if word(j) in ("sixteenfold",
                       "sexdecuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(16, j + 3)
        if word(j) == "sixteen" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(16, j + 4)
        # 19:44: seventeenfold/septendecuple
        # as much / as many is 17
        # (seventeen-fold joins as seventeen
        # + fold). Bounded: other -fold and
        # quindecuple stay distinct.
        if word(j) in ("seventeenfold",
                       "septendecuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(17, j + 3)
        if word(j) == "seventeen" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(17, j + 4)
        # 20:14: eighteenfold/octodecuple
        # as much / as many is 18
        # (eighteen-fold joins as eighteen
        # + fold). Bounded: other -fold and
        # quindecuple stay distinct.
        if word(j) in ("eighteenfold",
                       "octodecuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(18, j + 3)
        if word(j) == "eighteen" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(18, j + 4)
        # 20:44: nineteenfold/novemdecuple
        # as much / as many is 19
        # (nineteen-fold joins as nineteen
        # + fold). Bounded: other -fold and
        # quindecuple stay distinct.
        if word(j) in ("nineteenfold",
                       "novemdecuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(19, j + 3)
        if word(j) == "nineteen" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(19, j + 4)
        # 21:14: twentyfold/vigintuple
        # as much / as many is 20
        # (twenty-fold joins as twenty
        # + fold). Bounded: other -fold and
        # quindecuple stay distinct.
        if word(j) in ("twentyfold",
                       "vigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(20, j + 3)
        if word(j) == "twenty" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(20, j + 4)
        # 21:44: twenty-onefold/unvigintuple
        # as much / as many is 21
        # (twenty-onefold joins as twenty +
        # onefold, twenty-one-fold as twenty
        # + one + fold, twentyonefold is one
        # token). Bounded: other -fold,
        # quindecuple, and the ambiguous
        # twentyone-fold join stay distinct.
        if word(j) in ("twentyonefold",
                       "unvigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(21, j + 3)
        if word(j) == "twenty" and word(j + 1) \
                == "onefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(21, j + 4)
        if word(j) == "twenty" and word(j + 1) \
                == "one" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(21, j + 5)
        # 22:14: twenty-twofold/duovigintuple
        # as much / as many is 22
        # (twenty-twofold joins as twenty +
        # twofold, twenty-two-fold as twenty
        # + two + fold, twentytwofold is one
        # token). Bounded: other -fold,
        # quindecuple, and the ambiguous
        # twentytwo-fold join stay distinct.
        if word(j) in ("twentytwofold",
                       "duovigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(22, j + 3)
        if word(j) == "twenty" and word(j + 1) \
                == "twofold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(22, j + 4)
        if word(j) == "twenty" and word(j + 1) \
                == "two" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(22, j + 5)
        # 22:44: twenty-threefold/trevigintuple
        # as much / as many is 23
        # (twenty-threefold joins as twenty +
        # threefold, twenty-three-fold as
        # twenty + three + fold,
        # twentythreefold is one token).
        # Bounded: other -fold, quindecuple,
        # and the ambiguous twentythree-fold
        # join stay distinct.
        if word(j) in ("twentythreefold",
                       "trevigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(23, j + 3)
        if word(j) == "twenty" and word(j + 1) \
                == "threefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(23, j + 4)
        if word(j) == "twenty" and word(j + 1) \
                == "three" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(23, j + 5)
        # 23:14: twenty-fourfold/
        # quattuorvigintuple as much / as many
        # is 24 (twenty-fourfold joins as
        # twenty + fourfold, twenty-four-fold
        # as twenty + four + fold,
        # twentyfourfold is one token).
        # Bounded: other -fold, quindecuple,
        # and the ambiguous twentyfour-fold
        # join stay distinct.
        if word(j) in ("twentyfourfold",
                       "quattuorvigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(24, j + 3)
        if word(j) == "twenty" and word(j + 1) \
                == "fourfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(24, j + 4)
        if word(j) == "twenty" and word(j + 1) \
                == "four" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(24, j + 5)
        # 23:44: twenty-fivefold/
        # quinvigintuple as much / as many
        # is 25 (twenty-fivefold joins as
        # twenty + fivefold, twenty-five-fold
        # as twenty + five + fold,
        # twentyfivefold is one token).
        # Bounded: other -fold, quindecuple,
        # and the ambiguous twentyfive-fold
        # join stay distinct.
        if word(j) in ("twentyfivefold",
                       "quinvigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(25, j + 3)
        if word(j) == "twenty" and word(j + 1) \
                == "fivefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(25, j + 4)
        if word(j) == "twenty" and word(j + 1) \
                == "five" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(25, j + 5)
        # 00:14: twenty-sixfold/
        # sexvigintuple as much / as many
        # is 26 (twenty-sixfold joins as
        # twenty + sixfold, twenty-six-fold
        # as twenty + six + fold,
        # twentysixfold is one token).
        # Bounded: other -fold, quindecuple,
        # and the ambiguous twentysix-fold
        # and twentyfive-fold joins stay
        # distinct.
        if word(j) in ("twentysixfold",
                       "sexvigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(26, j + 3)
        if word(j) == "twenty" and word(j + 1) \
                == "sixfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(26, j + 4)
        if word(j) == "twenty" and word(j + 1) \
                == "six" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(26, j + 5)
        # 00:44: twenty-sevenfold/
        # septenvigintuple as much / as many
        # is 27 (twenty-sevenfold joins as
        # twenty + sevenfold,
        # twenty-seven-fold as twenty + seven
        # + fold, twentysevenfold is one
        # token). Bounded: other -fold,
        # quindecuple, and the ambiguous
        # twentyseven-fold, twentysix-fold
        # and twentyfive-fold joins stay
        # distinct.
        if word(j) in ("twentysevenfold",
                       "septenvigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(27, j + 3)
        if word(j) == "twenty" and word(j + 1) \
                == "sevenfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(27, j + 4)
        if word(j) == "twenty" and word(j + 1) \
                == "seven" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(27, j + 5)
        # 01:14: twenty-eightfold/
        # octovigintuple as much / as many
        # is 28 (twenty-eightfold joins as
        # twenty + eightfold,
        # twenty-eight-fold as twenty + eight
        # + fold, twentyeightfold is one
        # token). Bounded: other -fold,
        # quindecuple, and the ambiguous
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins stay distinct.
        if word(j) in ("twentyeightfold",
                       "octovigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(28, j + 3)
        if word(j) == "twenty" and word(j + 1) \
                == "eightfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(28, j + 4)
        if word(j) == "twenty" and word(j + 1) \
                == "eight" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(28, j + 5)
        # 01:44: twenty-ninefold/
        # novemvigintuple as much / as many
        # is 29 (twenty-ninefold joins as
        # twenty + ninefold,
        # twenty-nine-fold as twenty + nine
        # + fold, twentyninefold is one
        # token). Bounded: other -fold,
        # quindecuple, and the ambiguous
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold
        # and twentyfive-fold joins stay
        # distinct.
        if word(j) in ("twentyninefold",
                       "novemvigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(29, j + 3)
        if word(j) == "twenty" and word(j + 1) \
                == "ninefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(29, j + 4)
        if word(j) == "twenty" and word(j + 1) \
                == "nine" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(29, j + 5)
        # 02:14: thirtyfold/trigintuple as
        # much / as many is 30 (thirty-fold
        # joins as thirty + fold). Bounded:
        # other -fold, quindecuple, and the
        # ambiguous twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins stay distinct.
        if word(j) in ("thirtyfold",
                       "trigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(30, j + 3)
        if word(j) == "thirty" and word(j + 1) \
                == "fold" and word(j + 2) == "as" \
                and word(j + 3) in ("much", "many"):
            return claim(30, j + 4)
        # 02:44: thirty-onefold/untrigintuple
        # as much / as many is 31
        # (thirty-onefold joins as thirty +
        # onefold, thirty-one-fold as thirty +
        # one + fold, thirtyonefold is one
        # token). Bounded: other -fold,
        # quindecuple, and the ambiguous
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins stay distinct.
        if word(j) in ("thirtyonefold",
                       "untrigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(31, j + 3)
        if word(j) == "thirty" and word(j + 1) \
                == "onefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(31, j + 4)
        if word(j) == "thirty" and word(j + 1) \
                == "one" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(31, j + 5)
        # 03:14: thirty-twofold/duotrigintuple
        # as much / as many is 32
        # (thirty-twofold joins as thirty +
        # twofold, thirty-two-fold as thirty +
        # two + fold, thirtytwofold is one
        # token). Bounded: other -fold,
        # quindecuple, and the ambiguous
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins stay distinct.
        if word(j) in ("thirtytwofold",
                       "duotrigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(32, j + 3)
        if word(j) == "thirty" and word(j + 1) \
                == "twofold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(32, j + 4)
        if word(j) == "thirty" and word(j + 1) \
                == "two" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(32, j + 5)
        # 03:44: thirty-threefold/tretrigintuple
        # as much / as many is 33
        # (thirty-threefold joins as thirty +
        # threefold, thirty-three-fold as thirty
        # + three + fold, thirtythreefold is one
        # token). Bounded: other -fold,
        # quindecuple, and the ambiguous
        # thirtythree-fold, thirtytwo-fold,
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins stay distinct.
        if word(j) in ("thirtythreefold",
                       "tretrigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(33, j + 3)
        if word(j) == "thirty" and word(j + 1) \
                == "threefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(33, j + 4)
        if word(j) == "thirty" and word(j + 1) \
                == "three" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(33, j + 5)
        # 04:14: thirty-fourfold/quattuortrigintuple
        # as much / as many is 33
        # (thirty-fourfold joins as thirty +
        # fourfold, thirty-four-fold as thirty
        # + four + fold, thirtyfourfold is one
        # token). Bounded: other -fold,
        # quindecuple, and the ambiguous
        # thirtyfour-fold, thirtythree-fold, thirtytwo-fold,
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins stay distinct.
        if word(j) in ("thirtyfourfold",
                       "quattuortrigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(34, j + 3)
        if word(j) == "thirty" and word(j + 1) \
                == "fourfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(34, j + 4)
        if word(j) == "thirty" and word(j + 1) \
                == "four" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(34, j + 5)
        # 04:44: thirty-fivefold/quintrigintuple
        # as much / as many is 35
        # (thirty-fivefold joins as thirty +
        # fivefold, thirty-five-fold as thirty
        # + five + fold, thirtyfivefold is one
        # token). Bounded: other -fold,
        # quindecuple, and the ambiguous
        # thirtyfive-fold, thirtyfour-fold,
        # thirtythree-fold, thirtytwo-fold,
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins stay distinct.
        if word(j) in ("thirtyfivefold",
                       "quintrigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(35, j + 3)
        if word(j) == "thirty" and word(j + 1) \
                == "fivefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(35, j + 4)
        if word(j) == "thirty" and word(j + 1) \
                == "five" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(35, j + 5)
        # 05:14: thirty-sixfold/sextrigintuple
        # as much / as many is 36
        # (thirty-sixfold joins as thirty +
        # sixfold, thirty-six-fold as thirty
        # + six + fold, thirtysixfold is one
        # token). Bounded: other -fold,
        # quindecuple, and the ambiguous
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold
        # and twentyfive-fold
        # joins stay distinct.
        if word(j) in ("thirtysixfold",
                       "sextrigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(36, j + 3)
        if word(j) == "thirty" and word(j + 1) \
                == "sixfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(36, j + 4)
        if word(j) == "thirty" and word(j + 1) \
                == "six" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(36, j + 5)
        # 05:44: thirty-sevenfold/septrigintuple
        # as much / as many is 37
        # (thirty-sevenfold joins as thirty +
        # sevenfold, thirty-seven-fold as thirty
        # + seven + fold, thirtysevenfold is one
        # token). Bounded: other -fold,
        # quindecuple, and the ambiguous
        # thirtyseven-fold, thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold
        # and twentyfive-fold
        # joins stay distinct.
        if word(j) in ("thirtysevenfold",
                       "septrigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(37, j + 3)
        if word(j) == "thirty" and word(j + 1) \
                == "sevenfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(37, j + 4)
        if word(j) == "thirty" and word(j + 1) \
                == "seven" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(37, j + 5)
        # 06:14: thirty-eightfold/octotrigintuple
        # as much / as many is 38
        # (thirty-eightfold joins as thirty +
        # eightfold, thirty-eight-fold as thirty
        # + eight + fold, thirtyeightfold is one
        # token). Bounded: other -fold,
        # quindecuple, and the ambiguous
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold
        # and twentyfive-fold
        # joins stay distinct.
        if word(j) in ("thirtyeightfold",
                       "octotrigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(38, j + 3)
        if word(j) == "thirty" and word(j + 1) \
                == "eightfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(38, j + 4)
        if word(j) == "thirty" and word(j + 1) \
                == "eight" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(38, j + 5)
        # 06:44: thirty-ninefold/novemtrigintuple
        # as much / as many is 39
        # (thirty-ninefold joins as thirty +
        # ninefold, thirty-nine-fold as thirty
        # + nine + fold, thirtyninefold is one
        # token). Bounded: other -fold,
        # quindecuple, and the ambiguous
        # thirtynine-fold, thirtyeight-fold,
        # thirtyseven-fold, thirtysix-fold,
        # thirtyfive-fold, thirtyfour-fold,
        # thirtythree-fold, thirtytwo-fold,
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins stay distinct.
        if word(j) in ("thirtyninefold",
                       "novemtrigintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(39, j + 3)
        if word(j) == "thirty" and word(j + 1) \
                == "ninefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(39, j + 4)
        if word(j) == "thirty" and word(j + 1) \
                == "nine" and word(j + 2) == "fold" \
                and word(j + 3) == "as" \
                and word(j + 4) in ("much", "many"):
            return claim(39, j + 5)
        # 07:14: fortyfold/quadragintuple as
        # much / as many is 40 (fortyfold and
        # quadragintuple are one token each,
        # forty-fold / forty fold join as
        # forty + fold). Bounded: other -fold
        # (forty-onefold), quindecuple, the
        # near-miss quadrigintuple /
        # quadragentuple spellings, and the
        # ambiguous thirtynine-fold,
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins stay distinct.
        if word(j) in ("fortyfold",
                       "quadragintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(40, j + 3)
        if word(j) == "forty" and word(j + 1) \
                == "fold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(40, j + 4)
        # 07:44: forty-onefold/
        # unoquadragintuple as much / as many
        # is 41 (fortyonefold and
        # unoquadragintuple are one token each,
        # forty-onefold joins as forty +
        # onefold, forty-one-fold as forty +
        # one + fold). Bounded: other -fold
        # (forty-twofold), quindecuple, the
        # near-miss unquadragintuple /
        # unoquadrigintuple spellings, and the
        # ambiguous fortyone-fold,
        # thirtynine-fold, thirtyeight-fold,
        # thirtyseven-fold, thirtysix-fold,
        # thirtyfive-fold, thirtyfour-fold,
        # thirtythree-fold, thirtytwo-fold,
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins stay distinct.
        if word(j) in ("fortyonefold",
                       "unoquadragintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(41, j + 3)
        if word(j) == "forty" and word(j + 1) \
                == "onefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(41, j + 4)
        if word(j) == "forty" and word(j + 1) \
                == "one" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(41, j + 5)
        # 08:14: forty-twofold/
        # duoquadragintuple as much / as many
        # is 42 (fortytwofold and
        # duoquadragintuple are one token each,
        # forty-twofold joins as forty +
        # twofold, forty-two-fold as forty +
        # two + fold). Bounded: other -fold
        # (forty-threefold), quindecuple, the
        # near-miss duquadragintuple /
        # duoquadrigintuple spellings, and the
        # ambiguous fortytwo-fold,
        # thirtynine-fold, thirtyeight-fold,
        # thirtyseven-fold, thirtysix-fold,
        # thirtyfive-fold, thirtyfour-fold,
        # thirtythree-fold, thirtytwo-fold,
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins stay distinct.
        if word(j) in ("fortytwofold",
                       "duoquadragintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(42, j + 3)
        if word(j) == "forty" and word(j + 1) \
                == "twofold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(42, j + 4)
        if word(j) == "forty" and word(j + 1) \
                == "two" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(42, j + 5)
        # 08:44: forty-threefold/
        # trequadragintuple as much / as many
        # is 43 (fortythreefold and
        # trequadragintuple are one token each,
        # forty-threefold joins as forty +
        # threefold, forty-three-fold as forty +
        # three + fold). Bounded: other -fold
        # (forty-fourfold), quindecuple, the
        # near-miss trequadrigintuple /
        # triquadragintuple spellings, and the
        # ambiguous fortythree-fold, fortytwo-fold,
        # fortyone-fold, thirtynine-fold, thirtyeight-fold,
        # thirtyseven-fold, thirtysix-fold,
        # thirtyfive-fold, thirtyfour-fold,
        # thirtythree-fold, thirtytwo-fold,
        # thirtyone-fold, twentynine-fold,
        # twentyeight-fold, twentyseven-fold,
        # twentysix-fold and twentyfive-fold
        # joins stay distinct.
        if word(j) in ("fortythreefold",
                       "trequadragintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(43, j + 3)
        if word(j) == "forty" and word(j + 1) \
                == "threefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(43, j + 4)
        if word(j) == "forty" and word(j + 1) \
                == "three" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(43, j + 5)
        # 09:14: forty-fourfold/
        # quattorquadragintuple as much / as many
        # is 44 (fortyfourfold and
        # quattorquadragintuple are one token each,
        # forty-fourfold joins as forty +
        # fourfold, forty-four-fold as forty +
        # four + fold). Bounded: other -fold
        # (forty-fivefold), quindecuple, the
        # near-miss quattuorquadragintuple /
        # quattorquadrigintuple spellings, and the
        # ambiguous fortyfour-fold, fortythree-fold,
        # fortytwo-fold, fortyone-fold, thirtynine-fold,
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins stay distinct.
        if word(j) in ("fortyfourfold",
                       "quattorquadragintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(44, j + 3)
        if word(j) == "forty" and word(j + 1) \
                == "fourfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(44, j + 4)
        if word(j) == "forty" and word(j + 1) \
                == "four" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(44, j + 5)
        # 09:44: forty-fivefold/
        # quinquadragintuple as much / as many
        # is 45 (fortyfivefold and
        # quinquadragintuple are one token each,
        # forty-fivefold joins as forty +
        # fivefold, forty-five-fold as forty +
        # five + fold). Bounded: other -fold
        # (forty-sixfold), quindecuple, the
        # near-miss quintquadragintuple /
        # quinquadrigintuple spellings, and the
        # ambiguous fortyfive-fold, fortyfour-fold, fortythree-fold,
        # fortytwo-fold, fortyone-fold, thirtynine-fold,
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins stay distinct.
        if word(j) in ("fortyfivefold",
                       "quinquadragintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(45, j + 3)
        if word(j) == "forty" and word(j + 1) \
                == "fivefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(45, j + 4)
        if word(j) == "forty" and word(j + 1) \
                == "five" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(45, j + 5)
        # 10:14: forty-sixfold/
        # sexquadragintuple as much / as many
        # is 46 (fortysixfold and
        # sexquadragintuple are one token each,
        # forty-sixfold joins as forty +
        # sixfold, forty-six-fold as forty +
        # six + fold). Bounded: other -fold
        # (forty-sevenfold), quindecuple, the
        # near-miss sextquadragintuple /
        # sexquadrigintuple spellings, and the
        # ambiguous fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold,
        # fortytwo-fold, fortyone-fold, thirtynine-fold,
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins stay distinct.
        if word(j) in ("fortysixfold",
                       "sexquadragintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(46, j + 3)
        if word(j) == "forty" and word(j + 1) \
                == "sixfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(46, j + 4)
        if word(j) == "forty" and word(j + 1) \
                == "six" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(46, j + 5)
        # 10:44: forty-sevenfold/
        # sepquadragintuple as much / as many
        # is 47 (fortysevenfold and
        # sepquadragintuple are one token each,
        # forty-sevenfold joins as forty +
        # sevenfold, forty-seven-fold as forty +
        # seven + fold). Bounded: other -fold
        # (forty-eightfold), quindecuple, the
        # near-miss septquadragintuple /
        # septenquadragintuple spellings, and the
        # ambiguous fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold,
        # fortytwo-fold, fortyone-fold, thirtynine-fold,
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins stay distinct.
        if word(j) in ("fortysevenfold",
                       "sepquadragintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(47, j + 3)
        if word(j) == "forty" and word(j + 1) \
                == "sevenfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(47, j + 4)
        if word(j) == "forty" and word(j + 1) \
                == "seven" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(47, j + 5)
        # 11:14: forty-eightfold/
        # octoquadragintuple as much / as many
        # is 48 (fortyeightfold and
        # octoquadragintuple are one token each,
        # forty-eightfold joins as forty +
        # eightfold, forty-eight-fold as forty +
        # eight + fold). Bounded: other -fold
        # (forty-ninefold), quindecuple, the
        # near-miss octaquadragintuple /
        # octquadragintuple spellings, and the
        # ambiguous fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold,
        # fortytwo-fold, fortyone-fold, thirtynine-fold,
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins stay distinct.
        if word(j) in ("fortyeightfold",
                       "octoquadragintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(48, j + 3)
        if word(j) == "forty" and word(j + 1) \
                == "eightfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(48, j + 4)
        if word(j) == "forty" and word(j + 1) \
                == "eight" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(48, j + 5)
        # 11:44: forty-ninefold/
        # novemquadragintuple as much / as many
        # is 49 (fortyninefold and
        # novemquadragintuple are one token each,
        # forty-ninefold joins as forty +
        # ninefold, forty-nine-fold as forty +
        # nine + fold). Bounded: other -fold
        # (fiftyfold), quindecuple, the
        # near-miss nonaquadragintuple /
        # novquadragintuple spellings, and the
        # ambiguous fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold,
        # fortytwo-fold, fortyone-fold, thirtynine-fold,
        # thirtyeight-fold, thirtyseven-fold,
        # thirtysix-fold, thirtyfive-fold,
        # thirtyfour-fold, thirtythree-fold,
        # thirtytwo-fold, thirtyone-fold,
        # twentynine-fold, twentyeight-fold,
        # twentyseven-fold, twentysix-fold and
        # twentyfive-fold joins stay distinct.
        if word(j) in ("fortyninefold",
                       "novemquadragintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(49, j + 3)
        if word(j) == "forty" and word(j + 1) \
                == "ninefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(49, j + 4)
        if word(j) == "forty" and word(j + 1) \
                == "nine" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(49, j + 5)
        # 12:14: fiftyfold/quinquagintuple as
        # much / as many is 50 (fiftyfold and
        # quinquagintuple are one token each,
        # fifty-fold joins as fifty + fold).
        # Bounded: other -fold (fiftyonefold),
        # quindecuple, the near-miss
        # quinquagentuple / quinqagintuple
        # spellings, and the ambiguous
        # fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay
        # distinct.
        if word(j) in ("fiftyfold",
                       "quinquagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(50, j + 3)
        if word(j) == "fifty" and word(j + 1) \
                == "fold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(50, j + 4)
        # 12:44: fifty-onefold/
        # unoquinquagintuple as much / as many
        # is 51 (fiftyonefold and
        # unoquinquagintuple are one token
        # each, fifty-onefold joins as fifty +
        # onefold, fifty-one-fold as fifty +
        # one + fold). Bounded: other -fold
        # (fiftytwofold), quindecuple, the
        # near-miss unquinquagintuple /
        # unoquinquagentuple spellings, and
        # the ambiguous fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay
        # distinct.
        if word(j) in ("fiftyonefold",
                       "unoquinquagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(51, j + 3)
        if word(j) == "fifty" and word(j + 1) \
                == "onefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(51, j + 4)
        if word(j) == "fifty" and word(j + 1) \
                == "one" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(51, j + 5)
        # 13:14: fifty-twofold/
        # duoquinquagintuple as much / as many
        # is 52 (fiftytwofold and
        # duoquinquagintuple are one token
        # each, fifty-twofold joins as fifty +
        # twofold, fifty-two-fold as fifty +
        # two + fold). Bounded: other -fold
        # (fiftythreefold), quindecuple, the
        # near-miss duquinquagintuple /
        # duoquinquagentuple spellings, and
        # the ambiguous fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay
        # distinct.
        if word(j) in ("fiftytwofold",
                       "duoquinquagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(52, j + 3)
        if word(j) == "fifty" and word(j + 1) \
                == "twofold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(52, j + 4)
        if word(j) == "fifty" and word(j + 1) \
                == "two" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(52, j + 5)
        # 13:44: fifty-threefold/
        # trequinquagintuple as much / as many
        # is 53 (fiftythreefold and
        # trequinquagintuple are one token
        # each, fifty-threefold joins as fifty +
        # threefold, fifty-three-fold as fifty +
        # three + fold). Bounded: other -fold
        # (fiftyfourfold), quindecuple, the
        # near-miss triquinquagintuple /
        # trequinquagentuple spellings, and
        # the ambiguous fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay
        # distinct.
        if word(j) in ("fiftythreefold",
                       "trequinquagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(53, j + 3)
        if word(j) == "fifty" and word(j + 1) \
                == "threefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(53, j + 4)
        if word(j) == "fifty" and word(j + 1) \
                == "three" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(53, j + 5)
        # 14:14: fifty-fourfold/
        # quattorquinquagintuple as much / as many
        # is 54 (fiftyfourfold and
        # quattorquinquagintuple are one token
        # each, fifty-fourfold joins as fifty +
        # fourfold, fifty-four-fold as fifty +
        # four + fold). Bounded: other -fold
        # (fiftyfivefold), quindecuple, the
        # near-miss quattuorquinquagintuple /
        # quattorquinquagentuple spellings, and
        # the ambiguous fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay
        # distinct.
        if word(j) in ("fiftyfourfold",
                       "quattorquinquagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(54, j + 3)
        if word(j) == "fifty" and word(j + 1) \
                == "fourfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(54, j + 4)
        if word(j) == "fifty" and word(j + 1) \
                == "four" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(54, j + 5)
        # 14:44: fifty-fivefold/
        # quinquinquagintuple as much / as many
        # is 55 (fiftyfivefold and
        # quinquinquagintuple are one token
        # each, fifty-fivefold joins as fifty +
        # fivefold, fifty-five-fold as fifty +
        # five + fold). Bounded: other -fold
        # (fiftysixfold), quindecuple, the
        # near-miss quinquequinquagintuple /
        # quinquinquagentuple spellings, and
        # the ambiguous fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay
        # distinct.
        if word(j) in ("fiftyfivefold",
                       "quinquinquagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(55, j + 3)
        if word(j) == "fifty" and word(j + 1) \
                == "fivefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(55, j + 4)
        if word(j) == "fifty" and word(j + 1) \
                == "five" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(55, j + 5)
        # 15:14: fifty-sixfold/
        # sexquinquagintuple as much / as many
        # is 56 (fiftysixfold and
        # sexquinquagintuple are one token
        # each, fifty-sixfold joins as fifty +
        # sixfold, fifty-six-fold as fifty +
        # six + fold). Bounded: other -fold
        # (fiftysevenfold), quindecuple, the
        # near-miss sexaquinquagintuple /
        # sexquinquagentuple spellings, and
        # the ambiguous fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay
        # distinct.
        if word(j) in ("fiftysixfold",
                       "sexquinquagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(56, j + 3)
        if word(j) == "fifty" and word(j + 1) \
                == "sixfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(56, j + 4)
        if word(j) == "fifty" and word(j + 1) \
                == "six" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(56, j + 5)
        # 15:44: fifty-sevenfold/
        # sepquinquagintuple as much / as many
        # is 57 (fiftysevenfold and
        # sepquinquagintuple are one token
        # each, fifty-sevenfold joins as fifty +
        # sevenfold, fifty-seven-fold as fifty +
        # seven + fold). Bounded: other -fold
        # (fiftyeightfold), quindecuple, the
        # near-miss sepaquinquagintuple /
        # sepquinquagentuple spellings, and
        # the ambiguous fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay
        # distinct.
        if word(j) in ("fiftysevenfold",
                       "sepquinquagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(57, j + 3)
        if word(j) == "fifty" and word(j + 1) \
                == "sevenfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(57, j + 4)
        if word(j) == "fifty" and word(j + 1) \
                == "seven" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(57, j + 5)
        # 16:14: fifty-eightfold/
        # octoquinquagintuple as much / as many
        # is 58 (fiftyeightfold and
        # octoquinquagintuple are one token
        # each, fifty-eightfold joins as fifty +
        # eightfold, fifty-eight-fold as fifty +
        # eight + fold). Bounded: other -fold
        # (fiftyninefold), quindecuple, the
        # near-miss octaquinquagintuple /
        # octoquinquagentuple spellings, and
        # the ambiguous fiftyeight-fold, fiftyseven-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay
        # distinct.
        if word(j) in ("fiftyeightfold",
                       "octoquinquagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(58, j + 3)
        if word(j) == "fifty" and word(j + 1) \
                == "eightfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(58, j + 4)
        if word(j) == "fifty" and word(j + 1) \
                == "eight" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(58, j + 5)
        # 16:44: fifty-ninefold/
        # novemquinquagintuple as much / as many
        # is 59 (fiftyninefold and
        # novemquinquagintuple are one token
        # each, fifty-ninefold joins as fifty +
        # ninefold, fifty-nine-fold as fifty +
        # nine + fold). Bounded: other -fold
        # (sixtifold), quindecuple, the
        # near-miss novenquinquagintuple /
        # novemquinquagentuple spellings, and
        # the ambiguous fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay
        # distinct.
        if word(j) in ("fiftyninefold",
                       "novemquinquagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(59, j + 3)
        if word(j) == "fifty" and word(j + 1) \
                == "ninefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(59, j + 4)
        if word(j) == "fifty" and word(j + 1) \
                == "nine" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(59, j + 5)
        # 17:14: sixtyfold/sexagintuple as
        # much / as many is 60 (sixtyfold and
        # sexagintuple are one token each,
        # sixty-fold joins as sixty + fold).
        # Bounded: other -fold
        # (sixty-onefold), sixtifold (Middle
        # English form), quindecuple, the
        # near-miss sexagentuple spelling, and
        # the ambiguous sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct.
        if word(j) in ("sixtyfold",
                       "sexagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(60, j + 3)
        if word(j) == "sixty" and word(j + 1) \
                == "fold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(60, j + 4)
        # 17:44: sixty-onefold/
        # unosexagintuple as much / as many
        # is 61 (sixtyonefold and
        # unosexagintuple are one token each,
        # sixty-onefold joins as sixty +
        # onefold, sixty-one-fold as sixty +
        # one + fold). Bounded: other -fold
        # (sixty-twofold), sixtifold (Middle
        # English form), quindecuple, the
        # near-miss unosexagentuple /
        # unsexagintuple spellings, and the
        # ambiguous sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct.
        if word(j) in ("sixtyonefold",
                       "unosexagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(61, j + 3)
        if word(j) == "sixty" and word(j + 1) \
                == "onefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(61, j + 4)
        if word(j) == "sixty" and word(j + 1) \
                == "one" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(61, j + 5)
        # 18:14: sixty-twofold/
        # duosexagintuple as much / as many
        # is 62 (sixtytwofold and
        # duosexagintuple are one token each,
        # sixty-twofold joins as sixty +
        # twofold, sixty-two-fold as sixty +
        # two + fold). Bounded: other -fold
        # (sixty-threefold), sixtifold (Middle
        # English form), quindecuple, the
        # near-miss duosexagentuple /
        # dosexagintuple spellings, and the
        # ambiguous sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct.
        if word(j) in ("sixtytwofold",
                       "duosexagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(62, j + 3)
        if word(j) == "sixty" and word(j + 1) \
                == "twofold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(62, j + 4)
        if word(j) == "sixty" and word(j + 1) \
                == "two" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(62, j + 5)
        # 18:44: sixty-threefold/
        # tresexagintuple as much / as many
        # is 63 (sixtythreefold and
        # tresexagintuple are one token each,
        # sixty-threefold joins as sixty +
        # threefold, sixty-three-fold as sixty +
        # three + fold). Bounded: other -fold
        # (sixty-fourfold), sixtifold (Middle
        # English form), quindecuple, the
        # near-miss tresexagentuple /
        # tesexagintuple spellings, and the
        # ambiguous sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct.
        if word(j) in ("sixtythreefold",
                       "tresexagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(63, j + 3)
        if word(j) == "sixty" and word(j + 1) \
                == "threefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(63, j + 4)
        if word(j) == "sixty" and word(j + 1) \
                == "three" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(63, j + 5)
        # 19:14: sixty-fourfold/
        # quattorsexagintuple as much / as many
        # is 64 (sixtyfourfold and
        # quattorsexagintuple are one token each,
        # sixty-fourfold joins as sixty +
        # fourfold, sixty-four-fold as sixty +
        # four + fold). Bounded: other -fold
        # (sixty-fivefold), sixtifold (Middle
        # English form), quindecuple, the
        # near-miss quattorsexagentuple /
        # quattosexagintuple spellings, and the
        # ambiguous sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Quattorsexagintuple is
        # the real 64-tuple name (tuple-name
        # listing verified 18:44 cycle, Simple
        # Wikipedia tuple names: 63
        # tresexagintuple, 64
        # quattorsexagintuple; probe on 18:44
        # base: folded 60-4 / 64-fold-as-much /
        # sixtyfourfold-as-much /
        # quattorsexagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("sixtyfourfold",
                       "quattorsexagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(64, j + 3)
        if word(j) == "sixty" and word(j + 1) \
                == "fourfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(64, j + 4)
        if word(j) == "sixty" and word(j + 1) \
                == "four" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(64, j + 5)
        # 19:44: sixty-fivefold/
        # quinsexagintuple as much / as many
        # is 65 (sixtyfivefold and
        # quinsexagintuple are one token each,
        # sixty-fivefold joins as sixty +
        # fivefold, sixty-five-fold as sixty +
        # five + fold). Bounded: other -fold
        # (sixty-sixfold), sixtifold (Middle
        # English form), quindecuple, the
        # near-miss quinsexagentuple /
        # quinesexagintuple spellings, and the
        # ambiguous sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Quinsexagintuple is
        # the real 65-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 19:44 cycle: 64 quattorsexagintuple,
        # 65 quinsexagintuple, 66
        # sexsexagintuple; probe on 19:14
        # base: folded 60-5 / 65-fold-as-much /
        # sixtyfivefold-as-much /
        # quinsexagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("sixtyfivefold",
                       "quinsexagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(65, j + 3)
        if word(j) == "sixty" and word(j + 1) \
                == "fivefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(65, j + 4)
        if word(j) == "sixty" and word(j + 1) \
                == "five" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(65, j + 5)
        # 20:14: sixty-sixfold/
        # sexsexagintuple as much / as many
        # is 66 (sixtysixfold and
        # sexsexagintuple are one token each,
        # sixty-sixfold joins as sixty +
        # sixfold, sixty-six-fold as sixty +
        # six + fold). Bounded: other -fold
        # (sixty-sevenfold), sixtifold (Middle
        # English form), quindecuple, the
        # near-miss sexsexagentuple /
        # sexesexagintuple spellings, and the
        # ambiguous sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Sexsexagintuple is
        # the real 66-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 20:14 cycle: 65 quinsexagintuple,
        # 66 sexsexagintuple, 67
        # sepsexagintuple; probe on 19:44
        # base: folded 60-6 / 66-fold-as-much /
        # sixtysixfold-as-much /
        # sexsexagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("sixtysixfold",
                       "sexsexagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(66, j + 3)
        if word(j) == "sixty" and word(j + 1) \
                == "sixfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(66, j + 4)
        if word(j) == "sixty" and word(j + 1) \
                == "six" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(66, j + 5)
        # 20:44: sixty-sevenfold/
        # sepsexagintuple as much / as many
        # is 67 (sixtysevenfold and
        # sepsexagintuple are one token each,
        # sixty-sevenfold joins as sixty +
        # sevenfold, sixty-seven-fold as sixty +
        # seven + fold). Bounded: other -fold
        # (sixty-eightfold), sixtifold (Middle
        # English form), quindecuple, the
        # near-miss sepsexagentuple /
        # sepesexagintuple spellings, and the
        # ambiguous sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Sepsexagintuple is
        # the real 67-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 20:44 cycle: 66 sexsexagintuple,
        # 67 sepsexagintuple, 68
        # octosexagintuple; probe on 20:14
        # base: folded 60-7 / 67-fold-as-much /
        # sixtysevenfold-as-much /
        # sepsexagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("sixtysevenfold",
                       "sepsexagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(67, j + 3)
        if word(j) == "sixty" and word(j + 1) \
                == "sevenfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(67, j + 4)
        if word(j) == "sixty" and word(j + 1) \
                == "seven" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(67, j + 5)
        # 21:14: sixty-eightfold/
        # octosexagintuple as much / as many
        # is 68 (sixtyeightfold and
        # octosexagintuple are one token each,
        # sixty-eightfold joins as sixty +
        # eightfold, sixty-eight-fold as sixty +
        # eight + fold). Bounded: other -fold
        # (sixty-ninefold), sixtifold (Middle
        # English form), quindecuple, the
        # near-miss octosexagentuple /
        # octoesexagintuple spellings, and the
        # ambiguous sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Octosexagintuple is
        # the real 68-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 21:14 cycle: 67 sepsexagintuple,
        # 68 octosexagintuple, 69
        # novemsexagintuple; probe on 20:44
        # base: folded 60-8 / 68-fold-as-much /
        # sixtyeightfold-as-much /
        # octosexagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("sixtyeightfold",
                       "octosexagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(68, j + 3)
        if word(j) == "sixty" and word(j + 1) \
                == "eightfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(68, j + 4)
        if word(j) == "sixty" and word(j + 1) \
                == "eight" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(68, j + 5)
        # 21:44: sixty-ninefold/
        # novemsexagintuple as much / as many
        # is 69 (sixtyninefold and
        # novemsexagintuple are one token each,
        # sixty-ninefold joins as sixty +
        # ninefold, sixty-nine-fold as sixty +
        # nine + fold). Bounded: other -fold
        # (seventyfold), sixtifold (Middle
        # English form), quindecuple, the
        # near-miss novemsexagentuple /
        # novemesexagintuple spellings, and the
        # ambiguous sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Novemsexagintuple is
        # the real 69-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 21:44 cycle: 68 octosexagintuple,
        # 69 novemsexagintuple, 70
        # septuagintuple; probe on 21:14
        # base: folded 60-9 / 69-fold-as-much /
        # sixtyninefold-as-much /
        # novemsexagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("sixtyninefold",
                       "novemsexagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(69, j + 3)
        if word(j) == "sixty" and word(j + 1) \
                == "ninefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(69, j + 4)
        if word(j) == "sixty" and word(j + 1) \
                == "nine" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(69, j + 5)
        # 22:14: seventyfold/
        # septuagintuple as much / as many
        # is 70 (seventyfold and
        # septuagintuple are one token each,
        # seventy-fold / seventy fold joins
        # as seventy + fold). Bounded: other
        # -fold (seventy-onefold), sixtifold
        # (Middle English form), quindecuple,
        # the near-miss septuagentuple
        # spelling, and the ambiguous seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Septuagintuple is
        # the real 70-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 22:14 cycle: 69 novemsexagintuple,
        # 70 septuagintuple, 71
        # unoseptuagintuple; probe on 21:44
        # base: folded seventyfold-as-much /
        # 70-fold-as-much /
        # septuagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("seventyfold",
                       "septuagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(70, j + 3)
        if word(j) == "seventy" and word(j + 1) \
                == "fold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(70, j + 4)
        # 22:44: seventy-onefold/
        # unoseptuagintuple as much / as many
        # is 71 (seventyonefold and
        # unoseptuagintuple are one token each,
        # seventy-onefold joins as seventy +
        # onefold, seventy-one-fold as seventy +
        # one + fold). Bounded: other -fold
        # (seventy-twofold), sixtifold (Middle
        # English form), quindecuple, the
        # near-miss unoseptuagentuple /
        # unseptuagintuple spellings, and the
        # ambiguous seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Unoseptuagintuple is
        # the real 71-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 22:44 cycle: 70 septuagintuple,
        # 71 unoseptuagintuple, 72
        # duoseptuagintuple; probe on 22:14
        # base: folded 70-onefold-as-much /
        # 71-fold-as-much /
        # seventyonefold-as-much /
        # unoseptuagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("seventyonefold",
                       "unoseptuagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(71, j + 3)
        if word(j) == "seventy" and word(j + 1) \
                == "onefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(71, j + 4)
        if word(j) == "seventy" and word(j + 1) \
                == "one" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(71, j + 5)
        # 23:14: seventy-twofold/
        # duoseptuagintuple as much / as many
        # is 72 (seventytwofold and
        # duoseptuagintuple are one token each,
        # seventy-twofold joins as seventy +
        # twofold, seventy-two-fold as seventy +
        # two + fold). Bounded: other -fold
        # (seventy-threefold), sixtifold (Middle
        # English form), quindecuple, the
        # near-miss duoseptuagentuple /
        # doseptuagintuple spellings, and the
        # ambiguous seventythree-fold, seventytwo-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Unoseptuagintuple is
        # the real 72-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 23:14 cycle: 71 unoseptuagintuple,
        # 72 duoseptuagintuple, 73
        # treseptuagintuple; probe on 22:44
        # base: folded 70-2 /
        # 72-fold-as-much /
        # seventytwofold-as-much /
        # duoseptuagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("seventytwofold",
                       "duoseptuagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(72, j + 3)
        if word(j) == "seventy" and word(j + 1) \
                == "twofold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(72, j + 4)
        if word(j) == "seventy" and word(j + 1) \
                == "two" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(72, j + 5)
        # 23:44: seventy-threefold/
        # treseptuagintuple as much / as many
        # is 73 (seventythreefold and
        # treseptuagintuple are one token each,
        # seventy-threefold joins as seventy +
        # threefold, seventy-three-fold as
        # seventy + three + fold). Bounded:
        # other -fold (seventy-fourfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # treseptuagentuple / teseptuagintuple
        # spellings, and the ambiguous
        # seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Treseptuagintuple is
        # the real 73-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 23:44 cycle: 72 duoseptuagintuple,
        # 73 treseptuagintuple, 74
        # quattorseptuagintuple; probe on
        # 23:14 base: folded 70-3 /
        # 73-fold-as-much /
        # seventythreefold-as-much /
        # treseptuagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("seventythreefold",
                       "treseptuagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(73, j + 3)
        if word(j) == "seventy" and word(j + 1) \
                == "threefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(73, j + 4)
        if word(j) == "seventy" and word(j + 1) \
                == "three" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(73, j + 5)
        # 00:14: seventy-fourfold/
        # quattorseptuagintuple as much / as many
        # is 74 (seventyfourfold and
        # quattorseptuagintuple are one token each,
        # seventy-fourfold joins as seventy +
        # fourfold, seventy-four-fold as
        # seventy + four + fold). Bounded:
        # other -fold (seventy-fivefold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # quattorseptuagentuple / quattoseptuagintuple
        # spellings, and the ambiguous
        # seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Quattorseptuagintuple is
        # the real 74-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 00:14 cycle: 73 treseptuagintuple,
        # 74 quattorseptuagintuple, 75
        # quinseptuagintuple; probe on
        # 23:44 base: folded 70-4 /
        # 74-fold-as-much /
        # seventyfourfold-as-much /
        # quattorseptuagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("seventyfourfold",
                       "quattorseptuagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(74, j + 3)
        if word(j) == "seventy" and word(j + 1) \
                == "fourfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(74, j + 4)
        if word(j) == "seventy" and word(j + 1) \
                == "four" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(74, j + 5)
        # 00:44: seventy-fivefold/
        # quinseptuagintuple as much / as many
        # is 75 (seventyfivefold and
        # quinseptuagintuple are one token each,
        # seventy-fivefold joins as seventy +
        # fivefold, seventy-five-fold as
        # seventy + five + fold). Bounded:
        # other -fold (seventy-sixfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # quinseptuagentuple / quiseptuagintuple
        # spellings, and the ambiguous
        # seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Quinseptuagintuple is
        # the real 75-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 00:44 cycle: 74 quattorseptuagintuple,
        # 75 quinseptuagintuple, 76
        # sexseptuagintuple; probe on
        # 00:14 base: folded 70-5 /
        # 75-fold-as-much /
        # seventyfivefold-as-much /
        # quinseptuagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("seventyfivefold",
                       "quinseptuagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(75, j + 3)
        if word(j) == "seventy" and word(j + 1) \
                == "fivefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(75, j + 4)
        if word(j) == "seventy" and word(j + 1) \
                == "five" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(75, j + 5)
        # 01:14: seventy-sixfold/
        # sexseptuagintuple as much / as many
        # is 76 (seventysixfold and
        # sexseptuagintuple are one token each,
        # seventy-sixfold joins as seventy +
        # sixfold, seventy-six-fold as
        # seventy + six + fold). Bounded:
        # other -fold (seventy-sevenfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # sexseptuagentuple / seseptuagintuple
        # spellings, and the ambiguous
        # seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Sexseptuagintuple is
        # the real 76-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 01:14 cycle: 75 quinseptuagintuple,
        # 76 sexseptuagintuple, 77
        # sepseptuagintuple; probe on
        # 00:44 base: folded 70-6 /
        # 76-fold-as-much /
        # seventysixfold-as-much /
        # sexseptuagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("seventysixfold",
                       "sexseptuagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(76, j + 3)
        if word(j) == "seventy" and word(j + 1) \
                == "sixfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(76, j + 4)
        if word(j) == "seventy" and word(j + 1) \
                == "six" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(76, j + 5)
        # 01:44: seventy-sevenfold/
        # sepseptuagintuple as much / as many
        # is 77 (seventysevenfold and
        # sepseptuagintuple are one token each,
        # seventy-sevenfold joins as seventy +
        # sevenfold, seventy-seven-fold as
        # seventy + seven + fold). Bounded:
        # other -fold (seventy-eightfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # sepseptuagentuple / seseptuagintuple
        # spellings, and the ambiguous
        # seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Sepseptuagintuple is
        # the real 77-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 01:44 cycle: 76 sexseptuagintuple,
        # 77 sepseptuagintuple, 78
        # octoseptuagintuple; probe on
        # 01:14 base: folded 70-7 /
        # 77-fold-as-much /
        # seventysevenfold-as-much /
        # sepseptuagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("seventysevenfold",
                       "sepseptuagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(77, j + 3)
        if word(j) == "seventy" and word(j + 1) \
                == "sevenfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(77, j + 4)
        if word(j) == "seventy" and word(j + 1) \
                == "seven" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(77, j + 5)
        # 02:14: seventy-eightfold/
        # octoseptuagintuple as much / as many
        # is 78 (seventyeightfold and
        # octoseptuagintuple are one token each,
        # seventy-eightfold joins as seventy +
        # eightfold, seventy-eight-fold as
        # seventy + eight + fold). Bounded:
        # other -fold (seventy-ninefold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # octoseptuagentuple / octoseptugintuple
        # spellings, and the ambiguous
        # seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Octoseptuagintuple is
        # the real 78-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 02:14 cycle: 77 sepseptuagintuple,
        # 78 octoseptuagintuple, 79
        # novemseptuagintuple; probe on
        # 01:44 base: folded 70-8 /
        # 78-fold-as-much /
        # seventyeightfold-as-much /
        # octoseptuagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("seventyeightfold",
                       "octoseptuagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(78, j + 3)
        if word(j) == "seventy" and word(j + 1) \
                == "eightfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(78, j + 4)
        if word(j) == "seventy" and word(j + 1) \
                == "eight" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(78, j + 5)
        # 02:44: seventy-ninefold/
        # novemseptuagintuple as much / as many
        # is 79 (seventyninefold and
        # novemseptuagintuple are one token each,
        # seventy-ninefold joins as seventy +
        # ninefold, seventy-nine-fold as
        # seventy + nine + fold). Bounded:
        # other -fold (eightyfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # novemseptuagentuple / novemseptugintuple
        # spellings, and the ambiguous
        # seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Novemseptuagintuple is
        # the real 79-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 02:44 cycle: 78 octoseptuagintuple,
        # 79 novemseptuagintuple, 80
        # octogintuple; probe on
        # 02:14 base: folded 70-9 /
        # 79-fold-as-much /
        # seventyninefold-as-much /
        # novemseptuagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("seventyninefold",
                       "novemseptuagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(79, j + 3)
        if word(j) == "seventy" and word(j + 1) \
                == "ninefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(79, j + 4)
        if word(j) == "seventy" and word(j + 1) \
                == "nine" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(79, j + 5)
        # 03:14: eightyfold/
        # octogintuple as much / as many
        # is 80 (eightyfold and
        # octogintuple are one token each,
        # eighty-fold / eighty fold joins
        # as eighty + fold). Bounded: other
        # -fold (eighty-onefold), sixtifold
        # (Middle English form), quindecuple,
        # the near-miss octogagentuple
        # spelling, and the ambiguous eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Octogintuple is
        # the real 80-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 03:14 cycle: 79 novemseptuagintuple,
        # 80 octogintuple, 81
        # unoctogintuple; probe on 02:44
        # base: folded eightyfold-as-much /
        # 80-fold-as-much /
        # octogintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("eightyfold",
                       "octogintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(80, j + 3)
        if word(j) == "eighty" and word(j + 1) \
                == "fold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(80, j + 4)
        # 03:44: eighty-onefold/
        # unoctogintuple as much / as many
        # is 81 (eightyonefold and
        # unoctogintuple are one token each,
        # eighty-onefold joins as eighty +
        # onefold, eighty-one-fold as
        # eighty + one + fold). Bounded:
        # other -fold (eighty-twofold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # unoctogagentuple / unooctogintuple
        # spellings, and the ambiguous eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Unoctogintuple is
        # the real 81-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 03:44 cycle: 80 octogintuple,
        # 81 unoctogintuple, 82
        # duooctogintuple; probe on
        # 03:14 base: folded 80-onefold-as-much /
        # 81-fold-as-much /
        # eightyonefold-as-much /
        # unoctogintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("eightyonefold",
                       "unoctogintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(81, j + 3)
        if word(j) == "eighty" and word(j + 1) \
                == "onefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(81, j + 4)
        if word(j) == "eighty" and word(j + 1) \
                == "one" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(81, j + 5)
        # 04:14: eighty-twofold/
        # duooctogintuple as much / as many
        # is 82 (eightytwofold and
        # duooctogintuple are one token each,
        # eighty-twofold joins as eighty +
        # twofold, eighty-two-fold as
        # eighty + two + fold). Bounded:
        # other -fold (eighty-threefold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # duooctogagentuple / dooctogintuple
        # spellings, and the ambiguous eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Duooctogintuple is
        # the real 82-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 04:14 cycle: 81 unoctogintuple,
        # 82 duooctogintuple, 83
        # treoctogintuple; probe on
        # 03:44 base: folded 80-2 /
        # 82-fold-as-much /
        # eightytwofold-as-much /
        # duooctogintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("eightytwofold",
                       "duooctogintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(82, j + 3)
        if word(j) == "eighty" and word(j + 1) \
                == "twofold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(82, j + 4)
        if word(j) == "eighty" and word(j + 1) \
                == "two" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(82, j + 5)
        # 04:44: eighty-threefold/
        # treoctogintuple as much / as many
        # is 83 (eightythreefold and
        # treoctogintuple are one token each,
        # eighty-threefold joins as eighty +
        # threefold, eighty-three-fold as
        # eighty + three + fold). Bounded:
        # other -fold (eighty-fourfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # treoctogagentuple / troctogintuple
        # spellings, and the ambiguous eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Treoctogintuple is
        # the real 83-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 04:44 cycle: 82 duooctogintuple,
        # 83 treoctogintuple, 84
        # quattoroctogintuple; probe on
        # 04:14 base: folded 80-3 /
        # 83-fold-as-much /
        # eightythreefold-as-much /
        # treoctogintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("eightythreefold",
                       "treoctogintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(83, j + 3)
        if word(j) == "eighty" and word(j + 1) \
                == "threefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(83, j + 4)
        if word(j) == "eighty" and word(j + 1) \
                == "three" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(83, j + 5)
        # 05:14: eighty-fourfold/
        # quattoroctogintuple as much / as many
        # is 84 (eightyfourfold and
        # quattoroctogintuple are one token each,
        # eighty-fourfold joins as eighty +
        # fourfold, eighty-four-fold as
        # eighty + four + fold). Bounded:
        # other -fold (eighty-fivefold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # quattuoroctogintuple / quattoroctigintuple
        # spellings, and the ambiguous eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Quattoroctogintuple is
        # the real 84-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 05:14 cycle: 83 treoctogintuple,
        # 84 quattoroctogintuple, 85
        # quinoctogintuple; probe on
        # 04:44 base: folded 80-4 /
        # 84-fold-as-much /
        # eightyfourfold-as-much /
        # quattoroctogintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("eightyfourfold",
                       "quattoroctogintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(84, j + 3)
        if word(j) == "eighty" and word(j + 1) \
                == "fourfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(84, j + 4)
        if word(j) == "eighty" and word(j + 1) \
                == "four" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(84, j + 5)
        # 05:44: eighty-fivefold/
        # quinoctogintuple as much / as many
        # is 85 (eightyfivefold and
        # quinoctogintuple are one token each,
        # eighty-fivefold joins as eighty +
        # fivefold, eighty-five-fold as
        # eighty + five + fold). Bounded:
        # other -fold (eighty-sixfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # quinqueoctogintuple / quinoctigintuple
        # spellings, and the ambiguous eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Quinoctogintuple is
        # the real 85-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 05:44 cycle: 84 quattoroctogintuple,
        # 85 quinoctogintuple, 86
        # sexoctogintuple; probe on
        # 05:14 base: folded 80-5 /
        # 85-fold-as-much /
        # eightyfivefold-as-much /
        # quinoctogintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("eightyfivefold",
                       "quinoctogintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(85, j + 3)
        if word(j) == "eighty" and word(j + 1) \
                == "fivefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(85, j + 4)
        if word(j) == "eighty" and word(j + 1) \
                == "five" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(85, j + 5)
        # 06:14: eighty-sixfold/
        # sexoctogintuple as much / as many
        # is 86 (eightysixfold and
        # sexoctogintuple are one token each,
        # eighty-sixfold joins as eighty +
        # sixfold, eighty-six-fold as
        # eighty + six + fold). Bounded:
        # other -fold (eighty-sevenfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # hexoctogintuple / sexoctigintuple
        # spellings, and the ambiguous eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Sexoctogintuple is
        # the real 86-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 06:14 cycle: 85 quinoctogintuple,
        # 86 sexoctogintuple, 87
        # sepoctogintuple; probe on
        # 05:44 base: folded 80-6 /
        # 86-fold-as-much /
        # eightysixfold-as-much /
        # sexoctogintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("eightysixfold",
                       "sexoctogintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(86, j + 3)
        if word(j) == "eighty" and word(j + 1) \
                == "sixfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(86, j + 4)
        if word(j) == "eighty" and word(j + 1) \
                == "six" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(86, j + 5)
        # 06:44: eighty-sevenfold/
        # sepoctogintuple as much / as many
        # is 87 (eightysevenfold and
        # sepoctogintuple are one token each,
        # eighty-sevenfold joins as eighty +
        # sevenfold, eighty-seven-fold as
        # eighty + seven + fold). Bounded:
        # other -fold (eighty-eightfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # heptaoctogintuple / sepoctigintuple
        # spellings, and the ambiguous eightyseven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Sepoctogintuple is
        # the real 87-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 06:44 cycle: 86 sexoctogintuple,
        # 87 sepoctogintuple, 88
        # octooctogintuple; probe on
        # 06:14 base: folded 80-7 /
        # 87-fold-as-much /
        # eightysevenfold-as-much /
        # sepoctogintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("eightysevenfold",
                       "sepoctogintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(87, j + 3)
        if word(j) == "eighty" and word(j + 1) \
                == "sevenfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(87, j + 4)
        if word(j) == "eighty" and word(j + 1) \
                == "seven" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(87, j + 5)
        # 07:14: eighty-eightfold/
        # octooctogintuple as much / as many
        # is 88 (eightyeightfold and
        # octooctogintuple are one token each,
        # eighty-eightfold joins as eighty +
        # eightfold, eighty-eight-fold as
        # eighty + eight + fold). Bounded:
        # other -fold (eighty-ninefold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # oktooctogintuple / octooctigintuple
        # spellings, and the ambiguous eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Octooctogintuple is
        # the real 88-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 07:14 cycle: 87 sepoctogintuple,
        # 88 octooctogintuple, 89
        # novemoctogintuple; probe on
        # 06:44 base: folded 80-8 /
        # 88-fold-as-much /
        # eightyeightfold-as-much /
        # octooctogintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("eightyeightfold",
                       "octooctogintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(88, j + 3)
        if word(j) == "eighty" and word(j + 1) \
                == "eightfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(88, j + 4)
        if word(j) == "eighty" and word(j + 1) \
                == "eight" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(88, j + 5)
        # 07:44: eighty-ninefold/
        # novemoctogintuple as much / as many
        # is 89 (eightyninefold and
        # novemoctogintuple are one token each,
        # eighty-ninefold joins as eighty +
        # ninefold, eighty-nine-fold as
        # eighty + nine + fold). Bounded:
        # other -fold (ninetyfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # enneaoctogintuple / novemoctigintuple
        # spellings, and the ambiguous eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Novemoctogintuple is
        # the real 89-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 07:44 cycle: 88 octooctogintuple,
        # 89 novemoctogintuple, 90
        # nonagintuple; probe on
        # 07:14 base: folded 80-9 /
        # 89-fold-as-much /
        # eightyninefold-as-much /
        # novemoctogintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("eightyninefold",
                       "novemoctogintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(89, j + 3)
        if word(j) == "eighty" and word(j + 1) \
                == "ninefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(89, j + 4)
        if word(j) == "eighty" and word(j + 1) \
                == "nine" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(89, j + 5)
        # 08:14: ninetyfold/
        # nonagintuple as much / as many
        # is 90 (ninetyfold and
        # nonagintuple are one token each,
        # ninety-fold / ninety fold joins
        # as ninety + fold). Bounded: other
        # -fold (ninety-onefold), sixtifold
        # (Middle English form), quindecuple,
        # the near-miss nonagagentuple
        # spelling, and the ambiguous ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Nonagintuple is
        # the real 90-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 08:14 cycle: 89 novemoctogintuple,
        # 90 nonagintuple, 91
        # unnonagintuple; probe on 07:44
        # base: folded ninetyfold-as-much /
        # 90-fold-as-much /
        # nonagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("ninetyfold",
                       "nonagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(90, j + 3)
        if word(j) == "ninety" and word(j + 1) \
                == "fold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(90, j + 4)
        # 08:44: ninety-onefold/
        # unnonagintuple as much / as many
        # is 91 (ninetyonefold and
        # unnonagintuple are one token each,
        # ninety-onefold joins as ninety +
        # onefold, ninety-one-fold as
        # ninety + one + fold). Bounded:
        # other -fold (ninety-twofold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # henanonagintuple / unnonagigintuple
        # spellings, and the ambiguous ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Unnonagintuple is
        # the real 91-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 08:44 cycle: 90 nonagintuple,
        # 91 unnonagintuple, 92
        # duononagintuple; probe on
        # 08:14 base: folded 90-onefold /
        # 91-fold-as-much /
        # ninetyonefold-as-much /
        # unnonagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("ninetyonefold",
                       "unnonagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(91, j + 3)
        if word(j) == "ninety" and word(j + 1) \
                == "onefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(91, j + 4)
        if word(j) == "ninety" and word(j + 1) \
                == "one" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(91, j + 5)
        # 09:14: ninety-twofold/
        # duononagintuple as much / as many
        # is 92 (ninetytwofold and
        # duononagintuple are one token each,
        # ninety-twofold joins as ninety +
        # twofold, ninety-two-fold as
        # ninety + two + fold). Bounded:
        # other -fold (ninety-threefold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # duononagentuple / dononagintuple
        # spellings, and the ambiguous ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Duononagintuple is
        # the real 92-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 09:14 cycle: 91 unnonagintuple,
        # 92 duononagintuple, 93
        # trenonagintuple; probe on
        # 08:44 base: folded 90-2 /
        # 92-fold-as-much /
        # ninetytwofold-as-much /
        # duononagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("ninetytwofold",
                       "duononagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(92, j + 3)
        if word(j) == "ninety" and word(j + 1) \
                == "twofold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(92, j + 4)
        if word(j) == "ninety" and word(j + 1) \
                == "two" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(92, j + 5)
        # 09:44: ninety-threefold/
        # trenonagintuple as much / as many
        # is 93 (ninetythreefold and
        # trenonagintuple are one token each,
        # ninety-threefold joins as ninety +
        # threefold, ninety-three-fold as
        # ninety + three + fold). Bounded:
        # other -fold (ninety-fourfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # trenonagentuple / trnonagintuple
        # spellings, and the ambiguous ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Trenonagintuple is
        # the real 93-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 09:44 cycle: 92 duononagintuple,
        # 93 trenonagintuple, 94
        # quattornonagintuple; probe on
        # 09:14 base: folded 90-3 /
        # 93-fold-as-much /
        # ninetythreefold-as-much /
        # trenonagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("ninetythreefold",
                       "trenonagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(93, j + 3)
        if word(j) == "ninety" and word(j + 1) \
                == "threefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(93, j + 4)
        if word(j) == "ninety" and word(j + 1) \
                == "three" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(93, j + 5)
        # 10:14: ninety-fourfold/
        # quattornonagintuple as much / as many
        # is 94 (ninetyfourfold and
        # quattornonagintuple are one token each,
        # ninety-fourfold joins as ninety +
        # fourfold, ninety-four-fold as
        # ninety + four + fold). Bounded:
        # other -fold (ninety-fivefold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # quattornonagentuple / quatnonagintuple
        # spellings, and the ambiguous ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Quattornonagintuple is
        # the real 94-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 10:14 cycle: 93 trenonagintuple,
        # 94 quattornonagintuple, 95
        # quinnonagintuple; probe on
        # 09:44 base: folded 90-4 /
        # 94-fold-as-much /
        # ninetyfourfold-as-much /
        # quattornonagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("ninetyfourfold",
                       "quattornonagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(94, j + 3)
        if word(j) == "ninety" and word(j + 1) \
                == "fourfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(94, j + 4)
        if word(j) == "ninety" and word(j + 1) \
                == "four" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(94, j + 5)
        # 10:44: ninety-fivefold/
        # quinnonagintuple as much / as many
        # is 95 (ninetyfivefold and
        # quinnonagintuple are one token each,
        # ninety-fivefold joins as ninety +
        # fivefold, ninety-five-fold as
        # ninety + five + fold). Bounded:
        # other -fold (ninety-sixfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # quinnonagentuple / quinonagintuple
        # spellings, and the ambiguous ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Quinnonagintuple is
        # the real 95-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 10:44 cycle: 94 quattornonagintuple,
        # 95 quinnonagintuple, 96
        # sexnonagintuple; probe on
        # 10:14 base: folded 90-5 /
        # 95-fold-as-much /
        # ninetyfivefold-as-much /
        # quinnonagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("ninetyfivefold",
                       "quinnonagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(95, j + 3)
        if word(j) == "ninety" and word(j + 1) \
                == "fivefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(95, j + 4)
        if word(j) == "ninety" and word(j + 1) \
                == "five" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(95, j + 5)
        # 11:14: ninety-sixfold/
        # sexnonagintuple as much / as many
        # is 96 (ninetysixfold and
        # sexnonagintuple are one token each,
        # ninety-sixfold joins as ninety +
        # sixfold, ninety-six-fold as
        # ninety + six + fold). Bounded:
        # other -fold (ninety-sevenfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # sexnonagentuple / sexonagintuple
        # spellings, and the ambiguous ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Sexnonagintuple is
        # the real 96-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 11:14 cycle: 95 quinnonagintuple,
        # 96 sexnonagintuple, 97
        # sepnonagintuple; probe on
        # 10:44 base: folded 90-6 /
        # 96-fold-as-much /
        # ninetysixfold-as-much /
        # sexnonagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("ninetysixfold",
                       "sexnonagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(96, j + 3)
        if word(j) == "ninety" and word(j + 1) \
                == "sixfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(96, j + 4)
        if word(j) == "ninety" and word(j + 1) \
                == "six" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(96, j + 5)
        # 11:44: ninety-sevenfold/
        # sepnonagintuple as much / as many
        # is 97 (ninetysevenfold and
        # sepnonagintuple are one token each,
        # ninety-sevenfold joins as ninety +
        # sevenfold, ninety-seven-fold as
        # ninety + seven + fold). Bounded:
        # other -fold (ninety-eightfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # sepnonagentuple / seponagintuple
        # spellings, and the ambiguous ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Sepnonagintuple is
        # the real 97-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 11:44 cycle: 96 sexnonagintuple,
        # 97 sepnonagintuple, 98
        # octononagintuple; probe on
        # 11:14 base: folded 90-7 /
        # 97-fold-as-much /
        # ninetysevenfold-as-much /
        # sepnonagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("ninetysevenfold",
                       "sepnonagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(97, j + 3)
        if word(j) == "ninety" and word(j + 1) \
                == "sevenfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(97, j + 4)
        if word(j) == "ninety" and word(j + 1) \
                == "seven" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(97, j + 5)
        # 12:14: ninety-eightfold/
        # octononagintuple as much / as many
        # is 98 (ninetyeightfold and
        # octononagintuple are one token each,
        # ninety-eightfold joins as ninety +
        # eightfold, ninety-eight-fold as
        # ninety + eight + fold). Bounded:
        # other -fold (ninety-ninefold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # octononagentuple / octonagintuple
        # spellings, and the ambiguous ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Octononagintuple is
        # the real 98-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 12:14 cycle: 97 sepnonagintuple,
        # 98 octononagintuple, 99
        # novemnonagintuple; probe on
        # 11:44 base: folded 90-8 /
        # 98-fold-as-much /
        # ninetyeightfold-as-much /
        # octononagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("ninetyeightfold",
                       "octononagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(98, j + 3)
        if word(j) == "ninety" and word(j + 1) \
                == "eightfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(98, j + 4)
        if word(j) == "ninety" and word(j + 1) \
                == "eight" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(98, j + 5)
        # 12:44: ninety-ninefold/
        # novemnonagintuple as much / as many
        # is 99 (ninetyninefold and
        # novemnonagintuple are one token each,
        # ninety-ninefold joins as ninety +
        # ninefold, ninety-nine-fold as
        # ninety + nine + fold). Bounded:
        # other -fold (hundredfold),
        # sixtifold (Middle English form),
        # quindecuple, the near-miss
        # novemnonagentuple / novemagintuple
        # spellings, and the ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Novemnonagintuple is
        # the real 99-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 12:44 cycle: 98 octononagintuple,
        # 99 novemnonagintuple, 100
        # centuple; probe on
        # 12:14 base: folded 90-9 /
        # 99-fold-as-much /
        # ninetyninefold-as-much /
        # novemnonagintuple-as-much, all 48
        # gate trials accepted, blocked member
        # submitted).
        if word(j) in ("ninetyninefold",
                       "novemnonagintuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(99, j + 3)
        if word(j) == "ninety" and word(j + 1) \
                == "ninefold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(99, j + 4)
        if word(j) == "ninety" and word(j + 1) \
                == "nine" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(99, j + 5)
        # 13:14: hundredfold/centuple as much /
        # as many is 100 (hundredfold and
        # centuple are one token each,
        # hundred-fold / hundred fold join as
        # hundred + fold, one hundredfold /
        # one-hundredfold as one + hundredfold,
        # one hundred fold / one-hundred-fold
        # as one + hundred + fold; 100 is not a
        # ninety-X compound, so this is not the
        # compound template). Bounded: other
        # -fold (two-hundredfold),
        # sixtifold (Middle English form),
        # quindecuple, hundred-onefold /
        # uncentuple (no 101 entry in the
        # tuple-name listing), the near-miss
        # centople / centupple spellings, and
        # the ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Centuple is the real
        # 100-tuple name (Simple Wikipedia
        # tuple names, re-verified 13:14 cycle:
        # 99 novemnonagintuple, 100 centuple,
        # 200 ducentuple; probe on 12:44 base:
        # stayed hundredfold-as-much /
        # centuple-as-much, folded
        # 100-fold-as-much /
        # 1-hundredfold-as-much, all 48 gate
        # trials accepted, blocked member
        # submitted).
        if word(j) in ("hundredfold",
                       "centuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(100, j + 3)
        if word(j) == "hundred" and word(j + 1) \
                == "fold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(100, j + 4)
        if word(j) == "one" and word(j + 1) \
                == "hundredfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(100, j + 4)
        if word(j) == "one" and word(j + 1) \
                == "hundred" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(100, j + 5)
        # 13:44: two-hundredfold/ducentuple
        # as much / as many is 200 (ducentuple
        # is one token, two-hundredfold /
        # two hundredfold join as two +
        # hundredfold, two-hundred-fold /
        # two hundred fold as two + hundred +
        # fold; solid twohundredfold is
        # unattested and stays distinct).
        # Bounded: other -fold
        # (three-hundredfold), sixtifold
        # (Middle English form), quindecuple,
        # hundred-onefold / uncentuple (no
        # 101 entry in the tuple-name
        # listing), the near-miss ducentople /
        # ducentupple spellings, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Ducentuple is the
        # real 200-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 13:44 cycle: 100 centuple, 200
        # ducentuple, 300 trecentuple; probe
        # on 13:14 base: folded 2-100 / 2100 /
        # 200-fold-as-much, stayed
        # ducentuple-as-much, all 48 gate
        # trials accepted, blocked member
        # submitted).
        if word(j) == "ducentuple" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(200, j + 3)
        if word(j) == "two" and word(j + 1) \
                == "hundredfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(200, j + 4)
        if word(j) == "two" and word(j + 1) \
                == "hundred" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(200, j + 5)
        # 14:14: three-hundredfold/trecentuple
        # as much / as many is 300 (trecentuple
        # is one token, three-hundredfold /
        # three hundredfold join as three +
        # hundredfold, three-hundred-fold /
        # three hundred fold as three +
        # hundred +
        # fold; solid threehundredfold is
        # unattested and stays distinct).
        # Bounded: other -fold
        # (four-hundredfold), sixtifold
        # (Middle English form), quindecuple,
        # hundred-onefold / uncentuple (no
        # 101 entry in the tuple-name
        # listing), the near-miss trecentople /
        # trecentupple spellings, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins
        # stay distinct. Trecentuple is the
        # real 300-tuple name (Simple
        # Wikipedia tuple names, re-verified
        # 14:14 cycle: 100 centuple, 200
        # ducentuple, 300 trecentuple, 400
        # quadringentuple; probe on 13:44
        # base: folded 3-100 / 3100 /
        # 300-fold-as-much, stayed
        # trecentuple-as-much, all 48 gate
        # trials accepted, blocked member
        # submitted).
        if word(j) == "trecentuple" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(300, j + 3)
        if word(j) == "three" and word(j + 1) \
                == "hundredfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(300, j + 4)
        if word(j) == "three" and word(j + 1) \
                == "hundred" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(300, j + 5)
        # 14:44: four-hundredfold/quadringentuple
        # as much / as many is 400
        # (quadringentuple is one token,
        # four-hundredfold / four hundredfold
        # join as four + hundredfold,
        # four-hundred-fold / four hundred fold
        # as four + hundred + fold; solid
        # fourhundredfold is unattested and
        # stays distinct). Bounded: other -fold
        # (five-hundredfold), sixtifold (Middle
        # English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # near-miss quadringentople /
        # quadringentupple spellings, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # Quadringentuple is the real 400-tuple
        # name (Simple Wikipedia tuple names,
        # re-verified 14:44 cycle: 300
        # trecentuple, 400 quadringentuple, 500
        # quingentuple; probe on 14:14 base:
        # folded 4-100 / 4100 /
        # 400-fold-as-much, stayed
        # quadringentuple-as-much, all 48 gate
        # trials accepted, blocked member
        # submitted).
        if word(j) == "quadringentuple" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(400, j + 3)
        if word(j) == "four" and word(j + 1) \
                == "hundredfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(400, j + 4)
        if word(j) == "four" and word(j + 1) \
                == "hundred" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(400, j + 5)
        # 15:14: five-hundredfold/quingentuple
        # as much / as many is 500
        # (quingentuple is one token,
        # five-hundredfold / five hundredfold
        # join as five + hundredfold,
        # five-hundred-fold / five hundred fold
        # as five + hundred + fold; solid
        # fivehundredfold is unattested and
        # stays distinct). Bounded: other -fold
        # (six-hundredfold), sixtifold (Middle
        # English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # near-miss quingentople /
        # quingentupple spellings, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # Quingentuple is the real 500-tuple
        # name (Simple Wikipedia tuple names,
        # re-verified 15:14 cycle: 400
        # quadringentuple, 500
        # quingentuple, 600 sescentuple; probe on 14:44 base:
        # folded 5-100 / 5100 /
        # 500-fold-as-much, stayed
        # quingentuple-as-much, all 48 gate
        # trials accepted, blocked member
        # submitted).
        if word(j) == "quingentuple" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(500, j + 3)
        if word(j) == "five" and word(j + 1) \
                == "hundredfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(500, j + 4)
        if word(j) == "five" and word(j + 1) \
                == "hundred" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(500, j + 5)
        # 15:44: six-hundredfold/sescentuple
        # as much / as many is 600
        # (sescentuple is one token,
        # six-hundredfold / six hundredfold
        # join as six + hundredfold,
        # six-hundred-fold / six hundred fold
        # as six + hundred + fold; solid
        # sixhundredfold is unattested and
        # stays distinct). Bounded: other -fold
        # (seven-hundredfold), sixtifold (Middle
        # English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # near-miss sescentople /
        # sescentupple spellings, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # Sescentuple is the real 600-tuple
        # name (Simple Wikipedia tuple names,
        # re-verified 15:44 cycle: 500
        # quingentuple, 600
        # sescentuple, 700 septingentuple; probe on 15:14 base:
        # folded 6-100 / 6100 /
        # 600-fold-as-much, stayed
        # sescentuple-as-much, all 48 gate
        # trials accepted, blocked member
        # submitted).
        if word(j) == "sescentuple" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(600, j + 3)
        if word(j) == "six" and word(j + 1) \
                == "hundredfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(600, j + 4)
        if word(j) == "six" and word(j + 1) \
                == "hundred" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(600, j + 5)
        # 16:14: seven-hundredfold/septingentuple
        # as much / as many is 700
        # (septingentuple is one token,
        # seven-hundredfold / seven hundredfold
        # join as seven + hundredfold,
        # seven-hundred-fold / seven hundred fold
        # as seven + hundred + fold; solid
        # sevenhundredfold is unattested and
        # stays distinct). Bounded: other -fold
        # (eight-hundredfold), sixtifold (Middle
        # English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # near-miss septingentople /
        # septingentupple spellings, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # Septingentuple is the real 700-tuple
        # name (Simple Wikipedia tuple names,
        # re-verified 16:14 cycle: 600
        # sescentuple, 700
        # septingentuple, 800 octingentuple; probe on 15:44 base:
        # folded 7-100 / 7100 /
        # 700-fold-as-much, stayed
        # septingentuple-as-much, all 48 gate
        # trials accepted, blocked member
        # submitted).
        if word(j) == "septingentuple" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(700, j + 3)
        if word(j) == "seven" and word(j + 1) \
                == "hundredfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(700, j + 4)
        if word(j) == "seven" and word(j + 1) \
                == "hundred" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(700, j + 5)
        # 16:44: eight-hundredfold/octingentuple
        # as much / as many is 800
        # (octingentuple is one token,
        # eight-hundredfold / eight hundredfold
        # join as eight + hundredfold,
        # eight-hundred-fold / eight hundred fold
        # as eight + hundred + fold; solid
        # eighthundredfold is unattested and
        # stays distinct). Bounded: other -fold
        # (nine-hundredfold), sixtifold (Middle
        # English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # near-miss octingentople /
        # octingentupple spellings, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # Octingentuple is the real 800-tuple
        # name (Simple Wikipedia tuple names,
        # re-verified 16:44 cycle: 700
        # septingentuple, 800
        # octingentuple, 900 nongentuple; probe on 16:14 base:
        # folded 8-100 / 8100 /
        # 800-fold-as-much, stayed
        # octingentuple-as-much, all 48 gate
        # trials accepted, blocked member
        # submitted).
        if word(j) == "octingentuple" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(800, j + 3)
        if word(j) == "eight" and word(j + 1) \
                == "hundredfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(800, j + 4)
        if word(j) == "eight" and word(j + 1) \
                == "hundred" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(800, j + 5)
        # 17:14: nine-hundredfold/nongentuple
        # as much / as many is 900
        # (nongentuple is one token,
        # nine-hundredfold / nine hundredfold
        # join as nine + hundredfold,
        # nine-hundred-fold / nine hundred fold
        # as nine + hundred + fold; solid
        # ninehundredfold is unattested and
        # stays distinct). Bounded: other -fold
        # (thousandfold), sixtifold (Middle
        # English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # near-miss nongentople /
        # nongentupple spellings, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # Nongentuple is the real 900-tuple
        # name (Simple Wikipedia tuple names,
        # re-verified 17:14 cycle: 800
        # octingentuple, 900
        # nongentuple, 1000 milluple; probe on 16:44 base:
        # folded 9-100 / 9100 /
        # 900-fold-as-much, stayed
        # nongentuple-as-much, all 48 gate
        # trials accepted, blocked member
        # submitted).
        if word(j) == "nongentuple" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(900, j + 3)
        if word(j) == "nine" and word(j + 1) \
                == "hundredfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(900, j + 4)
        if word(j) == "nine" and word(j + 1) \
                == "hundred" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(900, j + 5)
        # 17:44: thousandfold/milluple
        # as much / as many is 1000
        # (milluple and thousandfold are
        # each one token, thousand-fold /
        # thousand fold join as thousand +
        # fold). Bounded: other -fold
        # (ten-thousandfold), sixtifold (Middle
        # English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # alternative name chiliad, the
        # near-miss millople /
        # millupple spellings, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # Milluple is the real 1000-tuple
        # name (Simple Wikipedia tuple names,
        # re-verified 17:44 cycle: 900
        # nongentuple, 1000
        # milluple, 10000 decimilluple; probe on 17:14 base:
        # stayed thousandfold-as-much /
        # milluple-as-much, folded
        # 1000-fold-as-much, all 48 gate
        # trials accepted, blocked member
        # submitted).
        if word(j) == "milluple" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(1000, j + 3)
        if word(j) == "thousandfold" \
                and word(j + 1) == "as" \
                and word(j + 2) \
                in ("much", "many"):
            return claim(1000, j + 3)
        if word(j) == "thousand" and word(j + 1) \
                == "fold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(1000, j + 4)
        # 18:14: ten-thousandfold/decimilluple
        # as much / as many is 10000
        # (decimilluple is one token,
        # ten-thousandfold / ten thousandfold
        # join as ten + thousandfold,
        # ten-thousand-fold / ten thousand
        # fold as ten + thousand + fold; solid
        # tenthousandfold is unattested and
        # stays distinct). Bounded: other -fold
        # (hundred-thousandfold), sixtifold
        # (Middle English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # alternative name decichilad, myriad
        # (folds bare to 10000, as-much tail
        # not claimed), the near-miss
        # decimillople / decimillupple /
        # decamilluple spellings, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # Decimilluple is the real 10000-tuple
        # name (Simple Wikipedia tuple names,
        # re-verified 18:14 cycle: 1000
        # milluple, 10000 decimilluple,
        # 100000 centimillupe as listed; probe
        # on 17:44 base: folded 10-1000 /
        # 10000-fold-as-much, stayed
        # decimilluple-as-much, all 54 gate
        # trials accepted, blocked member
        # submitted).
        if word(j) == "decimilluple" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(10000, j + 3)
        if word(j) == "ten" and word(j + 1) \
                == "thousandfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(10000, j + 4)
        if word(j) == "ten" and word(j + 1) \
                == "thousand" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(10000, j + 5)
        # 18:44: hundred-thousandfold/centimillupe
        # as much / as many is 100000
        # (centimillupe is one token,
        # hundred-thousandfold / hundred thousandfold
        # join as hundred + thousandfold,
        # hundred-thousand-fold / hundred
        # thousand fold as hundred + thousand
        # + fold; solid
        # hundredthousandfold is unattested and
        # stays distinct). Bounded: other -fold
        # (millionfold), sixtifold
        # (Middle English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # alternative name centichilad, the
        # near-miss centimilluple /
        # centimillople / centimillupple /
        # centamillupe spellings, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # Centimillupe is the real 100000-tuple
        # name (Simple Wikipedia tuple names,
        # re-verified 18:44 cycle: 1000
        # milluple, 10000 decimilluple,
        # 100000 centimillupe as listed
        # (alternative centichilad; next
        # 1000000 micruple); probe on 18:14
        # base: folded 100-1000 /
        # 100000-fold-as-much, stayed
        # centimillupe-as-much, all 54 gate
        # trials accepted, blocked member
        # submitted).
        if word(j) == "centimillupe" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(100000, j + 3)
        if word(j) == "hundred" and word(j + 1) \
                == "thousandfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(100000, j + 4)
        if word(j) == "hundred" and word(j + 1) \
                == "thousand" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(100000, j + 5)
        # 19:14: millionfold/micruple
        # as much / as many is 1000000
        # (millionfold/micruple are one token,
        # million-fold / million fold join as
        # million + fold). Bounded: other -fold
        # (ten-millionfold), sixtifold
        # (Middle English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # alternative name megad, the
        # near-miss microple /
        # micrupple / micruble spellings, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # Micruple is the real 1000000-tuple
        # name (Simple Wikipedia tuple names,
        # re-verified 19:14 cycle: 100000
        # centimillupe, 1000000 micruple
        # (alternative megad; next
        # 10000000 decimicruple); probe on 18:44
        # base: stayed millionfold-as-much /
        # micruple-as-much, folded
        # 1000000-fold-as-much, all 54 gate
        # trials accepted, blocked member
        # submitted).
        if word(j) in ("millionfold", "micruple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(1000000, j + 3)
        if word(j) == "million" and word(j + 1) \
                == "fold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(1000000, j + 4)
        # 19:44: ten-millionfold/decimicruple
        # as much / as many is 10000000
        # (decimicruple is one token,
        # ten-millionfold / ten millionfold
        # join as ten + millionfold,
        # ten-million-fold / ten million
        # fold as ten + million + fold; solid
        # tenmillionfold is unattested and
        # stays distinct). Bounded: other -fold
        # (hundred-millionfold), sixtifold
        # (Middle English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # alternative name decimegad, the
        # near-miss decimicrople /
        # decimicrupple / decimicruble spellings,
        # and the ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay
        # distinct.
        # Decimicruple is the real 10000000-tuple
        # name (Simple Wikipedia tuple names,
        # re-verified 19:44 cycle: 1000000
        # micruple, 10000000 decimicruple
        # (alternative decimegad; no
        # 100000000 entry, next listed
        # 1000000000 nanuple); probe on 19:14
        # base: folded 10-1000000 /
        # 10000000-fold-as-much, stayed
        # decimicruple-as-much, all 54 gate
        # trials accepted, blocked member
        # submitted).
        if word(j) == "decimicruple" \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(10000000, j + 3)
        if word(j) == "ten" and word(j + 1) \
                == "millionfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(10000000, j + 4)
        if word(j) == "ten" and word(j + 1) \
                == "million" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(10000000, j + 5)
        # 20:14: hundred-millionfold as much
        # / as many is 100000000
        # (hundred-millionfold / hundred
        # millionfold join as hundred +
        # millionfold, hundred-million-fold /
        # hundred million fold as hundred +
        # million + fold; solid
        # hundredmillionfold is unattested
        # and stays distinct). Bounded: other
        # -fold (billionfold), the systematic
        # centimicruple (no 100000000 entry
        # in the tuple-name listing, next
        # listed 1000000000 nanuple),
        # sixtifold, quindecuple,
        # hundred-onefold / uncentuple, and
        # the ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay
        # distinct.
        # Probe on 19:44 base: folded
        # 100-1000000 / 100000000-fold-as-much,
        # all 54 gate trials accepted, blocked
        # member submitted.
        if word(j) == "hundred" and word(j + 1) \
                == "millionfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(100000000, j + 4)
        if word(j) == "hundred" and word(j + 1) \
                == "million" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(100000000, j + 5)
        # 20:44: billionfold/nanuple
        # as much / as many is 1000000000
        # (billionfold/nanuple are one token,
        # billion-fold / billion fold join as
        # billion + fold). Bounded: other
        # -fold (ten-billionfold), sixtifold
        # (Middle English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # alternative name gigad, the
        # systematic decinanuple (no
        # 10000000000 entry in the listing,
        # next listed 1000000000000 picuple),
        # the near-miss nanouple / nanupple /
        # nanuble spellings, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # Nanuple is the real 1000000000-tuple
        # name (Simple Wikipedia tuple names,
        # re-verified 20:44 cycle: 10000000
        # decimicruple, 1000000000 nanuple,
        # next listed 1000000000000 picuple);
        # probe on 20:14 base: stayed
        # billionfold-as-much /
        # nanuple-as-much, folded
        # 1000000000-fold-as-much, all 54 gate
        # trials accepted, blocked member
        # submitted.
        if word(j) in ("billionfold", "nanuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(1000000000, j + 3)
        if word(j) == "billion" and word(j + 1) \
                == "fold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(1000000000, j + 4)
        # 21:14: ten-billionfold
        # as much / as many is 10000000000
        # (ten-billionfold / ten billionfold
        # join as ten + billionfold,
        # ten-billion-fold / ten billion
        # fold as ten + billion + fold; solid
        # tenbillionfold is unattested and
        # stays distinct). Bounded: other
        # -fold (hundred-billionfold),
        # sixtifold (Middle English form),
        # quindecuple, hundred-onefold /
        # uncentuple (no 101 entry in the
        # tuple-name listing), the systematic
        # decinanuple (no 10000000000 entry
        # in the listing, next listed
        # 1000000000000 picuple), and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # No 10000000000 tuple name exists in
        # the listing (Simple Wikipedia tuple
        # names, re-verified 20:44 cycle:
        # 1000000000 nanuple, next listed
        # 1000000000000 picuple); probe on
        # 20:44 base: folded 10-1000000000 /
        # 10000000000-fold-as-much, all 54
        # gate trials accepted, blocked
        # member submitted.
        if word(j) == "ten" and word(j + 1) \
                == "billionfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(10000000000, j + 4)
        if word(j) == "ten" and word(j + 1) \
                == "billion" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(10000000000, j + 5)
        # 21:44: hundred-billionfold
        # as much / as many is 100000000000
        # (hundred-billionfold / hundred
        # billionfold join as hundred +
        # billionfold, hundred-billion-fold /
        # hundred billion fold as hundred +
        # billion + fold; solid
        # hundredbillionfold is unattested
        # and stays distinct). Bounded: other
        # -fold (trillionfold/picuple),
        # sixtifold (Middle English form),
        # quindecuple, hundred-onefold /
        # uncentuple (no 101 entry in the
        # tuple-name listing), the systematic
        # centinanuple (no 100000000000 entry
        # in the listing, next listed
        # 1000000000000 picuple), and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # No 100000000000 tuple name exists in
        # the listing (Simple Wikipedia tuple
        # names, re-verified 20:44 cycle:
        # 1000000000 nanuple, next listed
        # 1000000000000 picuple); probe on
        # 21:14 base: folded 100-1000000000 /
        # 100000000000-fold-as-much, all 54
        # gate trials accepted, blocked
        # member submitted.
        if word(j) == "hundred" and word(j + 1) \
                == "billionfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(100000000000, j + 4)
        if word(j) == "hundred" and word(j + 1) \
                == "billion" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(100000000000, j + 5)
        # 22:14: trillionfold/picuple
        # as much / as many is 1000000000000
        # (trillionfold/picuple are one token,
        # trillion-fold / trillion fold join as
        # trillion + fold). Bounded: other
        # -fold (ten-trillionfold), sixtifold
        # (Middle English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # alternative name terad, the
        # systematic decipicuple, the
        # near-miss picouple / picupple /
        # picuble spellings, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # Picuple is the real 1000000000000-
        # tuple name (Simple Wikipedia tuple
        # names, re-verified 20:44 cycle:
        # 1000000000 nanuple, next listed
        # 1000000000000 picuple); probe on
        # 21:44 base: stayed
        # trillionfold-as-much /
        # picuple-as-much, folded
        # 1000000000000-fold-as-much, all 54
        # gate trials accepted, blocked
        # member submitted.
        if word(j) in ("trillionfold", "picuple") \
                and word(j + 1) == "as" \
                and word(j + 2) in ("much", "many"):
            return claim(1000000000000, j + 3)
        if word(j) == "trillion" and word(j + 1) \
                == "fold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(1000000000000, j + 4)
        # 22:44: ten-trillionfold
        # as much / as many is 10000000000000
        # (ten-trillionfold / ten trillionfold
        # join as ten + trillionfold,
        # ten-trillion-fold / ten trillion
        # fold as ten + trillion + fold; solid
        # tentrillionfold is unattested and
        # stays distinct). Bounded: other
        # -fold (hundred-trillionfold),
        # sixtifold (Middle English form),
        # quindecuple, hundred-onefold /
        # uncentuple (no 101 entry in the
        # tuple-name listing), the systematic
        # decipicuple, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # No 10000000000000 tuple name exists
        # in the listing (Simple Wikipedia
        # tuple names, re-verified 20:44 cycle:
        # 1000000000 nanuple, next listed
        # 1000000000000 picuple); probe on
        # 22:14 base: folded 10-1000000000000 /
        # 10000000000000-fold-as-much, all 54
        # gate trials accepted, blocked
        # member submitted.
        if word(j) == "ten" and word(j + 1) \
                == "trillionfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(10000000000000, j + 4)
        if word(j) == "ten" and word(j + 1) \
                == "trillion" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(10000000000000, j + 5)
        # 23:14: hundred-trillionfold
        # as much / as many is 100000000000000
        # (hundred-trillionfold / hundred trillionfold
        # join as hundred + trillionfold,
        # hundred-trillion-fold / hundred
        # trillion fold as hundred + trillion + fold; solid
        # hundredtrillionfold is unattested and
        # stays distinct). Bounded: other
        # -fold (thousand-trillionfold),
        # sixtifold (Middle English form),
        # quindecuple, hundred-onefold /
        # uncentuple (no 101 entry in the
        # tuple-name listing), the systematic
        # centipicuple, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # No 100000000000000 tuple name exists
        # in the listing (Simple Wikipedia
        # tuple names, re-verified 20:44 cycle:
        # 1000000000 nanuple, next listed
        # 1000000000000 picuple); probe on
        # 22:44 base: folded 100-1000000000000 /
        # 100000000000000-fold-as-much, all 54
        # gate trials accepted, blocked
        # member submitted.
        if word(j) == "hundred" and word(j + 1) \
                == "trillionfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(100000000000000, j + 4)
        if word(j) == "hundred" and word(j + 1) \
                == "trillion" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(100000000000000, j + 5)
        # 23:44: thousand-trillionfold
        # as much / as many is 1000000000000000
        # (thousand-trillionfold / thousand trillionfold
        # join as thousand + trillionfold,
        # thousand-trillion-fold / thousand
        # trillion fold as thousand + trillion + fold; solid
        # thousandtrillionfold is unattested and
        # stays distinct). Bounded: other
        # -fold (ten-thousand-trillionfold),
        # quadrillionfold, sixtifold (Middle
        # English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # systematic centipicuple, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # No 1000000000000000 tuple name exists
        # in the listing (Simple Wikipedia
        # tuple names, re-verified 20:44 cycle:
        # 1000000000 nanuple, next listed
        # 1000000000000 picuple); probe on
        # 23:14 base: folded 1000-1000000000000 /
        # 1000000000000000-fold-as-much, all 54
        # gate trials accepted, blocked
        # member submitted.
        if word(j) == "thousand" and word(j + 1) \
                == "trillionfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(1000000000000000, j + 4)
        if word(j) == "thousand" and word(j + 1) \
                == "trillion" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(1000000000000000, j + 5)
        # 00:14: ten-thousand-trillionfold
        # as much / as many is 10000000000000000
        # (ten-thousand-trillionfold / ten thousand
        # trillionfold join as ten + thousand +
        # trillionfold, ten-thousand-trillion-fold /
        # ten thousand trillion fold as ten +
        # thousand + trillion + fold; solid
        # tenthousandtrillionfold is unattested and
        # stays distinct). Bounded: other
        # -fold (hundred-thousand-trillionfold),
        # quadrillionfold, sixtifold (Middle
        # English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # systematic centipicuple, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # No 10000000000000000 tuple name exists
        # in the listing (Simple Wikipedia
        # tuple names, re-verified 20:44 cycle:
        # 1000000000 nanuple, next listed
        # 1000000000000 picuple); probe on
        # 23:44 base: folded 10000-1000000000000 /
        # 10000000000000000-fold-as-much, all 54
        # gate trials accepted, blocked
        # member submitted.
        if word(j) == "ten" and word(j + 1) \
                == "thousand" and word(j + 2) \
                == "trillionfold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(10000000000000000, j + 5)
        if word(j) == "ten" and word(j + 1) \
                == "thousand" and word(j + 2) \
                == "trillion" and word(j + 3) \
                == "fold" and word(j + 4) \
                == "as" and word(j + 5) \
                in ("much", "many"):
            return claim(10000000000000000, j + 6)
        # 00:44: hundred-thousand-trillionfold
        # as much / as many is 100000000000000000
        # (hundred-thousand-trillionfold / hundred
        # thousand trillionfold join as hundred + thousand +
        # trillionfold, hundred-thousand-trillion-fold /
        # hundred thousand trillion fold as hundred
        # + thousand + trillion + fold; solid
        # hundredthousandtrillionfold is unattested and
        # stays distinct). Bounded: other
        # -fold (million-trillionfold),
        # quadrillionfold, sixtifold (Middle
        # English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # systematic centipicuple, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # No 100000000000000000 tuple name exists
        # in the listing (Simple Wikipedia
        # tuple names, re-verified 20:44 cycle:
        # 1000000000 nanuple, next listed
        # 1000000000000 picuple); probe on
        # 00:14 base: folded 100000-1000000000000 /
        # 100000000000000000-fold-as-much, all 54
        # gate trials accepted, blocked
        # member submitted.
        if word(j) == "hundred" and word(j + 1) \
                == "thousand" and word(j + 2) \
                == "trillionfold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(100000000000000000, j + 5)
        if word(j) == "hundred" and word(j + 1) \
                == "thousand" and word(j + 2) \
                == "trillion" and word(j + 3) \
                == "fold" and word(j + 4) \
                == "as" and word(j + 5) \
                in ("much", "many"):
            return claim(100000000000000000, j + 6)
        # 01:14: million-trillionfold
        # as much / as many is 1000000000000000000
        # (million-trillionfold / million
        # trillionfold join as million +
        # trillionfold, million-trillion-fold /
        # million trillion fold as million
        # + trillion + fold; solid
        # milliontrillionfold is unattested and
        # stays distinct). Bounded: other
        # -fold (ten-million-trillionfold),
        # quadrillionfold, sixtifold (Middle
        # English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # systematic centipicuple, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # No 1000000000000000000 tuple name exists
        # in the listing (Simple Wikipedia
        # tuple names, re-verified 20:44 cycle:
        # 1000000000 nanuple, next listed
        # 1000000000000 picuple); probe on
        # 00:44 base: folded 1000000-1000000000000 /
        # 1000000000000000000-fold-as-much, all 54
        # gate trials accepted, blocked
        # member submitted.
        if word(j) == "million" and word(j + 1) \
                == "trillionfold" and word(j + 2) \
                == "as" and word(j + 3) \
                in ("much", "many"):
            return claim(1000000000000000000, j + 4)
        if word(j) == "million" and word(j + 1) \
                == "trillion" and word(j + 2) \
                == "fold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(1000000000000000000, j + 5)
        # 01:44: ten-million-trillionfold
        # as much / as many is 10000000000000000000
        # (ten-million-trillionfold / ten million
        # trillionfold join as ten + million +
        # trillionfold, ten-million-trillion-fold /
        # ten million trillion fold as ten +
        # million + trillion + fold; solid
        # tenmilliontrillionfold is unattested and
        # stays distinct). Bounded: other
        # -fold (hundred-million-trillionfold),
        # quadrillionfold, sixtifold (Middle
        # English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # systematic centipicuple, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # No 10000000000000000000 tuple name exists
        # in the listing (Simple Wikipedia
        # tuple names, re-verified 20:44 cycle:
        # 1000000000 nanuple, next listed
        # 1000000000000 picuple); probe on
        # 01:14 base: folded 10000000-1000000000000 /
        # 10000000000000000000-fold-as-much, all 54
        # gate trials accepted, blocked
        # member submitted.
        if word(j) == "ten" and word(j + 1) \
                == "million" and word(j + 2) \
                == "trillionfold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(10000000000000000000, j + 5)
        if word(j) == "ten" and word(j + 1) \
                == "million" and word(j + 2) \
                == "trillion" and word(j + 3) \
                == "fold" and word(j + 4) \
                == "as" and word(j + 5) \
                in ("much", "many"):
            return claim(10000000000000000000, j + 6)
        # 02:14: hundred-million-trillionfold
        # as much / as many is 100000000000000000000
        # (hundred-million-trillionfold / hundred million
        # trillionfold join as hundred + million +
        # trillionfold, hundred-million-trillion-fold /
        # hundred million trillion fold as hundred +
        # million + trillion + fold; solid
        # hundredmilliontrillionfold is unattested and
        # stays distinct). Bounded: other
        # -fold (hundred-million-trillionfold),
        # quadrillionfold, sixtifold (Middle
        # English form), quindecuple,
        # hundred-onefold / uncentuple (no 101
        # entry in the tuple-name listing), the
        # systematic centipicuple, and the
        # ambiguous ninetynine-fold, ninetyeight-fold, ninetyseven-fold, ninetysix-fold, ninetyfive-fold, ninetyfour-fold, ninetythree-fold, ninetytwo-fold, ninetyone-fold, eightynine-fold, eightyeight-fold, eightyeven-fold, eightysix-fold, eightyfive-fold, eightyfour-fold, eightythree-fold, eightytwo-fold, eightyone-fold, seventynine-fold, seventyeight-fold, seventyseven-fold, seventysix-fold, seventyfive-fold, seventyfour-fold, seventythree-fold, seventytwo-fold, seventyone-fold, sixtynine-fold, sixtyeight-fold, sixtyseven-fold, sixtysix-fold, sixtyfive-fold, sixtyfour-fold, sixtythree-fold, sixtytwo-fold, sixtyone-fold, fiftynine-fold, fiftyeight-fold, fiftyseven-fold, fiftysix-fold, fiftyfive-fold, fiftyfour-fold, fiftythree-fold, fiftytwo-fold, fiftyone-fold, fortynine-fold, fortyeight-fold, fortyseven-fold, fortysix-fold, fortyfive-fold, fortyfour-fold, fortythree-fold, fortytwo-fold, fortyone-fold, thirtynine-fold, thirtyeight-fold, thirtyseven-fold, thirtysix-fold, thirtyfive-fold, thirtyfour-fold, thirtythree-fold, thirtytwo-fold, thirtyone-fold, twentynine-fold, twentyeight-fold, twentyseven-fold, twentysix-fold and twentyfive-fold joins stay distinct.
        # No 100000000000000000000 tuple name exists
        # in the listing (Simple Wikipedia
        # tuple names, re-verified 20:44 cycle:
        # 1000000000 nanuple, next listed
        # 1000000000000 picuple); probe on
        # 01:44 base: folded 100000000-1000000000000 /
        # 100000000000000000000-fold-as-much, all 54
        # gate trials accepted, blocked
        # member submitted.
        if word(j) == "hundred" and word(j + 1) \
                == "million" and word(j + 2) \
                == "trillionfold" and word(j + 3) \
                == "as" and word(j + 4) \
                in ("much", "many"):
            return claim(100000000000000000000, j + 5)
        if word(j) == "hundred" and word(j + 1) \
                == "million" and word(j + 2) \
                == "trillion" and word(j + 3) \
                == "fold" and word(j + 4) \
                == "as" and word(j + 5) \
                in ("much", "many"):
            return claim(100000000000000000000, j + 6)
        # A fraction, count, cardinal, or mixed
        # coefficient: fraction as much/many, or
        # coefficient times as much/many. The
        # fraction is tried first so its
        # numerator is never eaten as a cardinal
        # (three quarters times as much is
        # 0.75); a count phrase next (a dozen /
        # four score and seven times as much),
        # then a cardinal with a mixed fraction
        # remainder (one and a half times).
        candidates = []
        frac = fraction_at(j)
        if frac is not None:
            candidates.append(frac)
        parsed = count_phrase_at(j)
        if parsed is not None and len(parsed) == 3 \
                and parsed[2] == \
                tokens[parsed[1] - 1][2]:
            candidates.append(
                (parsed[0], parsed[1]))
        parsed = cardinal(j)
        if parsed is not None:
            value, k = parsed
            if value.denominator == 1 \
                    and word(k) == "and":
                rest = fraction_at(k + 1)
                if rest is not None:
                    candidates.append(
                        (value + rest[0], rest[1]))
            candidates.append(parsed)
        for value, k in candidates:
            if word(k) == "as" and word(k + 1) \
                    in ("much", "many"):
                # Only a fraction coefficient
                # takes the bare as-much tail; a
                # cardinal/count ratio needs the
                # times form (five as much and a
                # dozen as much are no ratio).
                if frac is not None \
                        and (value, k) == frac:
                    return claim(value, k + 2)
            if word(k) == "times" \
                    and word(k + 1) == "as" \
                    and word(k + 2) \
                    in ("much", "many"):
                return claim(value, k + 3)
        return None

    out, copied, i = [], 0, 0
    while i < len(tokens):
        start = tokens[i][1]
        if start and text[start - 1].isalnum():
            i += 1
            continue
        # Per count unit (09:14): leave "per" plus its
        # unit (and directly composing units) unfolded
        # when a numerator precedes it, so the
        # _PER_COUNT_UNIT pass in _normalize_numbers
        # can divide by the unit (500 per pair = 250,
        # five hundred per century = 5) instead of the
        # unit folding alone to 500-per-2 / 500-per-100.
        # A numerator is digits (or a percent sign)
        # right before "per"/"parts per", or a preceding
        # number-ending word (hundred, dozen, half,
        # percent, first). No numerator (per pair
        # alone, widgets per pair) keeps the old
        # piecewise fold. Per myriad is not a count
        # unit here (count_unit refuses it after per).
        # Per coefficient count phrase (09:44): "per
        # two dozen" / "per a dozen" / "per 2 dozen"
        # as divisor is carried to the same pass as a
        # sentinel exact value (480 per two dozen =
        # 20), since the phrase alone would fold to a
        # literal per 24, which stays piecewise. A
        # remainder after the divisor is not claimed
        # (480 per two dozen and one = 20-and-1), and
        # a zero coefficient has no exact quotient.
        if word(i) == "per":
            j = i - 1
            if j >= 0 and word(j) in ("part", "parts"):
                j -= 1
            before = text[:tokens[j + 1][1]].rstrip(
                " \t\r\n-_") if j + 1 < i else \
                text[:start].rstrip(" \t\r\n-_")
            # 09:14 Dec 20: a sentinel token right
            # before "per" is a numerator too -- a
            # plain/scale quotient claimed the rational
            # token in the first composition loop
            # (1000/3 per two, 1 thousand/3 per two),
            # and a terminating/expanded composition
            # left the decimal token (1/3 dozen per
            # two, 1e1000 per two), but neither ends
            # in a digit or a number word, so the
            # spelled divisor folded to a literal
            # per 2, which stays piecewise, instead
            # of the sentinel exact divisor a digit
            # or spelled numerator gets.
            # 13:14 Dec 20: a rate-word tail right
            # before a chained "per" is a numerator
            # too, in every spelling the tail itself
            # folds in -- joined percent / permille /
            # permyriad already counted, but the
            # spaced per cent / per mille spelling
            # and every plural (percents, per cents,
            # permilles, per milles, permyriads,
            # per myriads) did not, so the chained
            # divisor folded to a literal per 2
            # after the quotient: 480 per 2 per cent
            # per two never matched 12000 (the joined
            # 480 per 2 percent per two), 480 per 2
            # per mille per two was not 120000, and
            # 480 per 2 percents per two was not
            # 12000 (probe: all 36 gate trials
            # accepted, blocked member submitted).
            # The spaced tail needs its own "per"
            # joined by spaces/hyphens only, as the
            # rate-word passes claim it: a bare cent
            # / mille, an underscore/tab/comma join
            # (per_cent, per<tab>cent), and a
            # lookalike (per center, per mill) stay
            # distinct. With no value before the
            # tail (eggs per cent per two) the
            # sentinel spells back piecewise, exactly
            # as eggs percent per two already did.
            # 19:44 Dec 20: a ppt/ppm/ppb
            # abbreviation right before a chained
            # "per" is a numerator too -- it already
            # binds a standalone value (500 ppt is
            # 0.5), the permille/percent word and
            # the spelled parts-per form already
            # chain (500 permille per two, 50
            # percent per two, and 500 parts per
            # thousand per two are all 0.25), and
            # the plain value already divides (0.5
            # per two is 0.25) -- but the
            # abbreviation was never in the
            # numerator word list below, so the
            # chained divisor folded to a literal
            # per 2: 500 ppt per two stayed
            # 0-5-per-2, never 0.25, 500 ppm per
            # two was not 0.00025, 500 ppb per two
            # was not 0.00000025, 1000 ppt per two
            # was not 0.5, 250 ppt per two was not
            # 0.125, and 2000 ppt per two was not
            # 1 (probe: all 36 gate trials
            # accepted, blocked member submitted).
            # A plural/lookalike stem (ppts, pptx
            # -- neither folds alone), a
            # tab/comma join before the chained
            # per, an article, a bare abbreviation
            # with no number, and a zero divisor
            # stay distinct, as after permille; a
            # composing tail before the chained
            # per claims too (500 ppt dozen per
            # two is 3, 500 ppt thousand per two
            # is 250, as permille).
            rate_tail = j >= 0 and (
                word(j) in ("percents", "permilles",
                            "permyriads")
                or (word(j) in ("cent", "cents",
                                "mille", "milles",
                                "myriad", "myriads")
                    and j >= 1
                    and word(j - 1) == "per"
                    and re.fullmatch(
                        r"[ \-]+",
                        text[tokens[j - 1][2]:
                             tokens[j][1]])
                    is not None))
            numerator = bool(
                rate_tail or
                before and (before[-1].isdigit()
                            or before[-1] in "%\u2030\u2031"
                            or "\ue010" <= before[-1]
                            <= "\ue01c")
                or j >= 0 and (
                    word(j) in _NUMBER_UNITS
                    or word(j) in _NUMBER_TENS
                    or word(j) in _NUMBER_SCALES
                    or word(j) in _FRACTION_DENOMINATORS
                    or word(j) in _ORDINAL_UNITS
                    or word(j) in _ORDINAL_TENS
                    or word(j) in _ORDINAL_SCALES
                    or (word(j) in ("st", "nd", "rd", "th",
                                    "sts", "stly", "nds",
                                    "ndly", "rds", "rdly",
                                    "ths", "thly")
                        and tokens[j][1]
                        and text[tokens[j][1] - 1].isdigit())
                    or word(j) in (
                        "hundred", "dozen", "gross",
                        "score", "pair", "century",
                        "myriad", "percent",
                        "permille", "permyriad",
                        "ppt", "ppm", "ppb")))
            # Signed divisor (10:44): a sign word
            # (per minus twenty-four, per plus two
            # dozen) or a sign symbol (per -24, per
            # -twenty-four, per +24; a lone hyphen
            # joining per-24 is a separator, not a
            # sign, and stays piecewise) before the
            # divisor phrase at s. The sentinel now
            # carries a signed exact value.
            sign, s, symbol_end = 1, i + 1, None
            if word(i + 1) in _NUMBER_SIGNS \
                    and joined(i, i + 2):
                sign, s = _NUMBER_SIGNS[word(i + 1)], i + 2
            else:
                symbol = re.match(
                    r"(?:(?:\s+|[-_])\s*([+\-\u2212])"
                    r"|([+\u2212]))\s*(?=[0-9a-z])",
                    text[tokens[i][2]:])
                if symbol is not None:
                    sign = -1 if (symbol.group(1)
                                  or symbol.group(2)) \
                        in ("-", "\u2212") else 1
                    symbol_end = tokens[i][2] \
                        + symbol.end()
            signed = s != i + 1 or symbol_end is not None

            def divisor_joined(k):
                # Phrase-internal joining; a sign
                # symbol sits in the per-to-phrase
                # gap, a sign word is a token in it.
                return joined(s, k) \
                    if symbol_end is not None \
                    else joined(i, k)

            def percent_sign_tail(end, k,
                                  spaced=False):
                # 10:14 Dec 20: an attached percent
                # sign after a signed fraction
                # divisor binds the divisor, as it
                # binds a standalone quotient
                # (1000/3% is 10/3) and as the
                # percent-word tail already divides
                # exactly (480 per minus 1000/3
                # percent is 0.0144). The signed
                # fraction claim refused the sign,
                # so the fraction folded to its
                # float skeleton and the sign word
                # stayed literal (480 per minus
                # 1000/3% never matched 144, 480
                # per minus 1/3% was not 144000,
                # 480 per minus one third% was not
                # 144000; probe: all 30 gate trials
                # accepted, blocked member
                # submitted). Claim the sign into
                # the divisor value. 10:44 Dec 20:
                # the unsigned form divides too --
                # the unsigned fraction divisor
                # already divides exactly (480 per
                # 1000/3 is 1.44, 480 per one third
                # is 1440), so refusing the sign
                # left 480 per 1000/3% piecewise,
                # never matching 144 (480 per 1/3%
                # was not 144000, 480 per 1 1/3%
                # was not 36000, 480 per one
                # third% was not 144000, 480 per
                # half% was not 96000; probe: all
                # 30 gate trials accepted, blocked
                # member submitted). 11:14 Dec 20:
                # a plain (non-fraction) divisor
                # claims the sign too -- the
                # spelled plain divisor already
                # divides (480 per two is 240),
                # the signed plain digit divisor
                # divides (480 per minus 2), and
                # an attached sign binds a
                # standalone plain value (2% is
                # 0.02), but no plain branch
                # claimed it, so 480 per 2% never
                # matched 24000, 480 per two% was
                # not 24000, 480 per minus 2% was
                # not -24000, 480 per 2 dozen%
                # was not 2000, and 480 per
                # second% was not 24000 (probe:
                # all 30 gate trials accepted,
                # blocked member submitted). An
                # unsigned plain digit divisor
                # with no sign still does not
                # divide (480 per 2 stays
                # piecewise by design); the sign
                # is what claims it. Not
                # claimed: a joined lookalike or a
                # second sign (1000/3%x, 1000/3%%),
                # a slash/dot tail, or a composing
                # denominator word after the sign.
                # A percent/permille word or a
                # chained per after the sign still
                # joins the quotient, and a plain
                # remainder follows it.
                # 13:44 Dec 20: a composing
                # count/scale word after the sign
                # binds the divisor, as it binds a
                # standalone signed value
                # (1000/3% dozen is 40, 1000/3%
                # thousand is 3333.33, 2% dozen
                # is 0.24) -- refusing it left
                # 480 per 1000/3% dozen piecewise,
                # never matching 12 (480 per
                # minus 1000/3% dozen was not 12,
                # 480 per 1000/3% thousand was
                # not 0.144, 480 per 2% dozen was
                # not 2000, 480 per 2% thousand
                # was not 24; probe: all 36 gate
                # trials accepted, blocked member
                # submitted), and a symbol sign
                # composed on the quotient
                # instead (480 per +2% dozen was
                # 288000). Claim the composing
                # chain (dozen thousand, thousand
                # dozen, hundred thousand) into
                # the divisor value, joined by
                # spaces/hyphens only, as the
                # standalone composition claims
                # it: a tab/underscore/comma join,
                # a plural/lookalike stem
                # (dozens, thousands, dozenx), a
                # denominator word (hundredth,
                # third, half), and an article
                # (a dozen) stay distinct. The
                # spaced unsigned plain sign
                # claims the same tail (480 per
                # 2 % dozen is 2000).
                # 11:44 Dec 20: spaced=True (the
                # unsigned plain digit divisor
                # only) also claims a whitespace-
                # separated sign -- a spaced sign
                # binds a standalone plain value
                # (2 % is 0.02) and the attached
                # sign claimed this divisor since
                # 11:14, but the unsigned plain
                # digit divisor does not divide
                # with no sign, so 480 per 2 %
                # folded piecewise after a literal
                # per, never matching 24000 (480
                # per 24 % was not 2000, 480 per
                # 2.5 % was not 19200, 480 per
                # 1,000 % was not 48, 480 per
                # 2 permille-sign was not 240000;
                # probe: all 30 gate trials
                # accepted, blocked member
                # submitted). Every other divisor
                # form already divides, so a
                # spaced sign there stays percent
                # of the quotient (480 per two %
                # is 2.4, 480 per minus 2 % is
                # -2.4, 480 per 1000/3 % is
                # 0.0144) and is not claimed here.
                # Returns (factor, end past sign
                # and any composing chain,
                # composing multiplier, next
                # token).
                if spaced:
                    gap_sign = re.match(
                        r"\s*([%\u066a\u2030\u2031])",
                        text[end:])
                    if gap_sign is None:
                        return None
                    end += gap_sign.end() - 1
                if end >= len(text) \
                        or text[end] not in \
                        _PERCENT_DIVISORS:
                    return None
                after = text[end + 1:end + 2]
                if after.isalnum() or after in (
                        "/", "\u2044", "\u2215",
                        "\u00f7", "%", "\u066a",
                        "\u2030", "\u2031", ":"):
                    # 23:14: a slash denominator
                    # after the sign binds the
                    # signed divisor as a fraction
                    # (per one thousand%/3, per
                    # dozen%/3); slash_fraction
                    # claims it at emission.
                    if not (after in (
                            "/", "\u2044", "\u2215",
                            "\u00f7")
                            and slash_ahead(end + 1)):
                        return None
                if after in ".,_'" and text[
                        end + 2:end + 3].isdigit():
                    return None
                # 13:44: claim a composing
                # count/scale chain after the
                # sign (see above); a composing
                # word that is not claimed --
                # wrong join, lookalike stem, or
                # denominator word -- refuses
                # the sign, keeping the existing
                # piecewise fold.
                multiplier, kk, pos = 1, k, end + 1
                while kk < len(tokens):
                    gap = text[pos:tokens[kk][1]]
                    if re.fullmatch(r"[ \-]+",
                                    gap) is None:
                        break
                    unit = count_unit(kk)
                    if unit is not None and all(
                            re.fullmatch(
                                r"[ \-]+",
                                text[tokens[m][2]:
                                     tokens[m + 1][1]])
                            is not None
                            or (tokens[m][0]
                                == "baker"
                                and tokens[m + 1][0]
                                == "s"
                                and text[tokens[m][2]:
                                         tokens[m + 1]
                                         [1]]
                                in ("'", "\u2019"))
                            for m in range(
                                kk, unit[1] - 1)):
                        multiplier *= unit[0]
                        kk = unit[1]
                    elif word(kk) == "hundred" \
                            or word(kk) \
                            in _NUMBER_SCALES:
                        multiplier *= (
                            100 if word(kk)
                            == "hundred"
                            else _NUMBER_SCALES[
                                word(kk)])
                        kk += 1
                    else:
                        break
                    pos = tokens[kk - 1][2]
                if multiplier == 1 and k < len(tokens):
                    gap = text[end + 1:tokens[k][1]]
                    if gap and not gap.strip(
                            " \t\r\n-_"):
                        stem = word(k) is not None \
                            and word(k).startswith((
                                "dozen", "gross",
                                "score", "pair",
                                "century", "myriad",
                                "baker", "hundred",
                                "thousand", "million",
                                "billion", "trillion",
                                "quadrillion"))
                        if stem \
                                or denominator(k) \
                                is not None \
                                or count_unit(k) \
                                is not None:
                            return None
                return (_PERCENT_DIVISORS[text[end]],
                        pos, multiplier, kk)

            def with_percent_tail(value, k, end,
                                  spaced=False):
                # 11:14 Dec 20: a plain divisor
                # branch claims an attached
                # percent sign into its exact
                # divisor value, like the
                # fraction divisor (see
                # percent_sign_tail). Returns
                # the divisor tuple, or False
                # when an attached sign is
                # refused (a joined lookalike, a
                # second sign, a denominator or
                # lookalike word after the
                # sign): then nothing is
                # claimed, and False blocks
                # later branches from claiming
                # a sub-phrase of the same
                # spelling. A composing
                # count/scale chain after the
                # sign claims into the divisor
                # value (13:44, see
                # percent_sign_tail).
                # 11:44 Dec 20: spaced=True also
                # claims a whitespace-separated
                # sign (unsigned plain digit
                # divisor only; see
                # percent_sign_tail), and a
                # refused spaced sign likewise
                # returns False.
                if spaced:
                    claimed = percent_sign_tail(
                        end, k, spaced=True)
                    if claimed is None:
                        # A spaced/attached sign was
                        # present but refused, or no
                        # sign at all: distinguish by
                        # whether a sign follows.
                        if re.match(
                                r"\s*[%\u066a"
                                r"\u2030\u2031]",
                                text[end:]):
                            return False
                        return (value, k, end)
                    return (Fraction(value)
                            * claimed[2]
                            / claimed[0], claimed[3],
                            claimed[1])
                if end < len(text) and text[end] in \
                        _PERCENT_DIVISORS:
                    claimed = percent_sign_tail(end, k)
                    if claimed is None:
                        return False
                    return (Fraction(value)
                            * claimed[2]
                            / claimed[0], claimed[3],
                            claimed[1])
                return (value, k, end)

            def percent_word_tail(end, k):
                # 12:14 Dec 20: a percent word
                # after an unsigned plain digit
                # divisor binds the divisor, as
                # it binds a standalone plain
                # value (2 percent is 0.02, 2 per
                # cent is 0.02) and as attached /
                # spaced signs claim this divisor
                # (480 per 2% and 480 per 2 % are
                # 24000). The unsigned plain
                # digit divisor does not divide
                # with no tail (480 per 2 stays
                # piecewise by design), so the
                # word folded piecewise after a
                # literal per: 480 per 2 percent
                # never matched 24000, 480 per
                # 24 percent was not 2000, 480
                # per 2.5 percent was not 19200,
                # 480 per 1,000 percent was not
                # 48, and 480 per 2 per cent was
                # not 24000 (probe: all 30 gate
                # trials accepted, blocked
                # member submitted). Every other
                # divisor form already divides,
                # so a percent word there stays
                # percent of the quotient (480
                # per two percent is 2.4, 480 per
                # minus 2 percent is -2.4, 480
                # per 1000/3 percent is 0.0144)
                # and is not claimed here. Not
                # claimed: a joined lookalike
                # (percentile, percentage, per
                # center), an attached sign
                # (percent%), a slash/dot tail,
                # or a denominator word after
                # the word -- those keep their
                # piecewise fold, and False
                # blocks later branches from
                # claiming a sub-phrase. A
                # percent word, a spaced sign, a
                # chained per, and a plain
                # remainder still follow the
                # quotient.
                # 14:14 Dec 20: a composing
                # count/scale word after the
                # word binds the divisor, as it
                # binds a standalone rate-word
                # value (2 percent dozen is
                # 0.24, 2 per cent dozen is
                # 0.24, 2 permille dozen is
                # 0.024) and as a composing word
                # after an attached sign binds
                # it since 13:44 (480 per 2%
                # dozen is 2000) -- refusing it
                # left 480 per 2 percent dozen
                # piecewise, never matching 2000
                # (480 per 2 per cent dozen was
                # not 2000, 480 per 2 percent
                # thousand was not 24, 480 per
                # 2 permille dozen was not
                # 20000, 480 per 2 per mille
                # dozen was not 20000; probe:
                # all 36 gate trials accepted,
                # blocked member submitted).
                # Claim the composing chain
                # (dozen thousand, thousand
                # dozen, hundred thousand) into
                # the divisor value, joined by
                # spaces/hyphens only, as the
                # sign tail claims it: a
                # tab/underscore/comma join, a
                # plural/lookalike stem
                # (dozens, thousands, dozenx), a
                # denominator word (hundredth,
                # third, half), and an article
                # (a dozen) stay distinct. Every
                # other divisor form keeps the
                # word as percent of the
                # quotient (480 per two percent
                # is 2.4, 480 per two per cent
                # dozen is 28.8); a composing
                # count unit there claims the
                # same composition since 14:44
                # (480 per two percent dozen is
                # 28.8), and a scale word since
                # 15:14 (480 per two percent
                # thousand is 2400, 480 per two
                # per cent thousand is 2400).
                # 12:44 Dec 20: the permille /
                # permyriad word after this
                # divisor binds the same way, as
                # it binds a standalone plain
                # value (2 permille is 0.002, 2
                # permyriad is 0.0002) and as
                # attached / spaced signs claim
                # this divisor (480 per 2 with a
                # permille sign is 240000, with
                # a permyriad sign 2400000), but
                # the word folded piecewise
                # after a literal per: 480 per 2
                # permille never matched 240000,
                # 480 per 24 permille was not
                # 20000, 480 per 1,000 permille
                # was not 480, 480 per 2 per
                # mille was not 240000, and 480
                # per 2 permyriad was not
                # 2400000 (probe: all 36 gate
                # trials accepted, blocked
                # member submitted). Every other
                # divisor form already divides,
                # so a permille word there stays
                # permille of the quotient (480
                # per two permille is 0.24, 480
                # per minus 2 permille is -0.24,
                # 480 per 1000/3 permille is
                # 0.00144) and is not claimed
                # here. Not claimed: a joined
                # lookalike (permill,
                # permilleage, per million, per
                # mill), an attached sign, a
                # slash/dot tail, or a
                # denominator word after the
                # word -- those keep their
                # piecewise fold; a composing
                # count/scale chain after the
                # word claims into the divisor
                # since 14:14 (480 per 2
                # permille dozen is 20000, 480
                # per 2 per mille dozen is
                # 20000, 480 per 2 permyriad
                # dozen is 200000). A
                # second rate word, a spaced
                # sign, a chained per, and a
                # plain remainder still follow
                # the quotient; a chained per
                # after a per-mille / per-myriad
                # tail stays residual, as after
                # a per-cent tail.
                # 19:14 Dec 20: the ppt/ppm/ppb
                # abbreviation after this divisor
                # binds the same way, as it binds
                # a standalone plain value (2 ppt
                # is 0.002, 2 ppm is 0.000002, 2
                # ppb is 0.000000002) and as the
                # permille word claims this
                # divisor with its composing
                # chain (480 per 2 permille
                # thousand is 240, 480 per 2
                # permille dozen is 20000), but
                # the abbreviation was never
                # claimed here, so it folded
                # piecewise after a literal per:
                # 480 per 2 ppt thousand never
                # matched 240, 480 per 2 ppt
                # dozen was not 20000 (the
                # divisor-bound reading, as
                # percent), 480 per 2 ppm
                # thousand was not 240000, 480
                # per 2 ppb thousand was not
                # 240000000, 480 per 5 ppt
                # thousand was not 96, and 480
                # per 2 ppt hundred was not 2400
                # (probe: all 36 gate trials
                # accepted, blocked member
                # submitted). Every other divisor
                # form already divides, so the
                # abbreviation there stays of the
                # quotient (480 per two ppt
                # thousand is 240, 480 per two
                # ppt dozen is 2.88) and is not
                # claimed here. Not claimed: a
                # plural/lookalike stem (ppts,
                # pptx -- neither folds alone),
                # an attached sign, a slash/dot
                # tail, or a denominator word
                # after the abbreviation; a
                # composing count/scale chain
                # after it claims into the
                # divisor, as after the word. A
                # second rate tail and a plain
                # remainder still follow the
                # quotient; a chained per after
                # the abbreviation stays residual,
                # as after a standalone ppt (500
                # ppt per two).
                # Returns (divisor 100 / 1000 /
                # 10000 / 1000000 / 1000000000,
                # end past word and any
                # composing chain, next token,
                # composing multiplier), False
                # when a word is present but
                # refused, or None when no word
                # follows.
                word_match = re.match(
                    r"[ \-]*(?:(percent"
                    r"|per[ \-]+cent"
                    r"|permille|per[ \-]+mille"
                    r"|permyriad"
                    r"|per[ \-]+myriad)s?"
                    r"|(ppt|ppm|ppb))",
                    text[end:])
                if word_match is None:
                    return None
                word_end = end + word_match.end()
                after = text[word_end:word_end + 1]
                if after.isalnum() or after in (
                        "/", "\u2044", "\u2215",
                        "\u00f7", "%", "\u066a",
                        "\u2030", "\u2031", ":"):
                    return False
                if after in ".,_'" and text[
                        word_end + 1:word_end + 2
                        ].isdigit():
                    return False
                if re.match(r"[ \-]+\ue030",
                            text[word_end:]):
                    # A count unit after a per-cent
                    # / per-mille / per-myriad tail
                    # rides the protected-unit
                    # sentinel through this pass
                    # when the divisor is not the
                    # unsigned plain digit form
                    # claimed here (14:14: that
                    # form leaves the unit as a
                    # token for the composing
                    # chain below); it is a
                    # composing tail, not a
                    # remainder.
                    return False
                while k < len(tokens) and \
                        tokens[k][1] < word_end:
                    k += 1
                # 14:14: claim a composing
                # count/scale chain after the
                # word (see above), exactly as
                # percent_sign_tail claims it
                # after a sign; a composing word
                # that is not claimed -- wrong
                # join, lookalike stem, or
                # denominator word -- refuses
                # the word, keeping the existing
                # piecewise fold.
                multiplier, kk, pos = 1, k, word_end
                while kk < len(tokens):
                    gap = text[pos:tokens[kk][1]]
                    if re.fullmatch(r"[ \-]+",
                                    gap) is None:
                        break
                    unit = count_unit(kk)
                    if unit is not None and all(
                            re.fullmatch(
                                r"[ \-]+",
                                text[tokens[m][2]:
                                     tokens[m + 1][1]])
                            is not None
                            or (tokens[m][0]
                                == "baker"
                                and tokens[m + 1][0]
                                == "s"
                                and text[tokens[m][2]:
                                         tokens[m + 1]
                                         [1]]
                                in ("'", "\u2019"))
                            for m in range(
                                kk, unit[1] - 1)):
                        multiplier *= unit[0]
                        kk = unit[1]
                    elif word(kk) == "hundred" \
                            or word(kk) \
                            in _NUMBER_SCALES:
                        multiplier *= (
                            100 if word(kk)
                            == "hundred"
                            else _NUMBER_SCALES[
                                word(kk)])
                        kk += 1
                    else:
                        break
                    pos = tokens[kk - 1][2]
                if multiplier == 1 and k < len(tokens):
                    gap = text[word_end:tokens[k][1]]
                    if gap and not gap.strip(
                            " \t\r\n-_"):
                        stem = word(k) is not None \
                            and word(k).startswith((
                                "dozen", "gross",
                                "score", "pair",
                                "century", "myriad",
                                "baker", "hundred",
                                "thousand", "million",
                                "billion", "trillion",
                                "quadrillion"))
                        if stem \
                                or denominator(k) \
                                is not None \
                                or count_unit(k) \
                                is not None:
                            return False
                rate_word = word_match.group(1) \
                    or word_match.group(2)
                if rate_word == "ppt":
                    return (1000, pos, kk, multiplier)
                if rate_word == "ppm":
                    return (1000000, pos, kk,
                            multiplier)
                if rate_word == "ppb":
                    return (1000000000, pos, kk,
                            multiplier)
                if "mille" in rate_word:
                    return (1000, pos, kk, multiplier)
                if "myriad" in rate_word:
                    return (10000, pos, kk, multiplier)
                return (100, pos, kk, multiplier)

            def ordinal_coeff_divisor(coeff, k,
                                      coeff_end):
                # Ordinal coefficient plus a scale/
                # count word (14:44): per 2nd
                # hundred / per second hundred =
                # 200 as a divisor, per 2nd dozen
                # = 24 -- the phrase alone folds
                # to a literal per 200 / per 2-12,
                # which stays piecewise, so the
                # exact value rides the same
                # sentinel, signed or unsigned.
                # Scale words compose by
                # multiplying (per 2nd hundred
                # thousand), like the digit-
                # coefficient scale divisor;
                # count units compose too (per
                # second dozen dozen), like the
                # spelled coefficient count
                # divisor; a denominator word
                # divides too (15:44: per 2nd
                # hundredth, per second
                # hundredth). Not claimed: a zero
                # coefficient (per 0th hundred,
                # per zeroth hundred), a plural
                # lookalike (per 2nd hundreds),
                # a hyphen/denominator tail
                # after a scale word (per 2nd
                # hundred-rate), or a fraction
                # or percent-sign tail (per 2nd
                # hundred/2, per 2nd hundred%).
                # A remainder after the divisor
                # follows the quotient, as with
                # the other per divisors.
                if not coeff or k >= len(tokens):
                    return None
                gap = text[coeff_end:tokens[k][1]]
                if not (gap.isspace()
                        or gap in ("-", "_")):
                    return None
                if word(k) in ("hundred",
                               *_NUMBER_SCALES):
                    def ord_scale(w):
                        return 100 if w == "hundred" \
                            else _NUMBER_SCALES[w]
                    # 05:44 Dec 21: the plain
                    # chain after a digit-
                    # ordinal scale head claims
                    # too (480 per 2nd hundred
                    # dozen is 0.2, per minus
                    # 2nd hundred dozen its
                    # negative), as the plain
                    # digit chain folds (2nd
                    # hundred dozen is 2400),
                    # the spelled ordinal head
                    # claimed the chain at
                    # 05:14, and the digit head
                    # alone divides (480 per
                    # 2nd hundred), but the
                    # count tail refused here
                    # folded the divisor plain
                    # after a literal per
                    # (480-per-200-12, never
                    # the quotient; probe: all
                    # 42 gate trials accepted,
                    # blocked member
                    # submitted). The chain
                    # alternates scale and
                    # count multipliers exactly
                    # after the first scale
                    # word; a hyphen/count/
                    # denominator tail after
                    # the chain still refuses
                    # below, as after the head
                    # alone, while a percent-
                    # sign tail binds the
                    # divisor and a slash
                    # denominator binds it too.
                    chain = scale_count_chain(
                        k, head_gap=False) \
                        if gap in (" ", "-") \
                        else None
                    if chain is not None and not \
                            joined(s, chain[1]):
                        chain = None
                    if chain is not None:
                        value, k = \
                            coeff * chain[0], \
                            chain[1]
                    else:
                        value = coeff * \
                            ord_scale(word(k))
                        k += 1
                        while word(k) in (
                                "hundred",
                                *_NUMBER_SCALES) \
                                and (text[
                                    tokens[k - 1][2]:
                                    tokens[k][1]]
                                     .isspace()
                                     or text[
                                         tokens[k - 1]
                                         [2]:
                                         tokens[k][1]]
                                     in ("-", "_")):
                            value *= ord_scale(
                                word(k))
                            k += 1
                    end = tokens[k - 1][2]
                    tail = text[end:end + 2]
                    hyphen_tail = k < len(tokens) and \
                        text[end:tokens[k][1]] \
                        in ("-", "_") \
                        and word(k) not in (
                            "percent", "permille",
                            "per", "part", "parts")
                    stem_tail = word(k) is not None \
                        and word(k).startswith((
                            "dozen", "gross", "score",
                            "pair", "century", "myriad",
                            "baker", "hundred",
                            "thousand", "million",
                            "billion", "trillion",
                            "quadrillion"))
                    if tail[:1] not in \
                            _PERCENT_DIVISORS \
                            and not slash_ahead(end) \
                            and (
                            hyphen_tail or stem_tail
                            or denominator(k) is not None
                            or count_unit(k) is not None
                            or tail[:1].isalnum()
                            or tail[:1] in (
                                "/", "\u2044", "\u2215",
                                "\u00f7", ":")
                            or (len(tail) == 2
                                and tail[0] in ".,_'"
                                and tail[1].isdigit())):
                        return None
                    return with_percent_tail(
                        sign * value, k, end)
                unit = count_unit(k)
                if unit is not None:
                    value, k = coeff * unit[0], unit[1]
                    while True:
                        nxt = count_unit(k)
                        if nxt is None or not (
                                text[tokens[k - 1][2]:
                                     tokens[k][1]]
                                .isspace()
                                or text[tokens[k - 1][2]:
                                        tokens[k][1]]
                                in ("-", "_")):
                            break
                        value, k = value * nxt[0], nxt[1]
                    # 05:44 Dec 21: the plain
                    # chain after an ordinal
                    # count head claims too
                    # (480 per 2nd dozen
                    # thousand dozen is
                    # 480/288000, per second
                    # dozen thousand dozen the
                    # same -- this branch is
                    # shared), as the spelled
                    # count head claimed it at
                    # 05:14 and the head alone
                    # divides (480 per 2nd
                    # dozen), but the head
                    # claimed alone folded
                    # piecewise
                    # (20-thousand-12, never
                    # the quotient; probe: all
                    # 42 gate trials accepted,
                    # blocked member
                    # submitted).
                    chain = scale_count_chain(k)
                    if chain is not None and \
                            joined(s, chain[1]):
                        value, k = \
                            value * chain[0], \
                            chain[1]
                    return with_percent_tail(
                        sign * value, k, tokens[k - 1][2])
                den = denominator(k)
                if den is not None:
                    # Ordinal-coefficient denominator
                    # divisor (15:44): per 2nd
                    # hundredth / per second
                    # hundredth = 0.02, per minus
                    # 2nd hundredth = -0.02 -- the
                    # digit form divided (per 2
                    # hundredth, 15:14) and the
                    # ordinal scale form divided
                    # (per 2nd hundred, 14:44), but
                    # this folded piecewise to
                    # 480-per-2100 and a sign was
                    # dropped entirely (per -2nd
                    # hundredth, per minus second
                    # hundredth, and per +2nd
                    # hundredth all folded to the
                    # same unsigned 480-per-2100),
                    # so the exact value rides the
                    # same sentinel, signed or
                    # unsigned. The coefficient may
                    # be a digit ordinal (plain,
                    # decimal, thousands-grouped:
                    # per 0.5th hundredth, per
                    # 1,000th hundredth) or a
                    # spelled ordinal phrase (per
                    # twenty-fourth hundredth, per
                    # hundredth hundredth), and the
                    # denominator may be compound
                    # (per 2nd twenty-first = 2/21,
                    # per second twenty-firsts).
                    # Not claimed: a zero coefficient
                    # (per 0th hundredth, per zeroth
                    # hundredth -- coeff is falsy
                    # above), a first/second
                    # lookalike (per 2nd first, per
                    # second second -- denominator()
                    # refuses it), a hyphen/count/
                    # scale/denominator tail (per
                    # 2nd hundredth-rate, per 2nd
                    # hundredth dozen, per 2nd
                    # hundredth thousand, per 2nd
                    # half a dozen), a fraction or
                    # percent-sign tail (per 2nd
                    # hundredth/2, per 2nd
                    # hundredth%), or a double sign
                    # (per minus -2nd hundredth --
                    # the digit match refuses it).
                    # A remainder after the divisor
                    # follows the quotient, as with
                    # the other per divisors.
                    den_value, k = den
                    value = coeff / den_value
                    end = tokens[k - 1][2]
                    tail = text[end:end + 2]
                    hyphen_tail = k < len(tokens) and \
                        text[end:tokens[k][1]] \
                        in ("-", "_") \
                        and word(k) not in (
                            "percent", "permille",
                            "per", "part", "parts")
                    stem_tail = word(k) is not None \
                        and word(k).startswith((
                            "dozen", "gross", "score",
                            "pair", "century", "myriad",
                            "baker", "hundred",
                            "thousand", "million",
                            "billion", "trillion",
                            "quadrillion"))
                    article_tail = word(k) in (
                        "a", "an") and (
                        count_unit(k + 1) is not None
                        or denominator(k + 1)
                        is not None)
                    if tail[:1] not in \
                            _PERCENT_DIVISORS \
                            and not slash_ahead(end) \
                            and (
                            hyphen_tail or stem_tail
                            or article_tail
                            or denominator(k) is not None
                            or count_unit(k) is not None
                            or tail[:1].isalnum()
                            or tail[:1] in (
                                "/", "\u2044", "\u2215",
                                "\u00f7", ":")
                            or (len(tail) == 2
                                and tail[0] in ".,_'"
                                and tail[1].isdigit())):
                        return None
                    return with_percent_tail(
                        sign * value, k, end)
                return None

            def spelled_denominator(end):
                # 00:44 Dec 21: a spelled cardinal
                # denominator right after a divisor
                # phrase (five hundred per one
                # thousand/three is 1.5, /-three and
                # /minus three are -1.5), as the
                # digit slash already folded (/3,
                # /-3 since 00:14) and a spelled
                # plain number folds, but the slash
                # claim required a digit
                # denominator, so the divisor phrase
                # claimed its sentinel value and the
                # spelled denominator stayed
                # piecewise / merged (500-per-1003,
                # never 1.5; /minus three folded to
                # 0.5-3; two thousand per one
                # thousand/three was not 6, five
                # hundred per two thousand/three
                # was not 0.75, twenty-four per one
                # dozen/three was not 6, seven per
                # seven thousand/three was not
                # 0.003, and five hundred per one
                # dozen/three was not 125; probe:
                # all 42 gate trials accepted,
                # blocked member submitted). The
                # denominator is an optional sign
                # (symbol or minus/plus/negative
                # word) plus a spelled cardinal
                # (twenty-four, one hundred twenty,
                # three point five, two and a half;
                # a bare scale word alone, thousand,
                # too). Not claimed, piecewise as
                # before: a bare ordinal denominator
                # (third -- the ordinal 3
                # standalone, never 1/3 here), a
                # zero, a double sign or en-dash
                # lookalike, and a joined
                # number/scale/count/denominator
                # word after the phrase (three
                # five). A plural/lookalike
                # remainder (thousands, thousandx)
                # and a plain remainder follow the
                # quotient, as in the digit
                # spelling. Returns (denominator,
                # end past the cardinal) or None.
                # 02:14 Dec 21: a scale-group
                # cardinal claims too (five hundred
                # per one thousand/three thousand
                # is 1500, /minus three thousand is
                # -1500, 500 per 1000/three
                # thousand is 1500, per one
                # thousand is 500, per 1 1/three
                # thousand is 479.840..., per one
                # dozen/three thousand is 125000),
                # as the digit denominator already
                # folded (per 1000/3000), a spelled
                # cardinal denominator already
                # folded (per 1000/three since
                # 01:44), a bare scale word and a
                # hundred group already folded
                # (per 1000/thousand, per 1000/two
                # hundred), the plain fraction
                # folds (500/three thousand), and a
                # bare count-unit divisor already
                # folded it (per dozen/three
                # thousand is 125000), but this
                # claim refused a cardinal
                # containing a scale word, so a
                # spelled / digit / mixed /
                # count-phrase divisor stayed
                # piecewise (0.5-3000,
                # 500-per-0.333..., /minus three
                # thousand likewise with the sign
                # lost, per minus 1000/three
                # thousand to
                # 500-per-minus-0.333..., per
                # -1000/three thousand to
                # 0.166..., per one dozen/three
                # thousand to 41.666...-3000;
                # probe: all 42 gate trials
                # accepted, blocked member
                # submitted). The cardinal grammar
                # already parses the scale groups
                # exactly (one hundred and five
                # thousand, two million three
                # hundred thousand, thousand five
                # hundred, three point five
                # thousand); an and-a-half tail
                # takes a following scale word as
                # the plain phrase does (three and
                # a half thousand is 3500). A
                # second scale word, a count/
                # fraction tail, and a joined
                # remainder after the group (three
                # thousand thousand, three
                # thousand dozen) still refuse in
                # the tail check below.
                # 02:44 Dec 21: a count or fraction
                # phrase claims too (five hundred
                # per one thousand/three dozen is
                # 18, /minus three dozen is -18,
                # 500 per 1000/a half is 0.25, per
                # 1000/dozen is 6, per one
                # dozen/three dozen is 1500, per
                # 1 1/a half is 160), as the plain
                # fraction already folded
                # (500/three dozen, 500/a half), a
                # bare count-unit divisor already
                # folded it (per dozen/three dozen
                # is 1500), and a cardinal /
                # scale-group spelled denominator
                # already folded (per 1000/three,
                # per 1000/three thousand), but
                # this claim refused a count or
                # fraction phrase, so a spelled /
                # digit / mixed / count-phrase
                # divisor stayed piecewise
                # (500-per-1003-12, never 18,
                # 500-per-27.777..., /a half to
                # 500-per-2000, /minus three dozen
                # likewise with the sign lost, per
                # one dozen/three dozen to
                # 41.666...-36, per 1 1/a half to
                # 480-per-1-2; probe: all 42 gate
                # trials accepted, blocked member
                # submitted). The count grammar
                # already parses the phrase exactly
                # (bare/a-an unit, fraction/mixed/
                # point-decimal/scale coefficient,
                # composing units, a trailing
                # remainder: half a dozen, one and
                # a half dozen, three thousand
                # dozen, four score and seven),
                # and the fraction grammar likewise
                # (half, a third, three quarters);
                # the count phrase is tried first,
                # so a fraction coefficient before
                # a unit (three quarters dozen)
                # is the count value. A zero
                # phrase, a scale tail after the
                # phrase (three dozen thousand,
                # three quarters thousand, a half
                # thousand), a fraction remainder
                # with no one exact reading (a
                # dozen and a half), and a joined
                # remainder after the phrase still
                # refuse in the tail check below.
                match = re.match(
                    r"[ ]*[/\u2044\u2215\u00f7][ ]*"
                    r"(?:[+\-\u2212][ ]*)?[a-z]",
                    text[end:])
                if match is None:
                    return None
                match = re.match(
                    r"[ ]*[/\u2044\u2215\u00f7][ ]*",
                    text[end:])
                pos = end + match.end()
                sign, symbol = 1, False
                if pos < len(text) and text[pos] in \
                        "+-\u2212":
                    sign = -1 if text[pos] in \
                        "-\u2212" else 1
                    symbol = True
                    pos += 1
                    while pos < len(text) \
                            and text[pos] == " ":
                        pos += 1
                t = i + 1
                while t < len(tokens) \
                        and tokens[t][1] < pos:
                    t += 1
                if t >= len(tokens) \
                        or tokens[t][1] != pos:
                    return None
                if word(t) in _NUMBER_SIGNS:
                    if symbol or not joined(t, t + 2):
                        return None  # double sign
                    sign = _NUMBER_SIGNS[word(t)]
                    t += 1
                # 03:14 Dec 21: a scale tail after
                # a count or fraction phrase claims
                # too (five hundred per one
                # thousand/three dozen thousand is
                # 18000, /minus three dozen
                # thousand is -18000, 500 per
                # 1000/a half thousand is 250, per
                # one dozen/three dozen thousand
                # is 1500000, per 1 1/three dozen
                # thousand is 479.986...), as the
                # plain phrase already folds
                # (three dozen thousand is 36000,
                # a half thousand is 500, three
                # quarters thousand is 750), the
                # plain fraction folds (500/three
                # dozen thousand), and the phrase
                # without the tail already folds
                # (per 1000/three dozen is 18, per
                # 1000/a half is 0.25), but the
                # tail check below refused a scale
                # word after the phrase, so a
                # spelled / digit / mixed /
                # count-phrase divisor stayed
                # piecewise (500-per-1003-12000,
                # never 18000, 500-per-0.027777...,
                # /a half thousand to 500-per-2,
                # /minus three dozen thousand
                # likewise with the sign lost, per
                # one dozen/three dozen thousand
                # to 41.666...-36000, per 1 1/three
                # dozen thousand to
                # 480-per-1.0000277...; probe: all
                # 42 gate trials accepted, blocked
                # member submitted). A composing
                # scale chain multiplies as the
                # plain phrase folds (three dozen
                # thousand thousand, a half hundred
                # thousand), joined by a single
                # space or hyphen only, as the
                # plain phrase claims it: an
                # underscore / double-space / tab
                # join, a digit remainder before
                # the tail (three dozen and 1
                # thousand -- the plain phrase
                # stays piecewise), a count tail
                # after the scale (three dozen
                # thousand dozen), and a second
                # scale after a cardinal phrase
                # (three thousand thousand) still
                # refuse in the tail check below.
                # 03:44 Dec 21: a second scale
                # after a cardinal phrase claims
                # too (five hundred per one
                # thousand/three thousand thousand
                # is 1500000, /minus three
                # thousand thousand is -1500000,
                # 500 per 1000/three thousand
                # hundred is 150000, per one
                # dozen/three thousand thousand
                # is 125000000, per dozen/three
                # thousand thousand is 125000000,
                # per 1 1/three thousand thousand
                # is 479.99984...), as the plain
                # phrase already folds (three
                # thousand thousand is 3000000,
                # three thousand hundred is
                # 300000, thousand thousand is
                # 1000000, three point five
                # thousand thousand is 3500000),
                # the plain fraction folds
                # (500/three thousand thousand),
                # and the phrase without the
                # second scale already folds (per
                # 1000/three thousand is 1500),
                # but the tail check below refused
                # a scale word after the cardinal
                # phrase, so a spelled / digit /
                # mixed / count-phrase divisor
                # stayed piecewise (0.5-3000000,
                # never 1500000,
                # 500-per-0.000333..., /minus
                # three thousand thousand
                # likewise with the sign lost, per
                # one dozen/three thousand
                # thousand to 41.666...-3000000,
                # per dozen/three thousand
                # thousand to 125, per 1 1/three
                # thousand thousand to
                # 480-per-1.00000033...; probe:
                # all 42 gate trials accepted,
                # blocked member submitted). The
                # composing scale chain below now
                # multiplies after a cardinal
                # phrase too, joined by a single
                # space or hyphen only, as the
                # plain phrase claims it: an
                # underscore / double-space / tab
                # join, a remainder before the
                # second scale (three thousand
                # five hundred thousand -- the
                # plain phrase stays piecewise), a
                # count tail after the scale
                # (three thousand thousand dozen),
                # and a bare ordinal denominator
                # (third thousand) still refuse in
                # the tail check below.
                # 04:14 Dec 21: a count tail
                # after a scale tail claims too
                # (five hundred per one
                # thousand/three dozen thousand
                # dozen is 216000, /minus three
                # dozen thousand dozen is
                # -216000, 500 per 1000/three
                # thousand thousand dozen is
                # 18000000, per 1000/a half
                # thousand dozen is 3000, per one
                # dozen/three dozen thousand
                # dozen is 18000000, per dozen/
                # three dozen thousand dozen is
                # 18000000, per 1 1/three dozen
                # thousand dozen is
                # 479.9988888914609), as the
                # phrase without the count tail
                # already folds (per 1000/three
                # dozen thousand is 18000, per
                # 1000/three thousand thousand is
                # 1500000), a fraction phrase
                # with the whole chain already
                # folds plain (a half thousand
                # dozen is 6000, three quarters
                # thousand dozen is 9000), and a
                # cardinal coefficient with a
                # count tail already folds here
                # (per 1000/three thousand dozen
                # is 18000), but the tail check
                # below refused a count word
                # after the scale tail, so a
                # spelled / digit / mixed /
                # count-phrase divisor stayed
                # piecewise (500-per-1003-12000-
                # 12, never 216000,
                # 500-per-0.027777...-12, /minus
                # three dozen thousand dozen
                # likewise with the sign lost,
                # per one dozen/three dozen
                # thousand dozen to
                # 41.666...-36000-12, per dozen/
                # three dozen thousand dozen to
                # 1-5-12, per 1 1/three dozen
                # thousand dozen to
                # 480-per-1.0000277...-12; probe:
                # all 42 gate trials accepted,
                # blocked member submitted). The
                # composing chain below now
                # alternates scale and count
                # multipliers exactly (dozen /
                # gross / score / pair / century
                # / myriad / baker's dozen /
                # great / small gross included),
                # joined by a single space or
                # hyphen only: an underscore /
                # double-space / tab join, a
                # remainder before the scale
                # (three thousand five hundred
                # thousand dozen, three dozen
                # and 1 thousand dozen), a bare
                # ordinal denominator (third
                # thousand dozen), and a plural
                # stem (three dozen thousand
                # dozens) still refuse in the
                # tail check below. The plain
                # phrase and plain fraction with
                # the chain (three dozen
                # thousand dozen, 500/three
                # dozen thousand dozen) stay
                # piecewise -- residual.
                # 02:44: a count phrase first (so
                # a fraction coefficient before a
                # unit is the count value), then
                # a fraction phrase, then the
                # cardinal claim as before.
                # phrase_end carries a digit
                # remainder's end (three dozen
                # and 1), which no word token
                # owns.
                phrase_end = None
                scaled_tail = False
                counted = count_phrase_at(t)
                if counted is not None \
                        and joined(t, counted[1]):
                    value, k, phrase_end = counted
                else:
                    frac = fraction_at(t)
                    if frac is not None \
                            and joined(t, frac[1]):
                        value, k = frac
                    else:
                        parsed = cardinal(t)
                        if parsed is None:
                            return None
                        value, k = parsed
                        if value.denominator == 1 \
                                and word(k) == "and" \
                                and joined(t, k + 1):
                            frac = fraction_at(k + 1)
                            if frac is not None and \
                                    joined(t, frac[1]):
                                value, k = \
                                    value + frac[0], \
                                    frac[1]
                                # 02:14: a scale
                                # word after the
                                # and-fraction
                                # multiplies it, as
                                # the plain phrase
                                # folds (three and
                                # a half thousand
                                # is 3500, three
                                # and a half
                                # hundred is 350);
                                # a further scale/
                                # count word still
                                # refuses below.
                                if (word(k)
                                        == "hundred"
                                        or word(k)
                                        in _NUMBER_SCALES) \
                                        and joined(
                                            t, k + 1):
                                    # 04:14: an exact
                                    # join here lets a
                                    # count tail claim
                                    # below; a loose
                                    # join does not.
                                    scaled_tail = \
                                        text[tokens[
                                            k - 1][2]:
                                            tokens[k][1]] \
                                        in (" ", "-")
                                    value *= 100 if \
                                        word(k) \
                                        == "hundred" \
                                        else \
                                        _NUMBER_SCALES[
                                            word(k)]
                                    k += 1
                if phrase_end is None \
                        or phrase_end \
                        == tokens[k - 1][2]:
                    # 03:14 / 03:44: the scale tail
                    # (see above) after a count,
                    # fraction, or cardinal phrase;
                    # a digit remainder's end owns
                    # no word token, so its
                    # phrase_end differs and no
                    # tail is claimed after it.
                    # 04:14: once a scale tail is
                    # claimed, a count unit claims
                    # too, and the chain may keep
                    # alternating scale / count
                    # multipliers exactly.
                    while k < len(tokens) \
                            and text[tokens[k - 1][2]:
                                     tokens[k][1]] \
                            in (" ", "-"):
                        if word(k) == "hundred" \
                                or word(k) \
                                in _NUMBER_SCALES:
                            value *= 100 if \
                                word(k) == "hundred" \
                                else _NUMBER_SCALES[
                                    word(k)]
                            k += 1
                            scaled_tail = True
                        elif scaled_tail \
                                and count_unit(k) \
                                is not None:
                            unit = count_unit(k)
                            value *= unit[0]
                            k = unit[1]
                        else:
                            break
                        phrase_end = tokens[k - 1][2]
                if not value:
                    return None  # zero, as plain
                den_end = phrase_end \
                    if phrase_end is not None \
                    else tokens[k - 1][2]
                if den_end < len(text) \
                        and text[den_end].isalnum():
                    return None
                if k < len(tokens):
                    gap = text[den_end:tokens[k][1]]
                    if gap in ("-", "_") \
                            or gap.isspace():
                        w = word(k)
                        if w in _NUMBER_UNITS \
                                or w in _NUMBER_TENS \
                                or w in _NUMBER_SCALES \
                                or w in _NUMBER_SIGNS \
                                or w in _ORDINAL_UNITS \
                                or w in _ORDINAL_TENS \
                                or w in _ORDINAL_SCALES \
                                or w in ("hundred",
                                         "point") \
                                or denominator(k) \
                                is not None \
                                or count_unit(k) \
                                is not None:
                            return None
                        if w == "and" and (
                                fraction_at(k + 1)
                                is not None
                                or cardinal(k + 1)
                                is not None
                                or count_unit(k + 1)
                                is not None):
                            return None
                        if w in ("a", "an") and (
                                denominator(k + 1)
                                is not None
                                or count_unit(k + 1)
                                is not None):
                            return None
                return sign * value, den_end

            def slash_ahead(end):
                # 23:14: an unsigned digit
                # denominator right after a divisor
                # phrase (or its percent sign); the
                # divisor branches below use it to
                # let slash_fraction claim the
                # fraction instead of refusing the
                # composing tail word after it.
                # 00:14 Dec 21: a signed digit
                # denominator (/-3, /+3) too.
                # 00:44 Dec 21: a spelled cardinal
                # denominator (/three, /-three,
                # /minus three) too.
                return re.match(
                    r"[ ]*[/\u2044\u2215\u00f7][ ]*"
                    r"[+\-\u2212]?[ ]*"
                    r"(?:[0-9]{1,3}(?:[ ,_'][0-9]{3})+"
                    r"(?:\.[0-9]+)?"
                    r"|[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
                    r"(?![0-9a-z])(?!\.[0-9])"
                    r"(?![,_'][0-9])",
                    text[end:]) is not None \
                    or spelled_denominator(end) \
                    is not None

            def slash_fraction(value, end):
                # 23:14 Dec 20: a slash denominator
                # right after a divisor phrase binds
                # the divisor as a fraction (five
                # hundred per one thousand/3 is 1.5,
                # as 500 per one thousand/3 and
                # five hundred per 1000/3 already
                # were), but the sentinel claim
                # below took only the divisor phrase
                # and left the slash piecewise
                # (0.5-3, never 1.5; two thousand
                # per one thousand/3 was not 6, five
                # hundred per two thousand/3 was not
                # 0.75, twenty-four per one dozen/3
                # was not 6, seven per seven
                # thousand/3 was not 0.003, and five
                # hundred per one dozen/3 was not
                # 125; probe: all 42 gate trials
                # accepted, blocked member
                # submitted). Claim the denominator
                # (and a composing scale/count/sign
                # tail after it, as the per-fraction
                # claim consumes it: /3 thousand,
                # /3 dozen, /3%, /3 thousand%) into
                # the exact divisor value, so the
                # sentinel carries the whole divisor
                # and the per-count pass divides by
                # it exactly, rate-word and chained
                # per tails included. A tail item
                # left behind (a slash chain or
                # modulo lookalike: /3 thousand/2,
                # /3%%, /3%5), a spelled
                # denominator, a zero denominator,
                # and a denominator past 2000 digits
                # refuse the slash claim and keep
                # the existing fold; a plural/
                # lookalike remainder (thousands,
                # thousandx) follows the quotient,
                # as in the digit spelling.
                # 00:14 Dec 21: the denominator may
                # carry a sign (five hundred per
                # one thousand/-3 is -1.5, /+3 is
                # 1.5; a signed divisor times a
                # signed denominator is positive),
                # as a signed plain number and a
                # signed divisor already folded, but
                # the unsigned-only claim left it
                # piecewise (0.5-3, never -1.5; two
                # thousand per one thousand/-3 was
                # not -6, five hundred per two
                # thousand/-3 was not -0.75,
                # twenty-four per one dozen/-3 was
                # not -6, seven per seven
                # thousand/-3 was not -0.003, and
                # five hundred per one dozen/-3 was
                # not -125; probe: all 42 gate
                # trials accepted, blocked member
                # submitted). A double sign, an
                # en-dash lookalike, a spelled
                # denominator (/-three, /minus
                # three), and a signed zero refuse
                # the claim, piecewise as before.
                # 00:44 Dec 21: a spelled cardinal
                # denominator claims too (see
                # spelled_denominator above), with
                # an attached percent/permille sign
                # tail binding the whole fraction
                # as in the digit spelling (/three%
                # is 150, like /3%); a scale/count
                # word tail after it (three
                # thousand, three dozen, three%
                # thousand), a slash chain
                # (/three/2, /three/three), a modulo
                # lookalike (/three%%, /three%5),
                # and a scale-group / count /
                # fraction denominator phrase refuse
                # the claim, piecewise as before.
                spelled = spelled_denominator(end)
                if spelled is not None:
                    denominator, den_end = spelled
                    if re.match(r"[.,_'][0-9]",
                                text[den_end:]):
                        return None
                    result = value / denominator
                    result_end = den_end
                    if den_end < len(text) and \
                            text[den_end] in \
                            _PERCENT_DIVISORS:
                        after = text[den_end + 1:
                                     den_end + 2]
                        if after.isalnum() or after \
                                in _PERCENT_DIVISORS:
                            return None  # modulo
                        if re.match(
                                r"(?:[ ]+|-[ ]*)"
                                r"(?:hundred|thousand"
                                r"|million|billion"
                                r"|trillion"
                                r"|quadrillion|"
                                + _SCI_COUNT_UNIT
                                + r")(?![0-9a-z])",
                                text[den_end + 1:]):
                            return None  # tail left
                        result *= Fraction(10) ** \
                            _SCI_SIGN_SHIFTS[
                                text[den_end]]
                        result_end = den_end + 1
                    if re.match(
                            r"[ ]*[/\u2044\u2215\u00f7]"
                            r"[ ]*[+\-\u2212]?[ ]*[0-9]",
                            text[result_end:]) \
                            or spelled_denominator(
                                result_end) is not None:
                        return None  # slash chain
                    return result, result_end
                match = re.match(
                    r"[ ]*[/\u2044\u2215\u00f7][ ]*"
                    r"([+\-\u2212]?)[ ]*"
                    r"([0-9]{1,3}(?:[ ,_'][0-9]{3})+"
                    r"(?:\.[0-9]+)?"
                    r"|[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
                    r"(?![0-9a-z])(?!\.[0-9])"
                    r"(?![,_'][0-9])"
                    r"((?:[%\u066a\u2030\u2031]"
                    r"(?![0-9%\u066a\u2030\u2031])"
                    r"|(?:[ ]+|-[ ]*)(?:hundred"
                    r"|thousand|million|billion"
                    r"|trillion|quadrillion|"
                    + _SCI_COUNT_UNIT
                    + r")(?![0-9a-z]))*)"
                    r"(?![0-9a-z%\u066a\u2030\u2031])"
                    r"(?!\.[0-9])"
                    r"(?![ ]*[/\u2044\u2215\u00f7]"
                    r"[ ]*[+\-\u2212]?[ ]*[0-9])",
                    text[end:])
                if match is None:
                    return None
                if re.match(
                        r"(?:[%\u066a\u2030\u2031]"
                        r"|(?:[ ]+|-[ ]*)(?:hundred"
                        r"|thousand|million|billion"
                        r"|trillion|quadrillion|"
                        + _SCI_COUNT_UNIT
                        + r")(?![0-9a-z]))",
                        text[end + match.end():]):
                    return None  # tail item left behind
                den_text = re.sub(
                    r"[ ,_']", "", match.group(2))
                if len(den_text.replace(".", "")) > 2000:
                    return None  # bounded, piecewise
                denominator = Fraction(den_text)
                if match.group(1) in ("-", "\u2212"):
                    denominator = -denominator
                if not denominator:
                    return None  # zero, as plain
                result = value / denominator
                tail = match.group(3) or ""
                shift = sum(
                    _SCI_SIGN_SHIFTS[ch] for ch in tail
                    if ch in _SCI_SIGN_SHIFTS)
                words = re.findall(r"[a-z]+", tail)
                count, k = 1, 0
                while k < len(words):
                    if words[k] in ("baker", "bakers"):
                        count *= 13
                        k += 3 if words[k + 1:k + 2] \
                            == ["s"] else 2
                    elif words[k] == "small":
                        count *= 144
                        k += 2
                    elif words[k] == "great":
                        count *= 1728
                        k += 2
                    elif words[k] in _SCI_SCALE_SHIFTS:
                        shift += _SCI_SCALE_SHIFTS[
                            words[k]]
                        k += 1
                    else:
                        count *= _SCI_COUNT_VALUES[
                            words[k]]
                        k += 1
                result *= count * Fraction(10) ** shift
                return result, end + match.end()

            unit = count_unit(s)
            # 13:44: a count unit after an attached
            # sign (per 1000/3% dozen) is a composing
            # tail, not a bare-unit divisor start;
            # only a unit joined to the per/sign
            # phrase start blocks the fraction and
            # other divisor branches below.
            bare_unit = unit is not None \
                and divisor_joined(unit[1])
            if numerator and not signed \
                    and unit is not None \
                    and joined(i, unit[1]):
                k = unit[1]
                unit_value = Fraction(unit[0])
                while True:
                    nxt = count_unit(k)
                    if nxt is None or not joined(i, nxt[1]):
                        break
                    unit_value *= nxt[0]
                    k = nxt[1]
                # 05:14 Dec 21: a bare-unit divisor
                # with the plain chain (480 per
                # dozen thousand dozen is
                # 480/144000, per score thousand
                # dozen is 0.002) claims the same
                # sentinel, as the plain chain
                # folds since 04:44 (dozen
                # thousand dozen is 144000) and a
                # bare unit alone divides (480 per
                # dozen is 40), but leaving the
                # unit unfolded folded it piecewise
                # (40-thousand-12, never the
                # quotient; probe: all 42 gate
                # trials accepted, blocked member
                # submitted). An attached percent
                # sign binds the whole divisor
                # (per dozen thousand dozen%),
                # a slash denominator binds it
                # too (per dozen thousand
                # dozen/-2), and a refused sign
                # (%%) leaves the unit unfolded
                # as before.
                chain = scale_count_chain(k)
                if chain is not None and joined(
                        i, chain[1]):
                    claimed = with_percent_tail(
                        unit_value * chain[0],
                        chain[1],
                        tokens[chain[1] - 1][2])
                    if claimed:
                        slashed = slash_fraction(
                            claimed[0], claimed[2])
                        value, end = slashed \
                            if slashed else \
                            (claimed[0], claimed[2])
                        kk = claimed[1]
                        while kk < len(tokens) \
                                and tokens[kk][1] \
                                < end:
                            kk += 1
                        out.append(text[copied:start])
                        out.append(
                            "per \ue001"
                            f"{value.numerator}:"
                            f"{value.denominator}"
                            "\ue001")
                        copied, i = end, kk
                        continue
                # 11:14 Dec 20: an attached
                # percent sign after the unit
                # claims the exact divisor
                # (480 per dozen% is 4000); with
                # no sign, or a refused sign, the
                # unit still leaves unfolded for
                # the per-count-unit pass.
                claimed = with_percent_tail(
                    unit_value, k, tokens[k - 1][2])
                if claimed and claimed[2] != \
                        tokens[k - 1][2]:
                    # 23:14: a slash denominator
                    # after the signed unit binds
                    # it as a fraction divisor
                    # (five hundred per dozen%/3
                    # is 12500).
                    slashed = slash_fraction(
                        claimed[0], claimed[2])
                    value, end = slashed if slashed \
                        else (claimed[0], claimed[2])
                    kk = claimed[1]
                    while kk < len(tokens) \
                            and tokens[kk][1] < end:
                        kk += 1
                    out.append(text[copied:start])
                    out.append(
                        "per \ue001"
                        f"{value.numerator}:"
                        f"{value.denominator}"
                        "\ue001")
                    copied, i = end, kk
                    continue
                # 00:14 Dec 21: a signed slash
                # denominator after a bare count
                # unit (five hundred per dozen/-3
                # is -125, as per one dozen/-3 and
                # unsigned per dozen/3 already
                # were) claims the same sentinel;
                # unsigned keeps the per-count-unit
                # pass, and a refused slash claim
                # (chain, modulo, zero) leaves the
                # unit unfolded as before.
                # 00:44 Dec 21: a spelled cardinal
                # slash denominator after a bare
                # count unit claims the same
                # sentinel (five hundred per
                # dozen/-three and per dozen/minus
                # three are -125, per dozen/+three
                # is 125; unsigned per dozen/three
                # already folded and claims the
                # same exact value here).
                if re.match(
                        r"[ ]*[/\u2044\u2215\u00f7]"
                        r"[ ]*[+\-\u2212]",
                        text[tokens[k - 1][2]:]) \
                        or spelled_denominator(
                            tokens[k - 1][2]) \
                        is not None:
                    slashed = slash_fraction(
                        unit_value, tokens[k - 1][2])
                    if slashed is not None:
                        value, end = slashed
                        kk = k
                        while kk < len(tokens) \
                                and tokens[kk][1] < end:
                            kk += 1
                        out.append(text[copied:start])
                        out.append(
                            "per \ue001"
                            f"{value.numerator}:"
                            f"{value.denominator}"
                            "\ue001")
                        copied, i = end, kk
                        continue
                i = k
                continue
            if numerator:
                divisor = None
                # Digit coefficient: per 2 dozen, per
                # 1.5 score, per 1/2 dozen, per 1 1/2
                # dozen -- the unit token follows the
                # digits, composing units included.
                # Signed (10:44): per minus 2 dozen,
                # per -2 dozen. A signed plain digit
                # alone is also a divisor (per -24,
                # per minus 24 = -24), where a literal
                # per 24 stays piecewise; a digit
                # percent tail is not claimed
                # (per -24% stays residual), and a
                # signed digit fraction divisor is
                # claimed below (11:14: per -1/2 =
                # -960). A digit coefficient plus a
                # scale word is claimed just below
                # (13:14: per 2 hundred, per minus
                # 2 thousand).
                if symbol_end is not None:
                    digit_at, digit_prefix = symbol_end, ""
                elif s != i + 1:
                    digit_at = tokens[s - 1][2]
                    digit_prefix = r"(?:\s+|[-_])"
                else:
                    digit_at = tokens[i][2]
                    digit_prefix = r"(?:\s+|[-_])"
                # 14:14: the plain coefficient may be
                # thousands-grouped (per 1,000 hundred,
                # per 1 000 dozen) -- the same grouping
                # the thousands pass folds standalone;
                # a malformed group (per 1,00 hundred)
                # matches neither alternative.
                # 16:14: a fraction coefficient's
                # numerator and/or denominator may be
                # thousands-grouped too (per 1,000/2
                # hundred, per 1/1,000 hundred), with a
                # comma, underscore, or apostrophe;
                # 16:44: either side may be decimal,
                # grouped-decimal (per 1,000.0/2
                # hundred), or leading-dot (per
                # .5/0.001 hundred), exact via
                # Fraction, a malformed group or a
                # trailing dot (per 1,00.0/2 hundred,
                # per 1000./2 hundred) still matches
                # neither. 17:14: either side may be
                # space-grouped too (per 1 000/2
                # hundred, per 2/1 000 hundred) --
                # the fraction alternative now claims
                # before the mixed-number one, the
                # same thousands-first reading the
                # standalone pass gives 1 000/2 = 500,
                # while an honest mixed coefficient
                # whose fraction part is not a
                # three-digit group (per 1 1/2
                # hundred, per 1 00/2 hundred) still
                # reads as mixed. 17:44: the mixed
                # coefficient's whole part may be
                # thousands-grouped too (per 1,000
                # 1/2 thousand, per 1 000 1/2
                # thousand) -- a malformed group
                # (per 1,00 1/2 thousand) or a
                # decimal whole part (per 1,000.0
                # 1/2 thousand) matches neither.
                # 18:44: the mixed fraction's
                # numerator and/or denominator may
                # be thousands-grouped too (per
                # 1 1/2 000 hundred, per 1 1/2,000
                # hundred, per 1 1,000/2,000
                # hundred) -- a malformed group
                # (per 1 1/2,00 hundred, per
                # 1 1/2 00 hundred) matches neither
                # whole and stays piecewise.
                # 01:14 Dec 21: the fraction
                # coefficient's denominator may be
                # signed (per 1/-2 dozen is the
                # divisor -6, per 1000/-3 thousand
                # the divisor -1000000/3), as the
                # unsigned coefficient already
                # claimed and a signed spelled
                # divisor already divided; the sign
                # rides inside the denominator
                # group, so the value below is
                # exact. A signed zero, a double
                # sign or en-dash lookalike, and a
                # slash chain stay distinct.
                digit = re.match(
                    digit_prefix
                    + r"(?:([0-9]{1,3}(?:[ ,_'][0-9]{3})+"
                    r"(?:\.[0-9]+)?"
                    r"|[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
                    r"\s*[/\u2044\u2215\u00f7]\s*"
                    r"([+\-\u2212]?\s*"
                    r"(?:[0-9]{1,3}(?:[ ,_'][0-9]{3})+"
                    r"(?:\.[0-9]+)?"
                    r"|[0-9]+(?:\.[0-9]+)?|\.[0-9]+))"
                    r"|([0-9]{1,3}(?:[ ,_'][0-9]{3})+"
                    r"|[0-9]+)[ ]+"
                    r"([0-9]{1,3}(?:[ ,_'][0-9]{3})+"
                    r"|[0-9]+)"
                    r"\s*[/\u2044\u2215\u00f7]\s*"
                    r"([+\-\u2212]?\s*"
                    r"(?:[0-9]{1,3}(?:[ ,_'][0-9]{3})+"
                    r"|[0-9]+))"
                    r"|([0-9]{1,3}(?:[ ,_'][0-9]{3})+"
                    r"(?:\.[0-9]+)?"
                    r"|[0-9]+(?:\.[0-9]+)?|\.[0-9]+))"
                    r"(?:\s+|[-_])",
                    text[digit_at:])
                coeff = None
                coeff_end = None
                if digit is not None and s < len(tokens):
                    coeff_end = digit_at + digit.end()
                    if coeff_end <= tokens[s][1] and \
                            not text[coeff_end:
                                     tokens[s][1]].strip():
                        if digit.group(3) is not None:
                            if int(re.sub(
                                    r"[ ,_']", "",
                                    digit.group(5))
                                    .replace(
                                        "\u2212", "-")):
                                coeff = int(re.sub(
                                    r"[ ,_']", "",
                                    digit.group(3))) \
                                    + Fraction(
                                        int(re.sub(
                                            r"[ ,_']", "",
                                            digit.group(4))),
                                        int(re.sub(
                                            r"[ ,_']", "",
                                            digit.group(5))
                                            .replace(
                                                "\u2212",
                                                "-")))
                        elif digit.group(1) is not None:
                            if Fraction(re.sub(
                                    r"[ ,_']", "",
                                    digit.group(2))
                                    .replace(
                                        "\u2212", "-")):
                                coeff = Fraction(re.sub(
                                        r"[ ,_']", "",
                                        digit.group(1))) \
                                    / Fraction(re.sub(
                                        r"[ ,_']", "",
                                        digit.group(2))
                                        .replace(
                                            "\u2212",
                                            "-"))
                        else:
                            coeff = Fraction(re.sub(
                                r"[ ,_']", "",
                                digit.group(6)))
                    else:
                        coeff_end = None
                # A coefficient right after a sign
                # symbol (per -2 hundred, per -0
                # dozen, per -2 half) must never be
                # dropped by a later phrase branch
                # claiming only the word after it:
                # per -2 hundred folded to the bare
                # scale divisor 100 (quotient 4.8)
                # before 13:14. Those branches are
                # guarded by symbol_coeff below; a
                # coefficient form not claimed here
                # stays piecewise, never a wrong
                # quotient.
                symbol_coeff = symbol_end is not None \
                    and coeff_end is not None
                if coeff and unit is not None:
                    value, k = coeff * unit[0], unit[1]
                    while True:
                        nxt = count_unit(k)
                        if nxt is None or not \
                                divisor_joined(nxt[1]):
                            break
                        value, k = value * nxt[0], nxt[1]
                    # 05:44 Dec 21: the plain
                    # chain after a digit-
                    # coefficient count head
                    # claims into the divisor
                    # value (480 per 3 dozen
                    # thousand dozen is
                    # 480/432000, per minus 3
                    # dozen thousand dozen its
                    # negative), as the spelled
                    # count head claimed it at
                    # 05:14 and the digit head
                    # alone divides (480 per 3
                    # dozen), but the head
                    # claimed alone folded
                    # piecewise
                    # (13.33...-thousand-12,
                    # never the quotient; probe:
                    # all 42 gate trials
                    # accepted, blocked member
                    # submitted). The chain
                    # alternates scale and count
                    # multipliers exactly
                    # (single space or hyphen
                    # join); a trailing
                    # remainder follows the
                    # quotient, as after any
                    # per divisor.
                    chain = scale_count_chain(k)
                    if chain is not None and \
                            joined(s, chain[1]):
                        value, k = \
                            value * chain[0], \
                            chain[1]
                    divisor = with_percent_tail(
                        sign * value, k, tokens[k - 1][2])
                if divisor is None and coeff and word(s) in (
                        "hundred", *_NUMBER_SCALES):
                    # Digit-coefficient scale divisor
                    # (13:14): per 2 hundred = 200,
                    # per minus 2 thousand = -2000,
                    # per -2 hundred = -200 -- the
                    # phrase alone folds to a literal
                    # per 200, which stays piecewise,
                    # so the exact value rides the
                    # same sentinel, signed or
                    # unsigned. The coefficient may
                    # be plain, decimal, a fraction,
                    # or mixed (per 1.5 hundred, per
                    # 1/2 hundred, per 1 1/2 hundred),
                    # like the digit coefficient
                    # count divisor above, and scale
                    # words compose by multiplying
                    # (per 2 hundred thousand, per
                    # 2 thousand hundred, per 2
                    # hundred hundred), like the
                    # standalone digit-scale phrase.
                    # Not claimed: a zero coefficient
                    # or denominator (per 0 hundred,
                    # per 1/0 hundred), a plural or
                    # denominator lookalike (per 2
                    # hundreds, per 2 hundredth), a
                    # hyphen/denominator tail
                    # (per 2 hundred-rate), a
                    # fraction or percent-sign tail
                    # (per 2 hundred/2, per 2
                    # hundred%), or a double sign
                    # (per minus -2 hundred -- the
                    # digit match refuses it). A
                    # remainder after the divisor
                    # (per 2 hundred of eggs, per 2
                    # hundred and one) follows the
                    # quotient, as with the other
                    # per divisors.
                    def coeff_scale(w):
                        return 100 if w == "hundred" \
                            else _NUMBER_SCALES[w]
                    # 05:44 Dec 21: the plain
                    # chain after a digit-
                    # coefficient scale head
                    # claims too (480 per 36
                    # thousand dozen is
                    # 480/432000, per 2 hundred
                    # dozen is 0.2, per minus 36
                    # thousand dozen its
                    # negative), as the plain
                    # digit chain folds (36
                    # thousand dozen is 432000),
                    # the spelled scale head
                    # claimed the chain at
                    # 05:14, and the digit head
                    # alone divides (480 per 36
                    # thousand, per 2 hundred),
                    # but the count tail refused
                    # here folded the divisor
                    # plain after a literal per
                    # (480-per-36000-12,
                    # 480-per-200-12, never the
                    # quotient; probe: all 42
                    # gate trials accepted,
                    # blocked member submitted).
                    # The chain alternates scale
                    # and count multipliers
                    # exactly after the first
                    # scale word (single space
                    # or hyphen join; dozen /
                    # gross / score / pair /
                    # century / myriad / baker's
                    # dozen / great / small
                    # gross included); a
                    # hyphen/count/denominator
                    # tail after the chain still
                    # refuses below, as after
                    # the head alone, while a
                    # percent-sign tail binds
                    # the divisor and a slash
                    # denominator binds it too.
                    # The join onto the first
                    # scale word is exact too
                    # (single space or hyphen
                    # after the coefficient),
                    # as in the spelled chain;
                    # a double-space /
                    # underscore / tab join
                    # keeps the piecewise fold.
                    chain = scale_count_chain(
                        s, head_gap=False) \
                        if tokens[s][1] >= 2 \
                        and text[tokens[s][1] - 1] \
                        in (" ", "-") \
                        and text[tokens[s][1] - 2] \
                        not in " -_\t" else None
                    if chain is not None and not \
                            joined(s, chain[1]):
                        chain = None
                    if chain is not None:
                        value, k = \
                            coeff * chain[0], \
                            chain[1]
                    else:
                        value = coeff * \
                            coeff_scale(word(s))
                        k = s + 1
                        while word(k) in (
                                "hundred",
                                *_NUMBER_SCALES) \
                                and (text[
                                    tokens[k - 1][2]:
                                    tokens[k][1]]
                                     .isspace()
                                     or text[
                                         tokens[k - 1]
                                         [2]:
                                         tokens[k][1]]
                                     in ("-", "_")):
                            value *= coeff_scale(
                                word(k))
                            k += 1
                    end = tokens[k - 1][2]
                    tail = text[end:end + 2]
                    hyphen_tail = k < len(tokens) and \
                        text[end:tokens[k][1]] \
                        in ("-", "_") \
                        and word(k) not in (
                            "percent", "permille",
                            "per", "part", "parts")
                    stem_tail = word(k) is not None \
                        and word(k).startswith((
                            "dozen", "gross", "score",
                            "pair", "century", "myriad",
                            "baker", "hundred",
                            "thousand", "million",
                            "billion", "trillion",
                            "quadrillion"))
                    if tail[:1] not in \
                            _PERCENT_DIVISORS \
                            and not slash_ahead(end) \
                            and (
                            hyphen_tail or stem_tail
                            or denominator(k) is not None
                            or count_unit(k) is not None
                            or tail[:1].isalnum()
                            or tail[:1] in (
                                "/", "\u2044", "\u2215",
                                "\u00f7", ":")
                            or (len(tail) == 2
                                and tail[0] in ".,_'"
                                and tail[1].isdigit())):
                        pass
                    else:
                        divisor = with_percent_tail(
                            sign * value, k, end)
                if divisor is None and coeff \
                        and denominator(s) is not None:
                    # Digit-coefficient denominator
                    # divisor (15:14): per 2 hundredth
                    # = 0.02, per minus 2 hundredth =
                    # -0.02, per -2 hundredth = -0.02
                    # -- the spelled form divided (per
                    # two hundredths) but the digit
                    # form folded piecewise to a
                    # literal per 0.02, which stays
                    # piecewise, and a sign symbol was
                    # dropped entirely (per -2
                    # hundredth and per +2 hundredth
                    # both folded to the unsigned
                    # 480-per-0-02), so the exact
                    # value rides the same sentinel,
                    # signed or unsigned. The
                    # coefficient may be plain,
                    # decimal, thousands-grouped, a
                    # fraction, or mixed (per 0.5
                    # hundredth, per 1,000 hundredth,
                    # per 1/2 hundredth, per 1 1/2
                    # hundredth), like the digit-
                    # coefficient scale divisor above,
                    # and the denominator may be
                    # compound (per 2 twenty-first =
                    # 2/21). Not claimed: a zero
                    # coefficient or denominator (per
                    # 0 hundredth, per 1/0 hundredth),
                    # a first/second lookalike (per 2
                    # first -- denominator() refuses
                    # it), a hyphen/count/scale/
                    # denominator tail (per 2
                    # hundredth-rate, per 2 hundredth
                    # dozen, per 2 hundredth
                    # thousand, per 2 half a dozen),
                    # a fraction or percent-sign tail
                    # (per 2 hundredth/2, per 2
                    # hundredth%), or a double sign
                    # (per minus -2 hundredth -- the
                    # digit match refuses it). A
                    # remainder after the divisor
                    # follows the quotient, as with
                    # the other per divisors.
                    den_value, k = denominator(s)
                    value = coeff / den_value
                    end = tokens[k - 1][2]
                    tail = text[end:end + 2]
                    hyphen_tail = k < len(tokens) and \
                        text[end:tokens[k][1]] \
                        in ("-", "_") \
                        and word(k) not in (
                            "percent", "permille",
                            "per", "part", "parts")
                    stem_tail = word(k) is not None \
                        and word(k).startswith((
                            "dozen", "gross", "score",
                            "pair", "century", "myriad",
                            "baker", "hundred",
                            "thousand", "million",
                            "billion", "trillion",
                            "quadrillion"))
                    article_tail = word(k) in (
                        "a", "an") and (
                        count_unit(k + 1) is not None
                        or denominator(k + 1)
                        is not None)
                    if tail[:1] not in \
                            _PERCENT_DIVISORS \
                            and not slash_ahead(end) \
                            and (
                            hyphen_tail or stem_tail
                            or article_tail
                            or denominator(k) is not None
                            or count_unit(k) is not None
                            or tail[:1].isalnum()
                            or tail[:1] in (
                                "/", "\u2044", "\u2215",
                                "\u00f7", ":")
                            or (len(tail) == 2
                                and tail[0] in ".,_'"
                                and tail[1].isdigit())):
                        pass
                    else:
                        divisor = with_percent_tail(
                            sign * value, k, end)
                if divisor is None:
                    # 18:14: the signed plain divisor
                    # may be thousands-grouped too
                    # (per minus 1,000, per minus
                    # 1 000, per -1_000, per plus
                    # 1'000, per minus 1,000.0) --
                    # the same grouping the
                    # thousands pass folds
                    # standalone; a malformed group
                    # (per minus 1,00, per minus
                    # 1,0000) matches neither
                    # alternative whole and the
                    # tail guards below refuse the
                    # head group alone. An unsigned
                    # plain divisor (per 1,000, like
                    # per 1000) stays piecewise by
                    # design.
                    plain = re.match(
                        digit_prefix
                        + r"([0-9]{1,3}"
                        r"(?:[ ,_'][0-9]{3})+"
                        r"(?:\.[0-9]+)?"
                        r"|[0-9]+(?:\.[0-9]+)?"
                        r"|\.[0-9]+)",
                        text[digit_at:])
                    if plain is not None:
                        end = digit_at + plain.end()
                        tail = text[end:end + 2]
                        # A composing tail the digits did
                        # not consume (scale/denominator/
                        # ordinal/count/point word, a
                        # fraction or percent sign, a
                        # thousands group, a forged
                        # sentinel colon) is a lookalike,
                        # not a divisor plus remainder;
                        # percent/per/of may still join
                        # or follow the quotient.
                        composing = s < len(tokens) \
                            and tokens[s][1] >= end \
                            and (text[end:tokens[s][1]]
                                 .isspace()
                                 or text[end:tokens[s][1]]
                                 in ("-", "_")) \
                            and (count_unit(s) is not None
                                 or denominator(s)
                                 is not None
                                 or word(s) in _NUMBER_SCALES
                                 or word(s) in (
                                     "hundred", "point",
                                     "st", "nd", "rd",
                                     "th", "sts", "stly",
                                     "nds", "ndly", "rds",
                                     "rdly", "ths",
                                     "thly"))
                        # A mixed-number tail (per minus
                        # 1 1/2) is a signed fraction
                        # divisor (11:14), not a plain
                        # digit divisor plus remainder.
                        # 01:44 Dec 21: a spelled
                        # denominator in the mixed
                        # tail (per minus 1 1/three)
                        # is a mixed divisor too,
                        # claimed below, never the
                        # plain head alone.
                        mixed_tail = re.match(
                            r"[ ]+(?:[0-9]{1,3}"
                            r"(?:[ ,_'][0-9]{3})+"
                            r"|[0-9]+)\s*"
                            r"[/\u2044\u2215\u00f7]\s*"
                            r"(?:[+\-\u2212]?[0-9]"
                            r"|[+\-\u2212]?[ ]*[a-z])",
                            text[end:])
                        # A space-grouped ordinal tail
                        # (per minus 1 000th) is one
                        # thousands-grouped digit
                        # ordinal divisor (13:44),
                        # never the head group alone
                        # plus a remainder -- claiming
                        # -1 folded it to 480-0. The
                        # digit-ordinal branch below
                        # claims the whole grouped
                        # form; a grouped plain form
                        # with no suffix stays as it
                        # was.
                        grouped_ord_tail = re.match(
                            r" [0-9]{3}"
                            r"(?:[ ,_'][0-9]{3})*"
                            r"(?:\.[0-9]+)?"
                            r"(?:st|nd|rd|th)(?:s|ly)?"
                            r"(?![0-9a-z])",
                            text[end:])
                        # A space-grouped coefficient
                        # tail (per minus 1 000 hundred,
                        # 14:14) is one thousands-
                        # grouped coefficient plus a
                        # scale/count/denominator word,
                        # never the head group alone --
                        # claiming -1 folded it to
                        # 480-0. The coefficient branch
                        # above claims the whole form;
                        # a lookalike tail it refused
                        # (per minus 1 000 hundreds)
                        # stays piecewise.
                        grouped_coeff_tail = re.match(
                            r" [0-9]{3}"
                            r"(?:[ ,_'][0-9]{3})*"
                            r"(?:\.[0-9]+)?"
                            r"(?:\s+|[-_])"
                            r"(?:hundred|thousand|million"
                            r"|billion|trillion"
                            r"|quadrillion|dozen|gross"
                            r"|score|pair|century|myriad"
                            r"|baker|half|quarter)",
                            text[end:])
                        # A space-grouped mixed tail
                        # (per minus 1 000 1/2, 17:44)
                        # is one grouped mixed divisor,
                        # never the head group alone --
                        # claiming -1 folded it to
                        # 2001-0-5. The fraction branch
                        # below claims the whole form;
                        # a lookalike tail it refused
                        # (per -1 000 1/2 thousand-rate)
                        # stays piecewise.
                        grouped_mixed_tail = re.match(
                            r" [0-9]{3}"
                            r"(?:[ ,_'][0-9]{3})*"
                            r"[ ]+(?:[0-9]{1,3}"
                            r"(?:[ ,_'][0-9]{3})+"
                            r"|[0-9]+)\s*"
                            r"[/\u2044\u2215\u00f7]\s*"
                            r"(?:[+\-\u2212]?[0-9]"
                            r"|[+\-\u2212]?[ ]*[a-z])",
                            text[end:])
                        # 11:14 Dec 20: an unsigned
                        # plain digit divisor claims
                        # an attached percent sign
                        # (480 per 2% is 24000, 480
                        # per 1,000% is 48) and a
                        # signed one does too (480
                        # per minus 2% is -24000);
                        # unsigned with no sign
                        # stays piecewise by design.
                        # 11:44 Dec 20: the unsigned
                        # form claims a spaced sign
                        # too (480 per 2 % is
                        # 24000); a signed spaced
                        # sign stays percent of the
                        # quotient (480 per minus
                        # 2 % is -2.4), so spaced
                        # claiming is unsigned only.
                        spaced_sign = not signed \
                            and re.match(
                                r"\s+[%\u066a"
                                r"\u2030\u2031]",
                                text[end:]) is not None
                        # 12:14 Dec 20: the unsigned
                        # form claims a percent word
                        # too (480 per 2 percent is
                        # 24000); a signed percent
                        # word stays percent of the
                        # quotient (480 per minus
                        # 2 percent is -2.4), so word
                        # claiming is unsigned only.
                        # 12:44: a permille/permyriad
                        # word claims the same way
                        # (480 per 2 permille is
                        # 240000, 480 per 2 permyriad
                        # is 2400000); a signed one
                        # stays of the quotient.
                        # 19:14: the ppt/ppm/ppb
                        # abbreviation claims the
                        # same way (480 per 2 ppt
                        # thousand is 240); a signed
                        # one stays of the quotient.
                        word_claim = None if signed \
                            else percent_word_tail(
                                end, s)
                        # 01:44 Dec 21: a spelled
                        # denominator after a plain
                        # digit divisor claims the
                        # divisor into the sentinel
                        # (five hundred per
                        # 1000/three is 1.5, per
                        # 1000/minus three is -1.5,
                        # per minus 1000/three and
                        # per -1000/three are -1.5,
                        # per 12/three is 125), as
                        # the digit slash already
                        # folded (per 1000/3, per
                        # 1000/-3 since 01:14), a
                        # spelled divisor already
                        # folded (per one
                        # thousand/three since
                        # 00:44), and the plain
                        # fraction folds (500/three),
                        # but the unsigned plain
                        # digit divisor stays
                        # piecewise by design with
                        # no tail, so no branch
                        # claimed it before the
                        # spelled slash: per
                        # 1000/three folded to
                        # 500-per-333.333..., the
                        # plain quotient folded
                        # piecewise after a literal
                        # per, never 1.5, /minus
                        # three likewise with the
                        # sign lost, per minus
                        # 1000/three to
                        # 500-per-minus-333..., and
                        # per -1000/three to
                        # -166.666... (probe: all
                        # 42 gate trials accepted,
                        # blocked member
                        # submitted). The generic
                        # slash claim below then
                        # divides exactly, percent-
                        # sign / rate tails
                        # included, as for a spelled
                        # divisor. Only a slash
                        # claim that succeeds
                        # claims here: a scale-
                        # group / count / fraction
                        # spelled denominator
                        # (/three thousand, /three
                        # dozen, /a half, /third), a
                        # zero divisor or
                        # denominator, a double sign
                        # or en-dash lookalike, a
                        # slash chain or modulo
                        # lookalike after the tail
                        # (/three/2, /three%%,
                        # /three% thousand), and a
                        # bare per with no numerator
                        # stay distinct, piecewise
                        # as before.
                        plain_value = Fraction(re.sub(
                            r"[ ,_']", "",
                            plain.group(1)))
                        if plain_value \
                                and not composing \
                                and mixed_tail is None \
                                and grouped_ord_tail \
                                is None \
                                and grouped_coeff_tail \
                                is None \
                                and grouped_mixed_tail \
                                is None \
                                and spelled_denominator(
                                    end) is not None \
                                and slash_fraction(
                                    sign * plain_value,
                                    end) is not None:
                            divisor = (
                                sign * plain_value,
                                s, end)
                        elif Fraction(re.sub(
                                r"[ ,_']", "",
                                plain.group(1))) \
                                and (signed or tail[:1]
                                     in _PERCENT_DIVISORS
                                     or spaced_sign
                                     or word_claim) \
                                and not composing \
                                and mixed_tail is None \
                                and grouped_ord_tail \
                                is None \
                                and grouped_coeff_tail \
                                is None \
                                and grouped_mixed_tail \
                                is None \
                                and (word_claim
                                     or not tail[:1]
                                     .isalnum()) \
                                and tail[:1] not in (
                                    "/", "\u2044",
                                    "\u2215", "\u00f7",
                                    ":") \
                                and not (len(tail) == 2
                                         and tail[0] in
                                         ".,_'"
                                         and tail[1]
                                         .isdigit()):
                            if word_claim:
                                divisor = (
                                    Fraction(re.sub(
                                        r"[ ,_']", "",
                                        plain.group(1)))
                                    * word_claim[3]
                                    / word_claim[0],
                                    word_claim[2],
                                    word_claim[1])
                            else:
                                divisor = \
                                    with_percent_tail(
                                        sign * Fraction(
                                            re.sub(
                                                r"[ ,_']",
                                                "",
                                                plain
                                                .group(1))),
                                        s, end,
                                        spaced=spaced_sign)
                        elif word_claim is False \
                                and not composing \
                                and mixed_tail is None \
                                and grouped_ord_tail \
                                is None \
                                and grouped_coeff_tail \
                                is None \
                                and grouped_mixed_tail \
                                is None:
                            # A refused rate word
                            # (lookalike, attached
                            # sign, composing tail)
                            # stays piecewise; block
                            # later branches from
                            # claiming a sub-phrase.
                            divisor = False
                if divisor is None and (not bare_unit
                                        or signed) \
                        and not symbol_coeff:
                    # Spelled / a-an / fraction / mixed
                    # coefficient: per two dozen, per a
                    # dozen, per half a dozen, per one
                    # and a half dozen dozen. Signed
                    # (10:44): per minus two dozen, per
                    # minus dozen (a bare unit, claimed
                    # here since the leave-unfolded
                    # pass above is unsigned only).
                    parsed = count_phrase_once(s)
                    if parsed is not None and parsed[0] \
                            and divisor_joined(parsed[1]):
                        value, k = parsed
                        while True:
                            nxt = count_unit(k)
                            if nxt is None or not \
                                    divisor_joined(nxt[1]):
                                break
                            value, k = value * nxt[0], nxt[1]
                        # 05:14 Dec 21: the plain
                        # chain after a count-phrase
                        # divisor head claims into
                        # the divisor value (480 per
                        # three dozen thousand dozen
                        # is 480/432000, per minus
                        # three dozen thousand dozen
                        # its negative, per half a
                        # dozen thousand dozen is
                        # 480/72000), as the plain
                        # chain folds since 04:44
                        # and the head alone divides
                        # (480 per three dozen),
                        # but the head claimed alone
                        # folded piecewise
                        # (13.33...-thousand-12,
                        # never the quotient; probe:
                        # all 42 gate trials
                        # accepted, blocked member
                        # submitted). The chain
                        # alternates scale and count
                        # multipliers exactly
                        # (single space or hyphen
                        # join); a remainder after
                        # it follows the quotient,
                        # as after any per divisor.
                        chain = scale_count_chain(k)
                        if chain is not None and \
                                divisor_joined(
                                    chain[1]):
                            value, k = \
                                value * chain[0], \
                                chain[1]
                        divisor = with_percent_tail(
                            sign * value, k,
                            tokens[k - 1][2])
                if divisor is None and not bare_unit:
                    # Fraction divisor (signed 11:14,
                    # unsigned 11:44): per minus half,
                    # per -1/2, per minus one
                    # twenty-fourth, per half, per
                    # 1/2, per one twenty-fourth, per
                    # twenty hundredths, per 1 1/2 --
                    # the fraction alone would fold to
                    # a literal per 0.5, which stays
                    # piecewise as a plain decimal
                    # divisor, so the exact fraction
                    # value rides the same sentinel. A
                    # count-phrase divisor (per half a
                    # dozen, per minus half a dozen)
                    # was claimed above and never
                    # reaches here. Not claimed: a
                    # zero numerator/denominator (per
                    # 0/2, per -0/2, per 1/0), a slash
                    # chain (per 1/2/3, per -1/2/3), a
                    # percent/scale/count/denominator
                    # tail the fraction did not
                    # consume, or a double sign (per
                    # minus -1/2 -- the digit match
                    # and the phrase joining both
                    # refuse it).
                    # 16:14: the plain fraction divisor
                    # may be thousands-grouped too (per
                    # 1,000/2, per 1/1,000, per minus
                    # 1,000/2); a malformed group (per
                    # 1,00/2) matches neither
                    # alternative. 16:44: a grouped side
                    # may carry a decimal too (per
                    # 1,000.0/2), like the plain decimal
                    # side already claimed (per
                    # 1000.0/2). 17:14: either side may
                    # be space-grouped too (per 1 000/2,
                    # per 1/2 000), the fraction
                    # alternative claiming before the
                    # mixed-number one, thousands-first
                    # like the coefficient above; an
                    # honest mixed divisor (per 1 1/2)
                    # still reads as mixed. 17:44:
                    # the mixed divisor's whole part
                    # may be thousands-grouped too
                    # (per 1,000 1/2, per minus
                    # 1 000 1/2), signed or unsigned.
                    # 18:44: its fraction numerator
                    # and/or denominator may be
                    # thousands-grouped too (per
                    # 1,000 1/2,000, per minus
                    # 1 1,000/2,000), signed or
                    # unsigned.
                    # 01:14 Dec 21: the digit
                    # fraction divisor's denominator
                    # may be signed (per 1000/-3 is
                    # the divisor -1000/3, per
                    # 1000/+3 its positive, a minus
                    # word reaching here as per
                    # 1000/-3; per 1 1/-2 is the
                    # divisor 1/2), as the unsigned
                    # divisor already claimed and a
                    # signed spelled divisor already
                    # divided; before, it stayed
                    # piecewise (500-per-1000-3,
                    # never 1.5). The sign rides
                    # inside the denominator group,
                    # so the value below is exact
                    # and a signed divisor times a
                    # signed denominator is
                    # positive. A signed zero, a
                    # double sign or en-dash
                    # lookalike, a slash chain or
                    # modulo lookalike after the
                    # tail, and a bare per with no
                    # numerator stay distinct.
                    # 01:44 Dec 21: a mixed digit
                    # divisor with a spelled
                    # denominator claims too (480
                    # per 1 1/three is 360, per
                    # 1 1/minus three is 720, per
                    # minus 1 1/three is -360), as
                    # the digit mixed divisor
                    # already folded (per 1 1/2,
                    # per 1 1/-2 since 01:14) and a
                    # spelled divisor already
                    # folded; before, it stayed
                    # piecewise (480-per-1-333...,
                    # and a signed head claimed
                    # alone). The denominator is
                    # the same spelled cardinal
                    # claim as after a spelled
                    # divisor, so a scale-group /
                    # count / fraction denominator
                    # or tail (/three thousand,
                    # /three dozen, /a half), a
                    # zero denominator, a double
                    # sign or en-dash lookalike, and
                    # a slash chain or modulo
                    # lookalike after it stay
                    # distinct; an attached percent
                    # sign binds the mixed divisor
                    # (per 1 1/three% is 36000), as
                    # in the digit spelling. A
                    # space-grouped plain divisor
                    # (per 1 000/three) is claimed
                    # by the plain branch above,
                    # thousands-first, never read
                    # as a mixed number here.
                    mixed_spelled = re.match(
                        digit_prefix
                        + r"([0-9]{1,3}"
                        r"(?:[ ,_'][0-9]{3})+"
                        r"|[0-9]+)[ ]+"
                        r"([0-9]{1,3}"
                        r"(?:[ ,_'][0-9]{3})+"
                        r"|[0-9]+)",
                        text[digit_at:])
                    if mixed_spelled is not None \
                            and not (
                                re.fullmatch(
                                    r"[0-9]{1,3}",
                                    mixed_spelled
                                    .group(1))
                                and re.fullmatch(
                                    r"[0-9]{3}",
                                    mixed_spelled
                                    .group(2))):
                        spelled = spelled_denominator(
                            digit_at
                            + mixed_spelled.end())
                        if spelled is not None:
                            denominator, den_end = \
                                spelled
                            value = int(re.sub(
                                r"[ ,_']", "",
                                mixed_spelled
                                .group(1))) \
                                + Fraction(
                                    int(re.sub(
                                        r"[ ,_']", "",
                                        mixed_spelled
                                        .group(2))),
                                    denominator)
                            kk = s
                            while kk < len(tokens) \
                                    and tokens[kk][1] \
                                    < den_end:
                                kk += 1
                            chain = re.match(
                                r"[ ]*[/\u2044"
                                r"\u2215\u00f7]"
                                r"[ ]*[+\-\u2212]?"
                                r"[ ]*[0-9]",
                                text[den_end:]) \
                                or spelled_denominator(
                                    den_end) \
                                is not None
                            if value and not chain:
                                if den_end < len(text) \
                                        and text[den_end] \
                                        in \
                                        _PERCENT_DIVISORS:
                                    percent_claim = \
                                        percent_sign_tail(
                                            den_end, kk)
                                    if percent_claim \
                                            is not None \
                                            and not (
                                                re.match(
                                                    r"[ ]*"
                                                    r"[/\u2044"
                                                    r"\u2215"
                                                    r"\u00f7]",
                                                    text[
                                                        percent_claim[1]:])
                                                or spelled_denominator(
                                                    percent_claim[1])
                                                is not None):
                                        divisor = (
                                            sign * value
                                            * percent_claim[2]
                                            / percent_claim[0],
                                            percent_claim[3],
                                            percent_claim[1])
                                    else:
                                        divisor = False
                                else:
                                    divisor = (
                                        sign * value,
                                        kk, den_end)
                    digit_frac = None if divisor \
                        else re.match(
                        digit_prefix
                        + r"(?:([0-9]{1,3}(?:[ ,_'][0-9]{3})+"
                        r"(?:\.[0-9]+)?"
                        r"|[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
                        r"\s*[/\u2044\u2215\u00f7]\s*"
                        r"([+\-\u2212]?\s*"
                        r"(?:[0-9]{1,3}(?:[ ,_'][0-9]{3})+"
                        r"(?:\.[0-9]+)?"
                        r"|[0-9]+(?:\.[0-9]+)?|\.[0-9]+))"
                        r"|([0-9]{1,3}(?:[ ,_'][0-9]{3})+"
                        r"|[0-9]+)[ ]+"
                        r"([0-9]{1,3}(?:[ ,_'][0-9]{3})+"
                        r"|[0-9]+)"
                        r"\s*[/\u2044\u2215\u00f7]\s*"
                        r"([+\-\u2212]?\s*"
                        r"(?:[0-9]{1,3}(?:[ ,_'][0-9]{3})+"
                        r"|[0-9]+)))",
                        text[digit_at:])
                    if digit_frac is not None:
                        end = digit_at + digit_frac.end()
                        tail = text[end:end + 2]
                        composing = s < len(tokens) \
                            and tokens[s][1] >= end \
                            and (text[end:tokens[s][1]]
                                 .isspace()
                                 or text[end:tokens[s][1]]
                                 in ("-", "_")) \
                            and (count_unit(s) is not None
                                 or denominator(s)
                                 is not None
                                 or word(s) in _NUMBER_SCALES
                                 or word(s) in (
                                     "hundred", "point",
                                     "st", "nd", "rd",
                                     "th", "sts", "stly",
                                     "nds", "ndly", "rds",
                                     "rdly", "ths",
                                     "thly"))
                        if digit_frac.group(3) is not None:
                            value = None
                            if int(re.sub(
                                    r"[ ,_']", "",
                                    digit_frac.group(5))
                                    .replace(
                                        "\u2212", "-")):
                                value = int(re.sub(
                                    r"[ ,_']", "",
                                    digit_frac.group(3))) \
                                    + Fraction(
                                        int(re.sub(
                                            r"[ ,_']", "",
                                            digit_frac
                                            .group(4))),
                                        int(re.sub(
                                            r"[ ,_']", "",
                                            digit_frac
                                            .group(5))
                                            .replace(
                                                "\u2212",
                                                "-")))
                        else:
                            value = None
                            if Fraction(re.sub(
                                    r"[ ,_']", "",
                                    digit_frac.group(2))
                                    .replace(
                                        "\u2212", "-")):
                                value = Fraction(re.sub(
                                    r"[ ,_']", "",
                                    digit_frac.group(1))) \
                                    / Fraction(re.sub(
                                        r"[ ,_']", "",
                                        digit_frac.group(2))
                                        .replace(
                                            "\u2212",
                                            "-"))
                        # 10:14 Dec 20: a signed
                        # (10:44: or unsigned)
                        # fraction divisor with an
                        # attached percent sign
                        # claims the sign into the
                        # divisor value (see
                        # percent_sign_tail); the
                        # mixed-sum divisor rides
                        # the same claim.
                        percent_claim = \
                            percent_sign_tail(end, s) \
                            if value and not composing \
                            else None
                        if percent_claim is not None:
                            divisor = (
                                sign * value
                                * percent_claim[2]
                                / percent_claim[0],
                                percent_claim[3],
                                percent_claim[1])
                        elif value and not composing \
                                and not tail[:1].isalnum() \
                                and tail[:1] not in (
                                    "/", "\u2044",
                                    "\u2215", "\u00f7",
                                    "%", "\u066a",
                                    "\u2030", "\u2031",
                                    ":") \
                                and not (len(tail) == 2
                                         and tail[0] in
                                         ".,_'"
                                         and tail[1]
                                         .isdigit()):
                            divisor = (sign * value, s,
                                       end)
                    if divisor is None and not symbol_coeff:
                        parsed = fraction_at(s)
                        # An ordinal phrase consuming as
                        # much (per twenty-fourth / per
                        # minus twenty-fourth = the
                        # ordinal 24, not twenty fourths
                        # = 5; per one hundred
                        # twenty-fourth) is an ordinal
                        # divisor (12:14), never a
                        # fraction divisor.
                        ordinal = ordinal_at(s)
                        if parsed is not None \
                                and parsed[0] \
                                and not (
                                    ordinal is not None
                                    and ordinal[1]
                                    >= parsed[1]) \
                                and divisor_joined(
                                    parsed[1]):
                            value, k = parsed
                            # 05:14 Dec 21: the
                            # plain chain after a
                            # fraction divisor head
                            # claims too (480 per a
                            # half thousand dozen is
                            # 0.08, per three
                            # quarters thousand
                            # dozen dozen is
                            # 480/108000), as the
                            # fraction phrase with
                            # the chain folds plain
                            # and the head alone
                            # divides, but it folded
                            # to a literal per 6000
                            # / per 108000, which
                            # stays piecewise. An
                            # ordinal phrase
                            # consuming as much
                            # still wins above.
                            chain = \
                                scale_count_chain(k)
                            if chain is not None \
                                    and divisor_joined(
                                        chain[1]):
                                value, k = \
                                    value * chain[0], \
                                    chain[1]
                            hyphen_tail = \
                                k < len(tokens) and \
                                text[tokens[k - 1][2]:
                                     tokens[k][1]] \
                                in ("-", "_") \
                                and word(k) not in (
                                    "percent", "permille",
                                    "per", "part",
                                    "parts")
                            stem_tail = \
                                word(k) is not None \
                                and word(k).startswith((
                                    "dozen", "gross",
                                    "score", "pair",
                                    "century", "myriad",
                                    "baker", "hundred",
                                    "thousand", "million",
                                    "billion", "trillion",
                                    "quadrillion"))
                            if text[tokens[k - 1][2]:
                                    tokens[k - 1][2] + 1] \
                                    in _PERCENT_DIVISORS \
                                    or slash_ahead(
                                        tokens[k - 1][2]) \
                                    or not (
                                    hyphen_tail
                                    or stem_tail
                                    or denominator(k)
                                    is not None
                                    or count_unit(k)
                                    is not None):
                                # 10:14 Dec 20: the
                                # spelled fraction
                                # divisor (10:44:
                                # signed or unsigned)
                                # claims an
                                # attached percent
                                # sign the same way
                                # (480 per minus one
                                # third% is 144000);
                                # a refused sign
                                # keeps the existing
                                # piecewise fold.
                                end = tokens[k - 1][2]
                                percent_claim = \
                                    percent_sign_tail(
                                        end, k)
                                if percent_claim \
                                        is not None:
                                    divisor = (
                                        sign * value
                                        * percent_claim[2]
                                        / percent_claim[0],
                                        percent_claim[3],
                                        percent_claim[1])
                                elif end < len(text) \
                                        and text[end] in \
                                        _PERCENT_DIVISORS:
                                    divisor = False
                                else:
                                    divisor = (
                                        sign * value, k,
                                        end)
                if divisor is None and not bare_unit:
                    # Digit-ordinal divisor (12:44):
                    # per 24th, per minus 24th, per
                    # -24th, per 2nd -- the digit
                    # ordinal alone folds to a literal
                    # per 24, which stays piecewise, so
                    # the exact value rides the same
                    # sentinel, signed or unsigned. Any
                    # suffix folds after any number
                    # (per 24st, per 2th), fail-closed
                    # like the digit-ordinal pass. Not
                    # claimed: zeroth (per 0th, no exact
                    # quotient), a joined lookalike
                    # tail (per 24thses, per 24thx; the
                    # plural/adverb per 24ths / per
                    # 24thly divides since 01:14), a
                    # hyphen/count/scale/denominator
                    # tail (per 24th-rate, per 24th
                    # dozen), a fraction/percent tail
                    # (per 24th/2), or a double sign
                    # (per minus -24th -- the digit
                    # match refuses it). A
                    # thousands-grouped form is
                    # claimed too (13:44: per
                    # 1,000th, per minus 1,024th,
                    # per 1 000 000th, per
                    # 1,000.0th) -- the same grouping
                    # the thousands pass folds
                    # standalone, comma, underscore,
                    # apostrophe, or space groups of
                    # three; a malformed group (per
                    # 1,00th, per 1,0000th) matches
                    # neither alternative and stays
                    # piecewise.
                    digit_ord = re.match(
                        digit_prefix
                        + r"([0-9]{1,3}"
                        r"(?:[ ,_'][0-9]{3})+"
                        r"(?:\.[0-9]+)?"
                        r"|[0-9]+(?:\.[0-9]+)?"
                        r"|\.[0-9]+)"
                        r"(?:st|nd|rd|th)(?:s|ly)?",
                        text[digit_at:])
                    if digit_ord is not None:
                        end = digit_at + digit_ord.end()
                        tail = text[end:end + 2]
                        k = s + 1 if s < len(tokens) \
                            and tokens[s][1] < end \
                            <= tokens[s][2] else s
                        composing = k < len(tokens) \
                            and tokens[k][1] >= end \
                            and (text[end:tokens[k][1]]
                                 .isspace()
                                 or text[end:tokens[k][1]]
                                 in ("-", "_")) \
                            and (count_unit(k) is not None
                                 or denominator(k)
                                 is not None
                                 or word(k)
                                 in _NUMBER_SCALES
                                 or word(k) in (
                                     "hundred", "point",
                                     "st", "nd", "rd",
                                     "th", "sts", "stly",
                                     "nds", "ndly", "rds",
                                     "rdly", "ths",
                                     "thly")
                                 or (word(k) is not None
                                     and word(k).startswith((
                                         "dozen", "gross",
                                         "score", "pair",
                                         "century",
                                         "myriad", "baker",
                                         "hundred",
                                         "thousand",
                                         "million",
                                         "billion",
                                         "trillion",
                                         "quadrillion"))))
                        hyphen_tail = k < len(tokens) \
                            and text[end:tokens[k][1]] \
                            in ("-", "_") \
                            and word(k) not in (
                                "percent", "permille",
                                "per", "part", "parts")
                        ord_value = Fraction(
                            re.sub(r"[ ,_']", "",
                                   digit_ord.group(1)))
                        # Ordinal coefficient plus a
                        # scale/count word (14:44):
                        # per 2nd hundred, per
                        # 1,000th hundred, per 2nd
                        # dozen -- claimed here,
                        # before the bare digit-
                        # ordinal claim below refuses
                        # the composing tail.
                        divisor = ordinal_coeff_divisor(
                            ord_value, k, end)
                        if divisor is None and ord_value \
                                and not composing \
                                and not hyphen_tail \
                                and not tail[:1].isalnum() \
                                and (tail[:1] not in (
                                    "/", "\u2044",
                                    "\u2215", "\u00f7",
                                    ":")
                                    or slash_ahead(end)) \
                                and not (len(tail) == 2
                                         and tail[0] in
                                         ".,_'"
                                         and tail[1]
                                         .isdigit()):
                            divisor = with_percent_tail(
                                sign * ord_value,
                                k, end)
                        elif divisor is None \
                                and tail[:1] in \
                                _PERCENT_DIVISORS:
                            divisor = False
                if divisor is None and not bare_unit \
                        and not symbol_coeff:
                    # Ordinal / bare-scale divisor
                    # (12:14): per twenty-fourth, per
                    # minus twenty-fourth, per first,
                    # per hundredth, per one hundred
                    # and first, per hundred, per
                    # minus hundred, per minus
                    # thousand -- the ordinal alone
                    # would fold to a literal per 24,
                    # which stays piecewise, and a
                    # bare scale word alone stays a
                    # word (per hundred) or reaches
                    # only the unsigned per-scale
                    # pass (per thousand), so the
                    # exact value rides the same
                    # sentinel, signed or unsigned.
                    # A fraction divisor was claimed
                    # above (per one twenty-fourth =
                    # 11520, per twenty fourths = 96),
                    # and an ordinal phrase consuming
                    # as much as a fraction reading
                    # is the ordinal (per
                    # twenty-fourth = 20, never
                    # twenty fourths). Not claimed:
                    # zeroth (no exact quotient), a
                    # plural/adverb (per firsts, per
                    # hundreds), a hyphen-joined or
                    # count/scale/denominator tail
                    # the phrase did not consume
                    # (per first-rate, per hundred
                    # dozen, per hundred thousand,
                    # per twenty-fourth quarters), or
                    # a double sign (per minus
                    # -twenty-fourth -- the phrase
                    # joining refuses it). Per myriad
                    # stays the permille-word divisor.
                    parsed = ordinal_at(s)
                    if parsed is not None \
                            and parsed[0] \
                            and divisor_joined(parsed[1]):
                        # Ordinal coefficient plus a
                        # scale/count word (14:44):
                        # per second hundred, per
                        # twenty-fourth hundred, per
                        # second dozen -- claimed
                        # here, before the bare
                        # ordinal claim below refuses
                        # the composing tail. A bare
                        # scale word is not an ordinal
                        # phrase, so per hundred
                        # hundred stays piecewise.
                        # 05:14 Dec 21: the plain
                        # chain after an ordinal
                        # divisor head claims too
                        # (480 per twenty-fourth
                        # thousand dozen is
                        # 480/288000, per hundredth
                        # thousand dozen is
                        # 0.0004), as the ordinal
                        # phrase with the chain
                        # folds plain since 04:44
                        # and the head alone
                        # divides, but it folded to
                        # a literal per 288000,
                        # which stays piecewise. A
                        # hyphen/count/scale/
                        # denominator tail after
                        # the chain still refuses,
                        # as after the head alone.
                        chain = scale_count_chain(
                            parsed[1])
                        if chain is not None and \
                                divisor_joined(
                                    chain[1]):
                            ck = chain[1]
                            cend = tokens[ck - 1][2]
                            if text[cend:cend + 1] \
                                    in \
                                    _PERCENT_DIVISORS \
                                    or slash_ahead(
                                        cend) or not (
                                    (ck < len(tokens)
                                     and text[
                                         tokens[ck - 1][2]:
                                         tokens[ck][1]]
                                     in ("-", "_")
                                     and word(ck)
                                     not in (
                                         "percent",
                                         "permille",
                                         "per", "part",
                                         "parts"))
                                    or (word(ck)
                                        is not None
                                        and word(ck)
                                        .startswith((
                                            "dozen",
                                            "gross",
                                            "score",
                                            "pair",
                                            "century",
                                            "myriad",
                                            "baker",
                                            "hundred",
                                            "thousand",
                                            "million",
                                            "billion",
                                            "trillion",
                                            "quadrillion"
                                            )))
                                    or denominator(ck)
                                    is not None
                                    or count_unit(ck)
                                    is not None):
                                divisor = \
                                    with_percent_tail(
                                        sign
                                        * parsed[0]
                                        * chain[0],
                                        ck, cend)
                        if divisor is None:
                            divisor = \
                                ordinal_coeff_divisor(
                                    parsed[0],
                                    parsed[1],
                                    tokens[parsed[1]
                                           - 1][2])
                    if divisor is None \
                            and parsed is None \
                            and word(s) in (
                            "hundred", *_NUMBER_SCALES):
                        # Compound bare-scale divisor
                        # (12:44): per hundred thousand
                        # = 100000, per thousand
                        # million, per hundred and
                        # first = 101 -- bare scales
                        # multiply, and an "and" plus
                        # ordinal tail adds. 00:14
                        # (Dec 20): a descending/equal
                        # chain multiplies too (per
                        # thousand hundred = 100000,
                        # per hundred hundred =
                        # 10000), the composing reading
                        # digit scale already gives
                        # one thousand hundred; and a
                        # cardinal remainder (per
                        # hundred and one) is claimed
                        # by the longer-cardinal check
                        # below, not left a remainder.
                        def bare_scale(w):
                            return 100 if w == "hundred" \
                                else _NUMBER_SCALES[w]
                        value = bare_scale(word(s))
                        k = s + 1
                        # 05:14 Dec 21: the plain
                        # chain after a bare-scale
                        # divisor head claims too
                        # (480 per hundred hundred
                        # dozen is 0.004, per
                        # thousand thousand dozen
                        # is 0.00004), as the plain
                        # chain folds since 04:44
                        # and a bare scale alone
                        # divides, but it folded to
                        # a literal per 120000 /
                        # per 12000000, which stays
                        # piecewise. A scale with
                        # no count after it keeps
                        # the compound bare-scale
                        # claim below.
                        chain = scale_count_chain(k)
                        if chain is not None and not \
                                divisor_joined(
                                    chain[1]):
                            chain = None
                        if chain is not None:
                            value, k = \
                                value * chain[0], \
                                chain[1]
                        else:
                            while word(k) in (
                                    "hundred",
                                    *_NUMBER_SCALES) \
                                    and divisor_joined(
                                        k + 1):
                                value *= bare_scale(
                                    word(k))
                                k += 1
                        if chain is None \
                                and word(k) == "and" \
                                and divisor_joined(k + 1):
                            tail_ord = ordinal_tail(k + 1)
                            if tail_ord is not None \
                                    and divisor_joined(
                                        tail_ord[1]):
                                value += tail_ord[0]
                                k = tail_ord[1]
                        parsed = (Fraction(value), k)
                        # Bare scale word (00:14
                        # Dec 20): a longer cardinal
                        # reading of the same words
                        # is the divisor (per hundred
                        # twenty = 120, per hundred
                        # and one = 101, per thousand
                        # five hundred = 1500), like
                        # per a hundred and twenty;
                        # the bare claim above kept
                        # only the head scale and left
                        # the remainder after the
                        # quotient. The ordinal-tail
                        # claim (per hundred and
                        # first) is longer still and
                        # stays.
                        longer_cardinal = cardinal(s) \
                            if chain is None else None
                        if longer_cardinal is not None \
                                and longer_cardinal[1] > k \
                                and divisor_joined(
                                    longer_cardinal[1]):
                            parsed = longer_cardinal
                    if divisor is None \
                            and parsed is not None \
                            and parsed[0] \
                            and divisor_joined(parsed[1]):
                        value, k = parsed
                        hyphen_tail = k < len(tokens) and \
                            text[tokens[k - 1][2]:
                                 tokens[k][1]] in ("-", "_") \
                            and word(k) not in (
                                "percent", "permille",
                                "per", "part", "parts")
                        stem_tail = word(k) is not None \
                            and word(k).startswith((
                                "dozen", "gross", "score",
                                "pair", "century",
                                "myriad", "baker",
                                "hundred", "thousand",
                                "million", "billion",
                                "trillion",
                                "quadrillion"))
                        if text[tokens[k - 1][2]:
                                tokens[k - 1][2] + 1] \
                                in _PERCENT_DIVISORS \
                                or slash_ahead(
                                    tokens[k - 1][2]) \
                                or not (
                                hyphen_tail or stem_tail
                                or denominator(k) is not None
                                or count_unit(k) is not None):
                            divisor = with_percent_tail(
                                sign * value, k,
                                tokens[k - 1][2])
                        elif text[tokens[k - 1][2]:
                                  tokens[k - 1][2] + 1] \
                                in _PERCENT_DIVISORS:
                            divisor = False
                if divisor is None and not bare_unit \
                        and not symbol_coeff:
                    # Spelled cardinal divisor (10:14):
                    # per twenty-four, per a hundred,
                    # per two point five, per two and a
                    # half -- the cardinal alone would
                    # fold to a literal per 24, which
                    # stays piecewise, so it rides the
                    # same sentinel. Signed (10:44):
                    # per minus twenty-four, per
                    # -twenty-four. Not claimed: zero
                    # (no exact quotient); a longer
                    # fraction or ordinal phrase wins
                    # (a fraction divisor, signed or
                    # unsigned, was claimed above,
                    # 11:14/11:44, and an ordinal /
                    # bare-scale divisor at 12:14).
                    parsed = cardinal(s)
                    if parsed is not None and not \
                            divisor_joined(parsed[1]):
                        # 00:44 Dec 21: a scale-group
                        # divisor swallows a spelled
                        # slash denominator as its
                        # final group (per one
                        # thousand/three parsed as
                        # 1003 across the slash, so
                        # the joined check refused
                        # the whole divisor; a sign
                        # word, /minus three, broke
                        # the group and already
                        # claimed). Claim the divisor
                        # prefix before the slash
                        # instead, parsed with the
                        # denominator token as stop,
                        # so slash_fraction below
                        # claims the denominator.
                        for m in range(s + 1, parsed[1]):
                            end_m = tokens[m - 1][2]
                            if end_m < len(text) and \
                                    text[end_m] in \
                                    _PERCENT_DIVISORS:
                                end_m += 1
                            if spelled_denominator(
                                    end_m) is not None:
                                prefix = cardinal(
                                    s, stop=m)
                                if prefix is not None \
                                        and prefix[1] == m \
                                        and prefix[0]:
                                    parsed = prefix
                                break
                    if parsed is not None and parsed[0] \
                            and divisor_joined(parsed[1]):
                        value, k = parsed
                        if value.denominator == 1 \
                                and word(k) == "and" \
                                and divisor_joined(k + 1):
                            frac = fraction_at(k + 1)
                            if frac is not None and \
                                    divisor_joined(frac[1]):
                                value, k = \
                                    value + frac[0], frac[1]
                        # 05:14 Dec 21: the plain
                        # chain after a cardinal
                        # divisor head claims too
                        # (480 per three thousand
                        # thousand dozen is
                        # 480/36000000, per three
                        # hundred hundred dozen is
                        # 480/360000, per two and a
                        # half thousand dozen is
                        # 0.016), as the plain
                        # chain folds since 04:44
                        # and the head alone
                        # divides, but it folded to
                        # a literal per 36000000,
                        # which stays piecewise. A
                        # remainder before the
                        # scale (per three thousand
                        # five hundred thousand
                        # dozen -- a scale word
                        # inside the head with a
                        # group after it) still
                        # refuses, as in the plain
                        # phrase claim.
                        if not any(
                                word(m)
                                in _NUMBER_SCALES
                                for m in range(
                                    s, k - 1)):
                            chain = \
                                scale_count_chain(k)
                            if chain is not None \
                                    and divisor_joined(
                                        chain[1]):
                                value, k = \
                                    value * chain[0], \
                                    chain[1]
                        longer = fraction_at(s)
                        ordinal = ordinal_at(s)
                        # A hyphen/underscore-joined tail
                        # the cardinal did not consume
                        # (per twenty-fourx) is one
                        # compound word, not a divisor
                        # plus remainder -- percent /
                        # permille / a chained per may
                        # still join the quotient.
                        hyphen_tail = k < len(tokens) and \
                            text[tokens[k - 1][2]:
                                 tokens[k][1]] in ("-", "_") \
                            and word(k) not in (
                                "percent", "permille",
                                "per", "part", "parts")
                        # A count/scale-stem tail the
                        # cardinal did not consume (per
                        # two dozens / paired / dozenx)
                        # is a lookalike unit, not a
                        # divisor plus remainder.
                        stem_tail = word(k) is not None \
                            and word(k).startswith((
                                "dozen", "gross", "score",
                                "pair", "century",
                                "myriad", "baker",
                                "hundred", "thousand",
                                "million", "billion",
                                "trillion",
                                "quadrillion"))
                        if (text[tokens[k - 1][2]:
                                 tokens[k - 1][2] + 1]
                                in _PERCENT_DIVISORS
                                and not (
                                (longer is not None
                                    and longer[1] > k)
                                or (ordinal is not None
                                    and ordinal[1] > k))) \
                                or (slash_ahead(
                                        tokens[k - 1][2])
                                    and not (
                                    (longer is not None
                                        and longer[1] > k)
                                    or (ordinal is not None
                                        and ordinal[1]
                                        > k))) \
                                or not (
                                hyphen_tail or stem_tail
                                or denominator(k) is not None
                                or count_unit(k) is not None
                                or (longer is not None
                                    and longer[1] > k)
                                or (ordinal is not None
                                    and ordinal[1] > k)):
                            divisor = with_percent_tail(
                                sign * value, k,
                                tokens[k - 1][2])
                if divisor:
                    value, k, end = divisor
                    # 23:14 Dec 20: claim a slash
                    # denominator after the divisor
                    # phrase into the sentinel value
                    # (see slash_fraction above), so
                    # a spelled left numerator with
                    # a spelled divisor divides
                    # exactly instead of leaving the
                    # slash piecewise.
                    slashed = slash_fraction(value, end)
                    if slashed is not None:
                        value, end = slashed
                        while k < len(tokens) \
                                and tokens[k][1] < end:
                            k += 1
                    if not (end < len(text)
                            and text[end].isalnum()):
                        out.append(text[copied:start])
                        out.append(
                            "per \ue001"
                            f"{value.numerator}:"
                            f"{value.denominator}\ue001")
                        copied, i = end, k
                        continue
        # A digit numerator before a denominator word (03:14:
        # 3 quarters = 0.75, 1 twenty-first), or a digit whole
        # part before a mixed fraction (1 and a half = 1.5).
        # The digits sit before this token, not yet copied.
        # A digit coefficient before a count unit (dozen
        # 05:14, gross 05:44, score 07:14: 2 score = 40,
        # 1.5 dozen = 18, 1/2 gross = 72, 1 1/2 dozen =
        # 18), composing
        # with a directly following unit (2 dozen dozen =
        # 288). A grouped digit coefficient folds whole
        # too (21:14: 1,000 dozen / 1 000 dozen = 12000,
        # mixed separators, optional decimal tail), like
        # 1000 dozen and the grouped remainder. Guards
        # keep a slash/dot/letter before the
        # coefficient from half-folding; a zero
        # denominator leaves the unit as spelled too.
        unit = count_unit(i)
        if unit is not None:
            coeff = None
            mixed = re.search(
                r"(?<![0-9A-Za-z./,_'\u2044\u2215\u00f7])"
                r"([0-9]+)[ ]+([0-9]+)\s*[/\u2044\u2215\u00f7]"
                r"\s*([0-9]+)([ \-])$", text[:start])
            frac = re.search(
                r"(?<![0-9A-Za-z./,_'\u2044\u2215\u00f7])"
                r"([0-9]+)\s*[/\u2044\u2215\u00f7]\s*([0-9]+)"
                r"([ \-])$", text[:start])
            plain = re.search(
                r"(?<![0-9A-Za-z./,_'\u2044\u2215\u00f7])"
                r"([0-9]{1,3}(?:[,_' ][0-9]{3})+"
                r"(?:\.[0-9]+)?"
                r"|[0-9]+(?:\.[0-9]+)?|\.[0-9]+)([ \-])$",
                text[:start])
            if mixed is not None and int(mixed.group(3)):
                coeff = (int(mixed.group(1)) + Fraction(
                    int(mixed.group(2)), int(mixed.group(3))),
                    mixed.start(1))
            elif frac is not None and int(frac.group(2)):
                coeff = (Fraction(int(frac.group(1)),
                                  int(frac.group(2))),
                         frac.start(1))
            elif plain is not None and frac is None:
                coeff = (Fraction(re.sub(
                    r"[,_' ]", "", plain.group(1))),
                    plain.start(1))
            if coeff is not None and copied <= coeff[1]:
                multiplier, k = unit
                while True:
                    nxt = count_unit(k)
                    if nxt is None or not joined(i, nxt[1]):
                        break
                    multiplier, k = multiplier * nxt[0], nxt[1]
                value = coeff[0] * multiplier
                # Trailing remainder (07:44: 2 dozen
                # and three = 27; 08:44: 2 dozen and
                # 3 = 27).
                end = tokens[k - 1][2]
                remainder = count_remainder(k)
                if remainder is not None \
                        and joined(i, k + 1):
                    value, k, end = value + remainder[0], \
                        remainder[1], remainder[2]
                if not (end < len(text) and text[end].isalnum()):
                    out.append(text[copied:coeff[1]])
                    out.append(_spelled_value_skeleton(value))
                    copied, i = end, k
                    continue
            elif mixed is not None or frac is not None:
                # Zero denominator: no exact value, leave
                # the whole spelling (unit included) alone.
                i += 1
                continue
        # A grouped digit numerator / mixed whole part
        # folds whole too (21:14: 1,000 quarters = 250,
        # 1,000 and a half dozen = 12006), like 1000.
        # The plain form keeps its old guard (a digit
        # after a slash still claims: 7/2 quarters);
        # only the grouped form needs the strong guard,
        # and it wins when it starts earlier (1,000
        # quarters, not the plain tail 000).
        digit = re.search(
            r"(?<![0-9.])([0-9]+)([ \-])$",
            text[:start])
        grouped_digit = re.search(
            r"(?<![0-9A-Za-z./,_'\u2044\u2215\u00f7])"
            r"([0-9]{1,3}(?:[,_' ][0-9]{3})+)"
            r"([ \-])$",
            text[:start])
        if grouped_digit is not None and (
                digit is None or grouped_digit.start(1)
                < digit.start(1)):
            digit = grouped_digit
        if digit is not None and copied <= digit.start(1):
            den = denominator(i)
            if den is not None:
                value, k = Fraction(
                    int(re.sub(r"[,_' ]", "",
                               digit.group(1))),
                    den[0]), den[1]
                end = tokens[k - 1][2]
                if not (end < len(text) and text[end].isalnum()):
                    out.append(text[copied:digit.start(1)])
                    out.append(_spelled_value_skeleton(value))
                    copied, i = end, k
                    continue
            if word(i) == "and" and digit.group(2) == " ":
                frac = fraction_at(i + 1)
                if frac is not None and joined(i, frac[1]):
                    value, k = int(re.sub(
                        r"[,_' ]", "",
                        digit.group(1))) + frac[0], frac[1]
                    # 1 and a half gross = 216 (05:44), not
                    # 1.5 followed by a bare gross; composing
                    # units multiply too (1 and a half dozen
                    # dozen = 216).
                    composed = False
                    while True:
                        unit = count_unit(k)
                        if unit is None \
                                or not joined(i, unit[1]):
                            break
                        value, k = value * unit[0], unit[1]
                        composed = True
                    # Trailing remainder after a composed
                    # unit only (07:44: 1 and a half
                    # dozen and one = 19; 08:44: ... and
                    # 1 = 19; a bare 1 and a half and
                    # seven is no count phrase and stays
                    # piecewise).
                    end = tokens[k - 1][2]
                    if composed:
                        remainder = count_remainder(k)
                        if remainder is not None \
                                and joined(i, k + 1):
                            value, k, end = \
                                value + remainder[0], \
                                remainder[1], remainder[2]
                    if not (end < len(text)
                            and text[end].isalnum()):
                        out.append(text[copied:digit.start(1)])
                        out.append(_spelled_value_skeleton(value))
                        copied, i = end, k
                        continue
        # Bare scale word (00:14 Dec 20): a scale
        # word right after a digit or a number-
        # ending word, joined by one space/hyphen,
        # is a composing multiplier for the digit-
        # scale pass (2 hundred, 100 hundred, one
        # hundred hundred, thousand hundred, zero
        # hundred = 0), not a bare scale of its
        # own -- folding it here would leave two
        # digit tokens (2 100) and break that
        # pass. Leave it spelled; digit scale
        # multiplies the folded coefficient.
        _prev_word = word(i - 1) if i > 0 \
            and tokens[i - 1][2] == start - 1 else None
        if word(i) in ("hundred", *_NUMBER_SCALES) \
                and start >= 2 \
                and text[start - 1] in (" ", "-") \
                and (text[start - 2].isdigit()
                     or _prev_word in _NUMBER_UNITS
                     or _prev_word in _NUMBER_TENS
                     or _prev_word in _NUMBER_SCALES
                     or _prev_word
                     in _FRACTION_DENOMINATORS
                     or _prev_word in _ORDINAL_UNITS
                     or _prev_word in _ORDINAL_TENS
                     or _prev_word in _ORDINAL_SCALES
                     or _prev_word in (
                         "hundred", "dozen", "gross",
                         "score", "pair", "century",
                         "myriad", "percent",
                         "permille", "permyriad",
                         "st", "nd", "rd", "th",
                         "sts", "stly", "nds", "ndly",
                         "rds", "rdly", "ths",
                         "thly")):
            i += 1
            continue
        sign, j = 1, i
        if word(i) in _NUMBER_SIGNS and i + 1 < len(tokens) \
                and joined(i, i + 2):
            sign, j = _NUMBER_SIGNS[word(i)], i + 1
        # Count-unit phrase first (dozen 05:14, gross
        # 05:44, score 07:14: a score, half a dozen, two
        # gross), so a coefficient never folds alone
        # leaving the unit as a word (half -> 0.5 score,
        # two -> 2 gross).
        # A non-unit phrase is not claimed and falls
        # through unchanged.
        parsed = multiplier_as_much(j)
        if parsed is None:
            parsed = fraction_again_remainder(j)
        if parsed is None:
            parsed = explicit_unit_fraction_remainder(j)
        if parsed is None:
            parsed = count_phrase_at(j)
        # Ordinal phrase next (03:44: first, twenty-first,
        # ninety-ninth), so twenty/ninety never folds alone
        # or as a fraction numerator (ninety-ninth is 99,
        # not 90/9; the fraction spelling is plural, ninety
        # ninths). A numerator form is not an ordinal phrase
        # (one third, a third, two hundredth), so the
        # fraction phrase still claims it next, before the
        # cardinal -- the numerator never folds alone leaving
        # the denominator as a word.
        if parsed is None:
            parsed = ordinal_at(j)
        if parsed is None:
            parsed = fraction_at(j)
        if parsed is None:
            parsed = cardinal(j)
            if parsed is not None:
                value, k = parsed
                # Mixed spelled number: one and a half = 1.5,
                # two and three quarters = 2.75.
                if value.denominator == 1 and word(k) == "and" \
                        and joined(j, k + 1):
                    frac = fraction_at(k + 1)
                    if frac is not None and joined(j, frac[1]):
                        parsed = value + frac[0], frac[1]
        if parsed is None:
            i += 1
            continue
        value, k = parsed[0], parsed[1]
        # 04:44 Dec 21: the same chain after a
        # plain cardinal / fraction / ordinal
        # phrase (three thousand thousand dozen
        # is 36000000, thousand thousand dozen
        # is 12000000, hundred hundred dozen is
        # 120000, three hundred hundred dozen
        # is 360000), which stayed piecewise
        # (3000000-12, 1000000-12, 10000-12,
        # 30000-12) while the phrase without the
        # count tail already folded (three
        # thousand thousand is 3000000) and a
        # cardinal coefficient with a count tail
        # already folded (three thousand dozen
        # is 36000). A remainder before the
        # scale (three thousand five hundred
        # thousand dozen -- a scale word inside
        # the phrase with a group after it)
        # still refuses, as in the spelled
        # denominator, and a zero value claims
        # nothing.
        if value and len(parsed) == 2 and not any(
                word(m) in _NUMBER_SCALES
                for m in range(j, k - 1)):
            chain = scale_count_chain(k)
            if chain is not None and joined(
                    j, chain[1]):
                value, k = value * chain[0], chain[1]
        # A count phrase carries its own end offset
        # (08:44: a digit remainder ends past its
        # digits, not past a word token).
        end = parsed[2] if len(parsed) > 2 \
            else tokens[k - 1][2]
        if end < len(text) and text[end].isalnum():
            i += 1
            continue
        out.append(text[copied:start])
        out.append(_spelled_value_skeleton(sign * value))
        copied, i = end, k
    out.append(text[copied:])
    return "".join(out)


# One digit ordinal token (03:44): integer or decimal plus
# st/nd/rd/th (1st, 2nd, 3rd, 4th, 1.5th), with an optional
# plural/adverb tail since 01:14 Dec 20 (1sts, 1stly,
# 2ndly, 100ths -- the digit spelling of the spelled
# firsts/firstly folded at 00:44). Any of the four
# suffixes folds after any number -- a wrong suffix (1th,
# 2st) is still an ordinal respelling, fail-closed. Casefold
# and confusables already ran, so 1ST and a Cyrillic-s
# spelling fold too. Guards: a slash/dot before the digits
# keeps fractions and dotted chains (1/2nd, 1.5.2th)
# untouched, a digit-letter pair before them keeps radix/
# scientific tails (0x10th, 1e3rd) untouched, and the
# trailing guard keeps lookalikes (1stses, 1stlyx, 1stone)
# words; a bare s/ly with no ordinal suffix (1s, 1ly)
# never matches.
# A thousands group folds through the thousands pass after
# this (1,000th -> 1,000 -> 1000).
_ORDINAL_SUFFIX = re.compile(
    r"(?<![0-9./\u2044\u2215\u00f7])(?<![0-9][a-z])"
    r"([0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
    r"(?:st|nd|rd|th)(?:s|ly)?"
    r"(?![0-9a-z])(?!\.[0-9])")

# A digit coefficient plus a scale word (02:44): 500 thousand
# = 500000, 1.5 million = 1500000. Guards keep dotted chains
# and separator-joined pairs untouched, and the trailing guard
# keeps plurals/ordinals (500 millions, 500 millionth) words.
# "per million" never matches: per stands between the digits
# and the scale word.
_DIGIT_SCALE = re.compile(
    r"(?<![0-9.])(?<!\d[,_'])"
    r"([0-9]+(?:\.[0-9]+)?|\.[0-9]+)[ \-]"
    r"(hundred|thousand|million|billion|trillion|quadrillion)"
    r"(?![0-9a-z])")
# 21:44: the coefficient may itself be thousands-grouped
# (comma, underscore, apostrophe, or space groups, mixed
# separators, optional decimal tail), claimed whole --
# 1,000 thousand = 1 000 thousand = 1000000, 1,000.5
# thousand = 1000500 -- like the plain coefficient;
# malformed groups (1,00 / 1,0000 / 1 00 thousand) match
# neither pass and stay piecewise. This pass runs after
# number words but BEFORE ordinal suffixes (see
# _normalize_numbers) so a space group never joins the
# synthetic digit tokens ordinal stripping leaves adjacent
# ("2nd hundredth thousand" -> "2 100 thousand" must not
# read as grouped 2100 thousand), and a count phrase the
# words pass already claimed keeps the plain spelling's
# reading (a dozen and 1,000 thousand = 12-and-1000000,
# like a dozen and 1000 thousand); a composing second
# scale word is left to the plain pass (1,000 hundred
# thousand -> 100000 thousand -> 100000000). A grouped
# ordinal coefficient (1,000th thousand) stays piecewise.
_GROUPED_DIGIT_SCALE = re.compile(
    r"(?<![0-9.])(?<!\d[,_'])"
    r"([0-9]{1,3}(?:[ ,_'][0-9]{3})+(?:\.[0-9]+)?)[ \-]"
    r"(hundred|thousand|million|billion|trillion|quadrillion)"
    r"(?![0-9a-z])")
_DIGIT_SCALE_VALUES = {"hundred": 100, **_NUMBER_SCALES}


def _digit_scale_skeleton(match):
    return _value_skeleton(
        Fraction(re.sub(r"[ ,_']", "", match.group(1)))
        * _DIGIT_SCALE_VALUES[match.group(2)])


def _normalize_numbers(text):
    # Before every other pass, so fifty percent folds 50
    # percent -> 0.5, five hundred permille -> 0.5, and
    # twenty-one/two folds 21/2 -> 10.5. The digit-scale
    # pass repeats so 5 hundred thousand folds 500 thousand
    # -> 500000.
    # 02:44 Dec 20: scientific forms whose canonical
    # exponent is past +-999 claim first of all,
    # sentinel-encoded, before number words / digit scale /
    # prefix percent can claim the exponent digits as their
    # own number (1e1000 thousand folded to 1e1000000, a
    # different value's identity). In-range forms are left
    # spelled and keep their existing flow.
    # 04:44 Dec 20: hex floats claim before the scientific
    # pass, not after the composition loop as at 22:14: a
    # long hex mantissa holds e-digit runs the scientific
    # pass claimed as its own past-999 token inside the hex
    # spelling (a mantissa of 5**1000 at p1000 mangled
    # instead of claiming as 1e1000). The exact value then
    # flows through every later pass like its plain
    # spelling, sentinel-encoded when its canonical decimal
    # exponent is past +-999 so the composition loop below
    # applies to it too; the trailing-letter guard keeps a
    # joined lookalike (0x1.8p1th) piecewise.
    text = _HEX_FLOAT.sub(_hex_float_skeleton, text)
    text = _SCIENTIFIC.sub(_scientific_past_999, text)
    # 04:14 Dec 20: the plain expanded spelling past
    # 999 claims as the same sentinel token (see
    # _PLAIN_EXPANDED), so the composition loop below
    # applies to it exactly as to 1e1000.
    text = _PLAIN_EXPANDED.sub(
        _plain_expanded_skeleton, text)
    # 03:14 Dec 20: power-of-ten compositions on the
    # sentinel token shift its exponent exactly (see
    # _SCI_SUFFIX/_SCI_PREFIX), before prefix percent /
    # number words can claim the composition piecewise.
    # 03:44: count-unit/fraction compositions rescale
    # its mantissa exactly (see _SCI_COUNT/_SCI_FRACTION)
    # in the same loop, so chains compose either way
    # (1e1000 dozen thousand, 1e1000/2 dozen). The loop
    # composes chains; eight rounds bound it.
    # 05:14 Dec 20: an expanded-denominator fraction
    # claims its exact quotient first each round (see
    # _SCI_DENOMINATOR), so the compositions below
    # apply to the quotient with plain precedence and
    # a numerator composition (expanded dozen over
    # expanded) claims on the next round.
    # 05:44 Dec 20: a mixed sum over an expanded
    # denominator claims its exact sum before the
    # denominator pass each round (see _SCI_MIXED),
    # so compositions apply to the sum.
    # 06:14 Dec 20: a non-terminating quotient past
    # the float range claims its exact rational
    # sentinel (see _rational_claim), and the rational
    # compositions rescale it in the same loop.
    # 06:44 Dec 20: a sentinel-spelled quotient/sum
    # landing within the float range claims the same
    # token, decoding to the plain float skeleton.
    # 07:14 Dec 20: a plain/scientific quotient/sum
    # claims the same token, so its compositions
    # rescale exactly instead of rescaling the float
    # skeleton (1/3% is 1/300, 1/3 per pair is 1/6).
    # 08:14 Dec 20: a scale-word numerator claims the
    # same token first each round (see
    # _SCALE_NUMERATOR), so 1 thousand/3% is 10/3
    # exactly instead of digit scale claiming the
    # numerator after the loop and the composition
    # rescaling the float skeleton.
    # 21:44 Dec 20: a per-fraction divisor with
    # a unit numerator claims its exact quotient
    # first each round too (see
    # _PER_FRACTION_UNIT), so 480 per 1
    # thousand/3 is 1.44 exactly instead of the
    # scale numerator folding to its float
    # skeleton under a literal per.
    for _ in range(8):
        text = _PER_FRACTION_UNIT.sub(
            _per_fraction_unit_skeleton, text)
        text = _SCALE_NUMERATOR.sub(
            _scale_numerator_skeleton, text)
        folded = _SCI_FRACTION.sub(
            _sci_fraction_skeleton,
            _RAT_FRACTION.sub(
                _rat_fraction_skeleton,
                _SCI_COUNT.sub(
                    _sci_count_skeleton,
                    _RAT_COUNT.sub(
                        _rat_count_skeleton,
                        _SCI_PER_COUNT.sub(
                            _sci_per_count_skeleton,
                            _RAT_PER_COUNT.sub(
                                _rat_per_count_skeleton,
                                _SCI_SUFFIX.sub(
                                    _sci_suffix_skeleton,
                                    _RAT_SUFFIX.sub(
                                        _rat_suffix_skeleton,
                                        _SCI_PREFIX.sub(
                                            _sci_prefix_skeleton,
                                            _RAT_PREFIX.sub(
                                                _rat_prefix_skeleton,
                                                _OPERAND_PER_COUNT.sub(
                                                    _operand_per_count_skeleton,
                                                    _SCI_DENOMINATOR.sub(
                                                        _sci_denominator_skeleton,
                                                        _SCI_MIXED.sub(
                                                            _sci_mixed_skeleton,
                                                            text)))))))))))))
        if folded == text:
            break
        text = folded
    # 22:14: hex floats claimed above, before number
    # words, so the exact value flows through count
    # phrases, digit scale, fractions, and percent like
    # its plain spelling (0x1.8p1 dozen = 36,
    # 0x1.8p1 thousand = 3000, 0x1.8p1% = 0.03).
    # 22:44: prefix Arabic percent signs claim their number
    # before number words (digit forms flow through count
    # phrases and digit scale like their plain value) and
    # again after (word forms the words pass just folded to
    # digits: the sign before "three" / "a dozen" claims
    # the 3 / 12 it leaves behind). 23:44: the ASCII
    # %/permille/per-ten-thousand signs claim the same way,
    # modulo-guarded in the skeleton.
    text = _PREFIX_ARABIC_PERCENT.sub(
        _prefix_arabic_percent_skeleton, text)
    # 08:44 Dec 20: a count unit right after a
    # composition tail (one third percent dozen,
    # one third thousand dozen, 50 percent dozen,
    # 1/2% dozen) folds bare in the number-words
    # pass (dozen -> 12) before any composition can
    # claim it, so the chain stayed piecewise even
    # once the rational token stayed rational.
    # Protect such a unit (only where a number or
    # spelled fraction precedes the tail, so a bare
    # percent dozen keeps its existing fold) through
    # the words pass and restore it for the rational
    # compositions below / the late count pass; a
    # literal digit or spelled cardinal after the
    # tail is not protected and stays distinct.
    _protected_units = []
    text = text.replace("\ue030", "").replace(
        "\ue031", "").replace(
        "\ue032", "").replace("\ue033", "").replace(
        "\ue034", "").replace("\ue035", "")

    def _protect_count_unit(match):
        # 08:44 Dec 21: a scale-headed chain
        # percent tail (480 per thousand
        # dozen%) is a divisor, not a composing
        # tail -- the coefficient-headed form
        # already divided (per a thousand
        # dozen%, per one thousand dozen%, per
        # 1 thousand dozen%, per minus thousand
        # dozen% are all 4, per hundred dozen%
        # is 40, per thousand thousand% is
        # 0.048, per thousand dozen/2 is 0.08),
        # but the count unit after the scale
        # word protected here, so the words
        # pass claimed only per thousand and
        # the rest folded piecewise (480 per
        # thousand dozen% folded to 0.0576, per
        # thousand pair% to 0.0096, per million
        # dozen% to 0.0000576, permille /
        # permyriad signs and a composing/rate
        # tail likewise; probe: all 42 gate
        # trials accepted, blocked member
        # submitted). Refusing the protection
        # leaves the chain for the words pass,
        # which claims it as the exact divisor
        # sentinel as it claims the coefficient
        # form; a composing tail after the sign
        # protects marked below. A percent word
        # or spaced sign (the quotient-percent
        # reading), a plural or lookalike stem,
        # a count-headed chain (per dozen
        # thousand%), and no sign stay distinct.
        if re.fullmatch(
                r"(?:parts?[ \-_]*)?per[ \-_]*"
                r"(?:thousand|million|billion"
                r"|trillion|quadrillion)",
                match.group("tail")) and re.match(
                r"(?:baker|small|great|dozen"
                r"|gross|score|pair|century"
                r"|myriad)(?![0-9a-z])",
                match.group("unit")) and \
                match.string[match.end("unit"):
                             match.end("unit") + 1] \
                in ("%", "\u066a", "\u2030",
                    "\u2031"):
            return match.group(0)
        # 15:14: a scale word protects only
        # after a percent/permille/permyriad
        # word (either spelling); after any
        # other tail it keeps its existing
        # fold.
        # 16:14 Dec 20: a percent-sign scale
        # tail claims the same protection --
        # the percent word already composed
        # (50 percent thousand is 500, 50
        # permille thousand is 50), the sign
        # already composed with a count unit
        # (50% dozen is 6), and the plain
        # composition composes (0.5 thousand
        # is 500) -- but a scale word after a
        # percent / permille /
        # per-ten-thousand sign was never
        # protected, so it folded bare: 50%
        # thousand never matched 500, the
        # permille sign form was not 50, the
        # per-ten-thousand sign form was not
        # 5, the Arabic percent sign form was
        # not 500, 50% million was not
        # 500000, and 12.5% thousand was not
        # 125 (probe: all 36 gate trials
        # accepted, blocked member
        # submitted). A plural/lookalike stem
        # (thousands, thousandx), a
        # denominator word (thousandth), a
        # tab/underscore/comma join, a joined
        # lookalike, a doubled sign, an
        # article, and a bare sign with no
        # number stay distinct; a
        # per-divisor sign keeps its divisor
        # claim (480 per 2% thousand is 24).
        # 16:44 Dec 20: a ppt/ppm/ppb scale
        # tail claims the same protection --
        # the abbreviation already folds alone
        # (500 ppt is 0.5, 500 ppm is 0.0005,
        # 500 ppb is 0.0000005), it already
        # composes with a count unit (500 ppt
        # dozen is 6, 500 ppm dozen is
        # 0.006), the percent sign already
        # composes with a scale word (50%
        # thousand is 500), and the plain
        # composition composes (0.5 thousand
        # is 500) -- but a scale word after
        # ppt/ppm/ppb was never protected, so
        # it folded bare: 500 ppt thousand
        # never matched 500, 500 ppm thousand
        # was not 0.5, 500 ppb thousand was
        # not 0.0005, 500 ppt million was not
        # 500000, 500 ppm million was not
        # 500, and 12.5 ppt thousand was not
        # 12.5 (probe: all 36 gate trials
        # accepted, blocked member
        # submitted). A plural/lookalike stem
        # (thousands, thousandx, pptx), a
        # denominator word (thousandth), a
        # tab/underscore/comma join, a joined
        # lookalike, a doubled abbreviation,
        # an article, and a bare abbreviation
        # with no number stay distinct.
        # 17:14 Dec 20: a spelled parts-per
        # scale tail claims the same
        # protection -- the spelled form
        # already folds alone (500 parts per
        # thousand is 0.5, 500 parts per
        # million is 0.0005, 500 parts per
        # billion is 0.0000005), it already
        # composes with a count unit (500
        # parts per thousand dozen is 6), the
        # abbreviation already composes with
        # a scale word (500 ppt thousand is
        # 500), and the plain composition
        # composes (0.5 thousand is 500) --
        # but a scale word after the spelled
        # parts-per form was never protected,
        # so the two scale words merged into
        # one bigger denominator: 500 parts
        # per thousand thousand folded as
        # parts per million (0.0005), never
        # 500, 500 parts per million
        # thousand was not 0.5, 500 parts per
        # billion thousand was not 0.0005,
        # 500 parts per thousand million was
        # not 500000, 500 parts per million
        # million was not 500, and 12.5 parts
        # per thousand thousand was not 12.5
        # (probe: all 36 gate trials
        # accepted, blocked member
        # submitted). A plural/lookalike stem
        # (thousands, thousandx, partsx), a
        # tab/underscore/comma join, a joined
        # lookalike, an article, and a bare
        # spelled form with no number stay
        # distinct; a count-unit or hundred
        # denominator (parts per pair
        # thousand, parts per hundred
        # thousand) and the bare per spelling
        # (480 per thousand hundred is the
        # compound divisor 0.0048, never the
        # quotient composition) keep their
        # existing fold.
        # 17:44 Dec 20: a scale word after a
        # spelled parts-per count-unit
        # denominator claims the same
        # protection -- the spelled form
        # already folds alone with those
        # denominators (500 parts per pair is
        # 250, 500 parts per score is 25, 500
        # parts per century is 5), a scale
        # word after the spelled thousand
        # form already composes (500 parts per
        # thousand thousand is 500 since
        # 17:14), and the plain composition
        # composes (250 thousand is 250000) --
        # but a scale word after a count-unit
        # denominator was never protected, so
        # it folded bare: 500 parts per pair
        # thousand stayed 250-thousand, never
        # 250000, 500 parts per score thousand
        # was not 25000, 500 parts per century
        # million was not 5000000, 500 parts
        # per pair million was not 250000000,
        # 480 parts per dozen thousand was not
        # 40000, and 12.5 parts per pair
        # thousand was not 6250 (probe: all 36
        # gate trials accepted, blocked member
        # submitted). A plural denominator
        # (pairs -- it does not fold alone), a
        # plural/lookalike stem (thousands,
        # thousandx, partsx, pairx), a
        # tab/underscore/comma join, a joined
        # lookalike, an article, and a bare
        # spelled form with no number stay
        # distinct; a myriad denominator (500
        # parts per myriad does not fold
        # alone), a hundred denominator (500
        # parts per hundred thousand is
        # already the exact compound divisor
        # 0.005, never the composition), and
        # the bare per spelling (500 per pair
        # thousand) keep their existing fold.
        # 20:14 Dec 20: a scale word after a
        # spelled parts-per myriad denominator
        # claims the same protection -- the bare
        # per spelling already folds and composes
        # (500 per myriad is 0.05, 500 per myriad
        # thousand is 50, 500 permyriad thousand
        # is 50), the spelled parts-per form
        # already folds and composes with the
        # other denominators (500 parts per
        # thousand thousand is 500, 500 parts
        # per century thousand is 5000), and the
        # plain composition composes (0.05
        # thousand is 50) -- but myriad was in
        # neither the per-scale denominator list
        # nor the protection list below, so the
        # spelled form never folded at all: 500
        # parts per myriad stayed spelled, never
        # 0.05, 500 parts per myriad thousand
        # was not 50, 1000 parts per myriad
        # thousand was not 100, 250 parts per
        # myriad thousand was not 25, 500 parts
        # per myriad million was not 50000, 500
        # parts per myriad hundred was not 5,
        # and 12.5 parts per myriad thousand was
        # not 1.25 (probe: all 36 gate trials
        # accepted, blocked member submitted).
        # A plural/lookalike stem (myriadx,
        # partsx, thousands, thousandx), a
        # tab/underscore/comma join, an article,
        # and a bare spelled form with no number
        # stay distinct; parts per cent/mille
        # (500 parts per cent, 500 parts per
        # mille) and a second composing tail
        # stay residual.
        # 20:44 Dec 20: parts per cent/mille
        # claim the same protection -- the bare
        # spellings already fold and compose
        # (500 per cent is 5, 500 percent is 5,
        # 500 per mille is 0.5, 500 permille is
        # 0.5, 500 per cent thousand is 5000,
        # 500 per mille thousand is 500), the
        # spelled parts-per form already folds
        # and composes with the other
        # denominators (500 parts per hundred
        # is 5, 500 parts per thousand is 0.5,
        # 500 parts per myriad thousand is 50),
        # and the plain values compose -- but
        # cent/mille were in neither the
        # per-scale denominator list nor the
        # protection lists, so the spelled form
        # never folded at all: 500 parts per
        # cent stayed spelled, never 5, 500
        # parts per mille was not 0.5, 1000
        # parts per cent was not 10, 250 parts
        # per mille was not 0.25, 500 parts per
        # cent thousand was not 5000, and 500
        # parts per mille thousand was not 500
        # (probe: all 36 gate trials accepted,
        # blocked member submitted). A
        # plural/lookalike stem (centx, center,
        # centum, percentile, millex,
        # milleage, partsx, thousands,
        # thousandx), a tab/underscore/comma
        # join, an article, and a bare spelled
        # form with no number stay distinct; a
        # per-fraction divisor with a
        # scale-word numerator, a composing
        # count-unit divisor percent tail, and
        # a second composing tail stay
        # residual.
        # 21:14 Dec 20: a second composing
        # tail claims the same protection --
        # one composing tail already folds and
        # composes (500 parts per cent
        # thousand is 5000, 500 percent
        # thousand is 5000, 50% thousand is
        # 500, 500 ppt thousand is 500, 500
        # percent dozen is 60), and the plain
        # values already chain (5 thousand
        # thousand is 5000000, 5 dozen dozen
        # is 720) -- but protection claimed
        # only ONE composing unit after the
        # tail, so the second folded bare:
        # 500 parts per cent thousand
        # thousand stayed 5000-1000, never
        # 5000000, 500 parts per mille
        # thousand thousand was not 500000,
        # 500 percent thousand thousand was
        # not 5000000, 50% thousand thousand
        # was not 500000, 500 percent dozen
        # dozen was not 720, and 500 percent
        # thousand dozen was not 60000
        # (probe: all 36 gate trials accepted,
        # blocked member submitted). The
        # whole adjacent chain of composing
        # units now protects together (the
        # first-unit guard below is unchanged,
        # so a bare scale tail still refuses);
        # a plural/lookalike stem (thousands,
        # thousandx, dozens), a denominator
        # word (thousandth), a
        # tab/underscore/comma join, an
        # article, and a bare tail with no
        # number stay distinct; a
        # per-fraction divisor with a
        # scale-word numerator and a
        # composing count-unit divisor
        # percent tail stay residual.
        # 09:14 Dec 21: a composing tail after
        # a slash denominator in a count-unit
        # chain (480 per dozen dozen%/2 dozen,
        # per dozen dozen%/2 thousand) binds
        # the divisor, as the coefficient /
        # single-unit / scale-headed / digit
        # forms already leave it; the tail
        # protects marked below for
        # _PER_COUNT_UNIT, scale tails
        # included, instead of folding bare
        # or rescaling the quotient.
        _slash_chain_tail = re.fullmatch(
            r"(?:parts?[ \-_]*)?per[ \-_]+"
            r"(?:baker['\u2019]?s?[ \-_]*dozen"
            r"|(?:small|great)[ \-_]*gross"
            r"|dozen|gross|score|pair|century)"
            r"(?:[ \-_]+(?:baker['\u2019]?s?"
            r"[ \-_]*dozen|(?:small|great)"
            r"[ \-_]*gross|dozen|gross|score"
            r"|pair|century))+"
            r"[%\u066a\u2030\u2031][ ]*"
            r"[/\u2044\u2215\u00f7][ ]*"
            r"[+\-\u2212]?(?:[0-9]{1,3}"
            r"(?:[, '_][0-9]{3})+(?:\.[0-9]+)?"
            r"|[0-9]+(?:\.[0-9]+)?|\.[0-9]+)",
            match.group("tail")) is not None
        if _slash_chain_tail:
            # A zero denominator, a slash chain
            # after the tail, or an attached
            # sign after the tail stays
            # piecewise, as the digit form
            # leaves it; do not protect.
            _den = re.search(
                r"[/\u2044\u2215\u00f7][ ]*"
                r"([+\-\u2212]?(?:[0-9]{1,3}"
                r"(?:[, '_][0-9]{3})+"
                r"(?:\.[0-9]+)?|[0-9]+"
                r"(?:\.[0-9]+)?|\.[0-9]+))$",
                match.group("tail"))
            if _den is not None and not Fraction(
                    re.sub(r"[, '_]", "",
                           _den.group(1)).replace(
                               "\u2212", "-")):
                return match.group(0)
            if re.match(
                    r"(?:[%\u066a\u2030\u2031]"
                    r"|[ ]*[/\u2044\u2215\u00f7]"
                    r"[ ]*[+\-\u2212]?[0-9.])",
                    match.string[match.end():]):
                return match.group(0)
        _first_unit = re.match(
            r"baker['\u2019]?s?[ \-]*dozen"
            r"|(?:small|great)[ \-]*gross"
            r"|[a-z]+", match.group("unit"))
        if not _slash_chain_tail and \
                _first_unit.group(0) in (
                "hundred", "thousand", "million",
                "billion", "trillion",
                "quadrillion") and re.fullmatch(
                r"(?:percent|per[ \-]+cent"
                r"|permille|per[ \-]+mille"
                r"|permyriad|per[ \-]+myriad)s?"
                r"|[%\u066a\u2030\u2031]"
                r"|ppt|ppm|ppb"
                r"|parts?[ \-]*per[ \-]*"
                r"(?:(?:thousand|million|billion"
                r"|trillion|quadrillion|myriad"
                r"|cent|mille)s?"
                r"|pair|dozen|gross|score"
                r"|century"
                r"|baker['\u2019]?s?[ \-]*dozen"
                r"|(?:small|great)[ \-]*gross)",
                match.group("tail")) is None:
            return match.group(0)
        before = match.string[:match.start("tail")]
        # 06:14 Dec 21: an underscore / apostrophe-
        # grouped coefficient chain divisor claims
        # too (480 per 1_000 thousand dozen is
        # 0.00004, per 1'000 thousand dozen the
        # same, per 1_000th hundred dozen is
        # 0.0004), as the plain chain folds
        # (1_000 thousand dozen is 12000000), the
        # comma/space-grouped chain divisor
        # divides since 05:44 (480 per 1,000
        # thousand dozen, per 1 000th hundred
        # dozen), and a grouped divisor without
        # the chain divides (480 per 1_000
        # thousand, per 1_000 dozen, per 1_000th
        # hundred) -- but the per-divisor guards
        # below did not admit _ or ' in the
        # divisor phrase, so the chain unit was
        # protected here and rescaled the
        # quotient instead (480 per 1_000
        # thousand dozen folded to 0.00576, per
        # 1_000th hundred dozen to 0.0576, signed
        # and percent/rate/slash tails likewise;
        # probe: 36 of 42 gate trials accepted,
        # the count head already dividing,
        # blocked member submitted). Admitting
        # the grouping characters in those guards
        # leaves the unit for the divisor claim
        # in _fold_number_words, which already
        # parses the grouped coefficient exactly.
        # A malformed group (1_00, 1__000, 3_6 --
        # not a thousands group, as 3_6 alone is
        # not 36), a zero head, a double sign, a
        # modulo lookalike, an underscore /
        # double-space / tab chain or first-scale
        # join, a hyphen tail after a scale head,
        # a plural stem, and no numerator stay
        # distinct, as the comma forms leave
        # them.
        # A tail inside a per-divisor phrase (480 per
        # 2 hundred dozen, 480 per one third percent
        # dozen) binds the divisor, not the whole
        # quotient; protecting the unit there would
        # rescale the quotient instead (28.8, never
        # the divisor reading), so those keep their
        # existing piecewise fold. A per-count or
        # per-scale tail is a composition on the
        # numerator and still protects (one third per
        # pair dozen, 1/3 per pair percent dozen).
        # 13:44: a sign inside the per-divisor
        # phrase (per +2% dozen, per thousand%
        # dozen) binds the composing unit to the
        # divisor in the words pass; protecting
        # it would rescale the quotient instead.
        if re.search(
                r"\bper[ \-]+[0-9a-z/.,+'_\- ]*"
                r"[%ª‰‱][0-9a-z/.,'%_ª‰‱ \-]*$",
                before) or (
                match.group("tail")[:1]
                in "%ª‰‱"
                and re.search(
                    r"\bper[ \-]+"
                    r"[0-9a-z/.,+'_\- ]*$",
                    before)):
            # 08:14 Dec 21: except a bare
            # composing count-unit chain
            # divisor with the percent sign
            # (480 per dozen dozen% dozen):
            # the tail unit binds the divisor
            # in _PER_COUNT_UNIT, so protect
            # it through the words pass
            # instead of letting it fold bare
            # to a digit remainder. A myriad
            # tail keeps its per-myriad
            # reading and is not protected.
            if not (
                    match.group("tail")[:1]
                    in "%ª‰‱"
                    and "myriad" not in re.findall(
                        r"[a-z]+",
                        match.group("unit"))
                    and re.search(
                        r"\bper[ \-_]+"
                        r"(?:baker['\u2019]?s?"
                        r"[ \-_]*dozen"
                        r"|(?:small|great)"
                        r"[ \-_]*gross|dozen"
                        r"|gross|score|pair"
                        r"|century)"
                        r"(?:[ \-_]+"
                        r"(?:baker['\u2019]?s?"
                        r"[ \-_]*dozen"
                        r"|(?:small|great)"
                        r"[ \-_]*gross|dozen"
                        r"|gross|score|pair"
                        r"|century))+$",
                        before)):
                return match.group(0)
        # 14:14: a per-cent / per-mille /
        # per-myriad tail inside an unsigned
        # plain-digit per divisor (480 per 2
        # per cent dozen) binds its composing
        # unit to the divisor in the words
        # pass, like the percent spelling;
        # protecting it rescaled the quotient
        # instead and hid the unit from the
        # divisor claim. Other divisor forms
        # keep the protection (480 per two
        # per cent dozen is 28.8, percent of
        # the quotient composed), as do
        # per-count / per-scale numerator
        # tails (one third per pair dozen).
        # 14:44 Dec 20: the joined spelling in
        # every other divisor form claims the
        # same protection the spaced spelling
        # already had -- percent of the quotient
        # composed (480 per two per cent dozen
        # is 28.8, 480 per minus 2 per cent
        # dozen is 28.8 in magnitude, 480 per
        # 1/2 per cent dozen is 115.2) -- but
        # the joined word was refused here, so
        # its composing count unit folded bare
        # and the whole tail stayed piecewise:
        # 480 per two percent dozen never
        # matched 28.8, 480 per minus 2 percent
        # dozen was not 28.8, 480 per 1/2
        # percent dozen was not 115.2, 480 per
        # two permille dozen was not 2.88, and
        # 480 per half percent dozen was not
        # 115.2 (probe: all 36 gate trials
        # accepted, blocked member submitted).
        # The unsigned plain-digit divisor
        # keeps the 14:14 divisor claim (480
        # per 2 percent dozen is 2000, never
        # the quotient composition), and a
        # plural / lookalike / denominator
        # word, a tab/underscore/comma join,
        # an article, and a zero divisor stay
        # distinct, as the spaced spelling
        # leaves them.
        # 15:14 Dec 20: a scale word after
        # the percent/permille/permyriad
        # word in either spelling claims the
        # same protection the count unit
        # had -- percent of the quotient
        # composed (480 per two percent
        # dozen is 28.8 since 14:44, 2.4
        # thousand is 2400) -- but the scale
        # word was never protected, so it
        # folded bare or stayed a word and
        # the tail stayed piecewise: 480 per
        # two percent thousand never matched
        # 2400, 480 per two per cent
        # thousand was not 2400, 480 per
        # minus 2 percent thousand was not
        # 2400, 480 per 1/2 percent thousand
        # was not 9600, 480 per two permille
        # thousand was not 240, and 480 per
        # half percent thousand was not 9600
        # (probe: all 36 gate trials
        # accepted, blocked member
        # submitted). The unsigned plain
        # divisor keeps its divisor claim
        # (480 per 2 percent thousand is 24,
        # 480 per 2 per cent thousand is
        # 24); a scale word after any other
        # tail, a plural/lookalike stem
        # (thousands, thousandx), a
        # denominator word (thousandth), a
        # tab/underscore/comma join, an
        # article, and a zero divisor stay
        # distinct.
        # 18:14 Dec 20: a composing count/scale
        # word after ppt/ppm/ppb in a per-divisor
        # phrase claims the same protection the
        # percent/permille word had -- the ppt
        # quotient already folds alone after those
        # divisors (480 per two ppt is 0.24, 480
        # per dozen ppt is 0.04, 480 per hundred
        # ppt is 0.0048), the word already
        # composes there (480 per two permille
        # thousand is 240, 480 per two permille
        # dozen is 2.88), a plain ppt scale tail
        # already composes (500 ppt thousand is
        # 500 since 16:44), and the plain
        # composition composes (0.24 thousand is
        # 240) -- but the abbreviation was never
        # treated as a joined rate word here, so
        # the composing word folded bare: 480 per
        # two ppt thousand stayed 0.24-1000, never
        # 240, 480 per two ppm thousand was not
        # 0.24, 480 per five ppt thousand was not
        # 96, 480 per dozen ppt thousand was not
        # 40, 480 per hundred ppt thousand was
        # not 4.8, and 480 per 1/2 ppt thousand
        # was not 960 (probe: all 36 gate trials
        # accepted, blocked member submitted). A
        # count-unit divisor ending (dozen, pair,
        # score, century, gross, myriad) claims
        # the same ending recognition for the
        # abbreviation tail only. The unsigned
        # plain-digit divisor keeps binding ppt
        # to the divisor (480 per 2 ppt folds the
        # divisor to 0.002, piecewise) and stays
        # residual; a plural/lookalike stem
        # (ppts, thousands, thousandx), a
        # denominator word (thousandth), a
        # tab/underscore/comma join, a joined
        # lookalike, a doubled abbreviation, an
        # article, and a zero divisor stay
        # distinct.
        # 18:44 Dec 20: a composing count/scale
        # word after the percent/permille/
        # permyriad word following a count-unit
        # divisor ending claims the same ending
        # recognition the ppt abbreviation had
        # since 18:14 -- the percent quotient
        # already folds alone after those
        # divisors (480 per dozen percent is
        # 0.4), the word already composes after
        # other divisors (480 per two percent
        # thousand is 2400, 480 per hundred
        # percent thousand is 48), the ppt
        # abbreviation already composes there
        # (480 per dozen ppt thousand is 40),
        # and the plain composition composes
        # (0.4 thousand is 400) -- but the
        # count-unit ending was recognized for
        # the abbreviation tail only, so the
        # composing word folded bare: 480 per
        # dozen percent thousand stayed
        # 0.4-thousand, never 400, 480 per pair
        # percent thousand was not 2400, 480
        # per score percent thousand was not
        # 240, 480 per century percent thousand
        # was not 48, 480 per dozen permille
        # thousand was not 40, and 480 per
        # dozen per cent thousand was not 400
        # (probe: all 36 gate trials accepted,
        # blocked member submitted). A plural/
        # lookalike stem (percentx, thousands,
        # thousandx), a denominator word
        # (thousandth), a tab/underscore/comma
        # join, a joined lookalike, a doubled
        # rate word, an article, a bare form
        # with no number, and a zero divisor
        # stay distinct; the unsigned plain-
        # digit per-divisor ppt tail and a
        # spelled parts-per myriad scale tail
        # stay residual.
        unsigned_plain = re.search(
            r"\bper[ \-]+\.?[0-9]"
            r"[0-9 ,._']*$", before) is not None
        rate_tail = re.fullmatch(
            r"per[ \-]+(?:cent|mille|myriad)s?",
            match.group("tail")) is not None \
            and unsigned_plain
        # A hyphen joining the plain divisor to
        # the joined word (480 per 2-percent
        # dozen is 2000) is still the unsigned
        # plain form, never the quotient
        # composition.
        joined_rate = re.fullmatch(
            r"(?:percent|permille|permyriad)s?"
            r"|ppt|ppm|ppb",
            match.group("tail")) is not None \
            and re.search(
                r"\bper[ \-]+\.?[0-9]"
                r"[0-9 ,._']*[ \-]*$",
                before) is None
        if (rate_tail or (not joined_rate
                and not match.group(
                "tail").startswith(
                ("per ", "per-", "parts")))) \
                and re.search(
                r"\bper[ \-]+"
                r"(?!(?:pair|dozen|gross|score|century"
                r"|myriad|thousand|million|billion"
                r"|trillion|quadrillion|cent|mille)\b)"
                r"[0-9a-z/.,'%_ª‰‱ \-]*$",
                before):
            return match.group(0)
        # 15:44 Dec 20: an ordinal divisor
        # composing tail claims the same
        # protection -- percent of the quotient
        # composed (480 per second percent is
        # 2.4, 480 per two percent dozen is
        # 28.8, 480 per third percent dozen is
        # 19.2) -- but an ordinal that is not a
        # denominator word (first, second,
        # eleventh, twenty-first, hundredth) or
        # a digit ordinal (2nd) was not
        # recognized before the percent word,
        # so the composing unit/scale word was
        # never protected and folded bare: 480
        # per second percent dozen never
        # matched 28.8, 480 per second per cent
        # dozen was not 28.8, 480 per second
        # percent thousand was not 2400, 480
        # per first percent dozen was not 57.6,
        # 480 per 2nd percent dozen was not
        # 28.8, and 480 per second permille
        # dozen was not 2.88 (probe: all 36
        # gate trials accepted, blocked member
        # submitted). The unsigned plain-digit
        # divisor keeps its divisor claim (480
        # per 2 percent dozen is 2000, 480 per
        # 2 percent thousand is 24); a plural/
        # lookalike stem (dozens, dozenx), a
        # denominator word (thousandth, third,
        # half), a tab/underscore/comma join,
        # an article, and a zero ordinal
        # (zeroth, 0th) stay distinct.
        if not re.search(
                r"(?:[0-9%\u066a\u2030\u2031]"
                r"|\b(?:zero|one|two|three|four|five"
                r"|six|seven|eight|nine|ten|eleven"
                r"|twelve|thirteen|fourteen|fifteen"
                r"|sixteen|seventeen|eighteen|nineteen"
                r"|twenty|thirty|forty|fifty|sixty"
                r"|seventy|eighty|ninety|hundred"
                r"|thousand|million|billion|trillion"
                r"|quadrillion|half|halves|third|thirds"
                r"|quarter|quarters|fourth|fourths"
                r"|fifth|fifths|sixth|sixths|seventh"
                r"|sevenths|eighth|eighths|ninth|ninths"
                r"|tenth|tenths|percent|permille"
                r"|permyriad|ppt|ppm|ppb|a|an)"
                r"|\b(?:first|second|eleventh|twelfth"
                r"|thirteenth|fourteenth|fifteenth"
                r"|sixteenth|seventeenth|eighteenth"
                r"|nineteenth|twentieth|thirtieth"
                r"|fortieth|fiftieth|sixtieth"
                r"|seventieth|eightieth|ninetieth"
                r"|hundredth|thousandth|millionth"
                r"|billionth|trillionth"
                r"|quadrillionth)(?:s|ly)?"
                r"|\b(?=[0-9,._']*[1-9])[0-9]"
                r"[0-9,._']*(?:st|nd|rd|th)(?:s|ly)?)"
                r"[ \-]*$",
                before) and not (
                re.fullmatch(
                    r"ppt|ppm|ppb"
                    r"|(?:percent|per[ \-]+cent"
                    r"|permille|per[ \-]+mille"
                    r"|permyriad|per[ \-]+myriad)s?",
                    match.group("tail")) is not None
                and re.search(
                    r"\b(?:dozen|gross|score|pair"
                    r"|century|myriad)[ \-]*$",
                    before)):
            return match.group(0)
        if match.group("tail").rstrip()[-1:] \
                in "%ª‰‱" and "myriad" in \
                re.findall(r"[a-z]+",
                           match.group("unit")):
            # 08:14 Dec 21: a myriad composing
            # tail keeps its per-myriad
            # reading, never the divisor
            # claim. 09:14 Dec 21: after a
            # slash denominator the tail ends
            # in the denominator digit, not
            # the sign, and the digit form
            # binds myriad to the divisor
            # (480 per gross%/2 myriad), so
            # that form protects marked.
            return match.group(0)
        unit = match.group("unit")
        # 08:14 Dec 21: a whole-phrase bare
        # chain percent tail restores marked
        # (\ue034..\ue035) so _PER_COUNT_UNIT
        # claims it with the divisor, even
        # when the words pass already claimed
        # the chain as a sentinel divisor.
        # 09:14 Dec 21: the same marked
        # restore for a composing tail after
        # a slash denominator in the chain.
        _protected_units.append((unit, bool(
            re.fullmatch(
                r"(?:parts?[ \-_]*)?per"
                r"[ \-_]+(?:(?:thousand|million"
                r"|billion|trillion|quadrillion)"
                r"[ \-_]+(?:baker['\u2019]?s?"
                r"[ \-_]*dozen|(?:small|great)"
                r"[ \-_]*gross|dozen|gross|score"
                r"|pair|century|myriad)"
                r"(?:[ \-_]+(?:baker['\u2019]?s?"
                r"[ \-_]*dozen|(?:small|great)"
                r"[ \-_]*gross|dozen|gross|score"
                r"|pair|century|myriad))*"
                r"|(?:baker['\u2019]?s?"
                r"[ \-_]*dozen|(?:small|great)"
                r"[ \-_]*gross|dozen|gross"
                r"|score|pair|century)"
                r"(?:[ \-_]+(?:baker['\u2019]?s?"
                r"[ \-_]*dozen|(?:small|great)"
                r"[ \-_]*gross|dozen|gross"
                r"|score|pair|century))+)"
                r"[%\u066a\u2030\u2031]"
                r"(?:[ ]*[/\u2044\u2215\u00f7][ ]*"
                r"[+\-\u2212]?(?:[0-9]{1,3}"
                r"(?:[, '_][0-9]{3})+"
                r"(?:\.[0-9]+)?|[0-9]+"
                r"(?:\.[0-9]+)?|\.[0-9]+))?",
                match.group("tail")))))
        return (match.group("tail") + match.group("gap")
                + "\ue030"
                + str(len(_protected_units) - 1)
                + "\ue031")

    text = re.sub(
        # 08:14 Dec 21: a bare composing
        # count-unit chain divisor with an
        # attached percent sign and a
        # composing tail (480 per dozen
        # dozen% dozen) matches whole here,
        # before the per-count tail below
        # can consume the chain and skip
        # the percent tail; the unit
        # protects for _PER_COUNT_UNIT.
        # 09:14 Dec 21: the count-chain
        # branch also carries a slash
        # denominator after the sign, so a
        # composing tail after the
        # denominator (480 per dozen
        # dozen%/2 dozen) protects whole.
        r"(?P<tail>(?:parts?[ \-_]*)?per"
        r"[ \-_]+(?:(?:thousand|million"
        r"|billion|trillion|quadrillion)"
        r"[ \-_]+(?:baker['\u2019]?s?"
        r"[ \-_]*dozen|(?:small|great)"
        r"[ \-_]*gross|dozen|gross|score"
        r"|pair|century|myriad)"
        r"(?:[ \-_]+(?:baker['\u2019]?s?"
        r"[ \-_]*dozen|(?:small|great)"
        r"[ \-_]*gross|dozen|gross|score"
        r"|pair|century|myriad))*"
        r"[%\u066a\u2030\u2031]"
        r"|(?:baker['\u2019]?s?"
        r"[ \-_]*dozen|(?:small|great)"
        r"[ \-_]*gross|dozen|gross|score"
        r"|pair|century)"
        r"(?:[ \-_]+(?:baker['\u2019]?s?"
        r"[ \-_]*dozen|(?:small|great)"
        r"[ \-_]*gross|dozen|gross|score"
        r"|pair|century))+"
        r"[%\u066a\u2030\u2031]"
        r"(?:[ ]*[/\u2044\u2215\u00f7][ ]*"
        r"[+\-\u2212]?(?:[0-9]{1,3}"
        r"(?:[, '_][0-9]{3})+(?:\.[0-9]+)?"
        r"|[0-9]+(?:\.[0-9]+)?|\.[0-9]+))?)"
        r"|[%\u066a\u2030\u2031]"
        r"|(?:percent|per[ \-]+cent|permille"
        r"|per[ \-]+mille|permyriad"
        r"|per[ \-]+myriad)s?"
        r"|hundred|thousand|million|billion"
        r"|trillion|quadrillion|ppt|ppm|ppb"
        r"|(?:parts?[ \-]*)?per[ \-]*"
        r"(?:thousand|million|billion|trillion"
        r"|quadrillion|pair|dozen|gross|score"
        r"|century|myriad|cent|mille"
        r"|baker['\u2019]?s?[ \-]*dozen"
        r"|(?:small|great)[ \-]*gross)s?)"
        r"(?P<gap>[ \-]+)"
        # 21:14 Dec 20: the composing unit is
        # a chain -- every adjacent count/scale
        # unit after the tail protects together,
        # so a second composing tail composes
        # instead of folding bare.
        r"(?P<unit>(?:" + _SCI_COUNT_UNIT
        + r"|hundred|thousand|million|billion"
        r"|trillion|quadrillion)"
        r"(?:[ \-]+(?:" + _SCI_COUNT_UNIT
        + r"|hundred|thousand|million|billion"
        r"|trillion|quadrillion))*)"
        r"(?![0-9a-z])",
        _protect_count_unit, text)
    text = _fold_number_words(text)
    if _protected_units:
        def _restore_unit(m):
            if int(m.group(1)) >= len(_protected_units):
                return m.group(0)
            unit, _marked_tail = _protected_units[
                int(m.group(1))]
            # 15:14: a protected scale word
            # restores marked, so the late
            # scale pass claims only it.
            # 21:14 Dec 20: every scale word in
            # a protected composing chain marks
            # the same way; count units in the
            # chain restore plain for the late
            # count pass.
            restored = re.sub(
                r"\b(hundred|thousand|million"
                r"|billion|trillion|quadrillion)\b",
                "\ue032\\1\ue033", unit)
            if _marked_tail:
                return ("\ue034" + restored
                        + "\ue035")
            return restored
        text = re.sub(
            r"\ue030([0-9]+)\ue031",
            _restore_unit, text)
    # 07:44 Dec 20: a spelled fraction claimed the
    # rational token in the words pass above, after
    # the composition loop already ran, so the
    # rational compositions run once more here --
    # percent/permille/per-scale/per-count/scale/
    # prefix/slash and a spelled per-divisor rescale
    # it exactly (one third percent is 1/300, one
    # third per pair is 1/6, one seventh thousand
    # is 1000/7), instead of rescaling the float
    # skeleton the words pass used to emit. 08:44
    # Dec 20: a composition landing in range stays
    # the rational token (see _rat_rescaled), so a
    # chained second composition claims too (one
    # third percent dozen is 0.04), as the plain
    # spelling does since this cycle. 09:14 Dec 20:
    # a plain/scale quotient token from the first
    # loop (1000/3 per two, 1 thousand/3 per two)
    # and a decimal token (1/3 dozen per two,
    # 1e1000 per two) rescale over the spelled
    # per-divisor here too -- the words pass now
    # recognizes a sentinel numerator, so it emits
    # the exact divisor instead of a literal per 2.
    # 08:14 Dec 20: a spelled or bare scale
    # coefficient folds to plain digits in the words
    # pass (one thousand/3% -> 1000/3%, thousand/3%
    # likewise), after the first composition loop,
    # so the denominator pass runs once more here
    # and claims that quotient token before the
    # rational compositions rescale it; its
    # whole/per-divisor guard keeps that plain
    # precedence exactly.
    # 21:44 Dec 20: the per-fraction unit
    # numerator claim runs once more here, so a
    # spelled numerator the words pass folded to
    # digits claims too (five hundred per 1
    # thousand/3 is 1.5).
    for _ in range(8):
        text = _PER_FRACTION_UNIT.sub(
            _per_fraction_unit_skeleton, text)
        text = _SCI_DENOMINATOR.sub(
            _sci_denominator_skeleton, text)
        # 08:44: the decimal-sentinel compositions
        # run here too, so a spelled chain landing
        # terminating still chains (one third percent
        # dozen percent is 0.0004), as in the first
        # loop.
        folded = _SCI_FRACTION.sub(
            _sci_fraction_skeleton,
            _RAT_FRACTION.sub(
                _rat_fraction_skeleton,
                _SCI_COUNT.sub(
                    _sci_count_skeleton,
                    _RAT_COUNT.sub(
                        _rat_count_skeleton,
                        _SCI_PER_COUNT.sub(
                            _sci_per_count_skeleton,
                            _RAT_PER_COUNT.sub(
                                _rat_per_count_skeleton,
                                _SCI_PER_DIVISOR.sub(
                                    _sci_per_divisor_skeleton,
                                    _RAT_PER_DIVISOR.sub(
                                        _rat_per_divisor_skeleton,
                                        _SCI_SUFFIX.sub(
                                            _sci_suffix_skeleton,
                                            _RAT_SUFFIX.sub(
                                                _rat_suffix_skeleton,
                                                _SCI_PREFIX.sub(
                                                    _sci_prefix_skeleton,
                                                    _RAT_PREFIX.sub(
                                                        _rat_prefix_skeleton,
                                                        text))))))))))))
        if folded == text:
            break
        text = folded
    text = _PREFIX_ARABIC_PERCENT.sub(
        _prefix_arabic_percent_skeleton, text)
    # 21:44: grouped digit scale coefficient, after number
    # words, before ordinal suffixes can leave synthetic
    # digit tokens space-adjacent (see _GROUPED_DIGIT_SCALE).
    text = _GROUPED_DIGIT_SCALE.sub(
        _digit_scale_skeleton, text)
    # After number words, before digit-scale/thousands/
    # percent, so 1st thousand folds 1 thousand -> 1000,
    # 1,000th folds 1,000 -> 1000, and 50th percent folds
    # 50 percent -> 0.5.
    text = _ORDINAL_SUFFIX.sub(r"\1", text)
    for _ in range(4):
        folded = _DIGIT_SCALE.sub(_digit_scale_skeleton, text)
        if folded == text:
            break
        text = folded
    text = _THOUSANDS.sub(
        lambda m: re.sub(r"[ ,_']", "", m.group(1)), text)
    # After thousands, before scientific/fractions/percent, so
    # 0x1e3 folds as hex 483 (not 0x1000), 0x10/2 -> 8, and
    # 0x10% -> 0.16.
    text = _RADIX.sub(_radix_skeleton, text)
    # After thousands (1,000e3 -> 1000e3), before fractions and
    # percent, so 1e3/2 folds 1000/2 -> 500 (not 1e(3/2)) and
    # 1e3% folds 1000% -> 10 (not 1e0.03).
    text = _SCIENTIFIC.sub(_scientific_skeleton, text)
    # Before fractions, so 1 1/2 folds as the sum 1.5 (not
    # "1 0.5"); thousands/radix/scientific already folded, so
    # 1,000 1/2 -> 1000.5 and 0x1 1/2 -> 1.5.
    text = _MIXED.sub(_mixed_skeleton, text)
    text = _FRACTION.sub(_fraction_skeleton, text)
    # After mixed/fractions, before percent, so 1/2 per
    # pair folds 0.5 per pair -> 0.25 and the quotient
    # flows through percent (500 per pair percent ->
    # 250 percent -> 2.5, 500 per pair % -> 2.5). Runs
    # again after per-scale below for a percent /
    # permille / per-scale numerator (50% per pair ->
    # 0.5 per pair -> 0.25).
    text = _PER_COUNT_UNIT.sub(_per_count_unit_skeleton, text)
    # After fractions, so 1/2% folds 0.5% -> 0.005; thousands
    # already folded, so 1,000% -> 1000% -> 10.
    text = _PERCENT.sub(_percent_skeleton, text)
    # After mixed/fractions, so 1 1/2 percent -> 0.015 and
    # 1/2 percent -> 0.005.
    text = _PERCENT_WORD.sub(_percent_word_skeleton, text)
    # After mixed/fractions, so 1 1/2 permille -> 0.0015 and
    # 1/2 permille -> 0.0005.
    text = _PERMILLE_WORD.sub(_permille_word_skeleton, text)
    # After mixed/fractions, so 1/2 per million -> 0.0000005,
    # 1/2 ppt -> 0.0005, and five hundred per million /
    # five hundred ppt (number words already folded to 500)
    # -> 0.0005 / 0.5.
    text = _PER_SCALE_WORD.sub(_per_scale_word_skeleton, text)
    # Second per-count-unit run (09:14) for numerators
    # the passes above just folded (50% per pair, 50
    # percent per pair, 500 permille per pair, 500 per
    # million per pair); idempotent on a quotient.
    text = _PER_COUNT_UNIT.sub(_per_count_unit_skeleton, text)
    # 08:44 Dec 20: a protected count unit after a
    # composition tail (50 percent dozen, 1/2% dozen)
    # claims on the decimal the passes above leave,
    # and the compositions rerun so a further tail
    # chains too (50 percent dozen percent is 0.06).
    # 21:14 Dec 20: a protected composing chain
    # claims one unit per pass here, so the loop
    # runs 8 deep for a second/third tail.
    for _ in range(8):
        folded = _PER_COUNT_UNIT.sub(
            _per_count_unit_skeleton,
            _PER_SCALE_WORD.sub(
                _per_scale_word_skeleton,
                _PERMILLE_WORD.sub(
                    _permille_word_skeleton,
                    _PERCENT_WORD.sub(
                        _percent_word_skeleton,
                        _PERCENT.sub(
                            _percent_skeleton,
                            _COUNT_UNIT_LATE.sub(
                                _count_unit_late_skeleton,
                                _SCALE_LATE.sub(
                                    _scale_late_skeleton,
                                    text)))))))
        if folded == text:
            break
        text = folded
    # 09:44: a sentinel divisor no numerator pass
    # consumed (hundred per two dozen, percent per
    # two dozen) spells its value back out, so the
    # piecewise identity is the pre-09:44 one and no
    # sentinel ever reaches an identity key.
    text = text.replace("\ue034", "").replace(
        "\ue035", "")
    text = re.sub(
        r"\ue001(-?[0-9]+):([0-9]+)\ue001",
        lambda m: _value_skeleton(Fraction(
            int(m.group(1)), int(m.group(2))))
        if int(m.group(2)) else m.group(0),
        text)

    def repl(match):
        whole, frac, bare, plain = match.groups()
        if plain is not None:
            return plain.lstrip("0") or "0"
        if bare is not None:
            whole, frac = "0", bare
        whole = whole.lstrip("0") or "0"
        frac = frac.rstrip("0")
        return f"{whole}.{frac}" if frac else whole

    text = _NUMERIC.sub(repl, text)
    # 02:44 Dec 20: spell sentinel-encoded canonical
    # past-999 scientific tokens back out, so no sentinel
    # ever reaches an identity key. 03:14: a composition
    # shift can land the exponent back within +-999
    # (1e1000% -> 1e998); expand those like the plain
    # in-range spelling, so the identities match.
    def _sci_decode(match):
        spelled = "".join(
            _SCI_DECODE[ch] for ch in match.group(0))
        mantissa, sep, exponent = spelled.partition("e")
        if sep and mantissa.isdigit() \
                and len(exponent.lstrip("-")) <= 3 \
                and exponent.lstrip("-").isdigit():
            return _expand_scientific(mantissa, exponent)
        return spelled

    # 06:14: spell the rational sentinel back out
    # (A e E / B) before the scientific decode, so no
    # sentinel ever reaches an identity key. 06:44:
    # an unconsumed rational within the float range
    # (a sentinel-spelled quotient/sum, claimed in
    # the composition loop) spells the float skeleton
    # the plain spelling claims, so 1e1000/3e1000 is
    # 1/3; a magnitude-308 value past the float max
    # (999e308/101) keeps its exact rational spelling
    # instead of crashing the float skeleton.
    def _rat_decode(match):
        parts = ["".join(_SCI_DECODE[ch] for ch in group)
                 for group in match.groups()]
        a, exponent, b = parts
        if len(exponent.lstrip("-")) <= 4:
            magnitude = (int(exponent) + len(a) - len(b))
            if -308 <= magnitude <= 308:
                try:
                    skeleton = _value_skeleton(
                        Fraction(int(a), int(b))
                        * Fraction(10) ** int(exponent))
                except OverflowError:
                    skeleton = None
                if skeleton not in (None, "0.0"):
                    return skeleton
        return f"{a}e{exponent}/{b}"

    text = text.replace("\ue032", "").replace(
        "\ue033", "")
    text = re.sub(_RAT_SENTINEL, _rat_decode, text)
    text = re.sub(r"[\ue010-\ue01b]+", _sci_decode, text)
    return "".join(_FLOAT_DECODE.get(ch, ch) for ch in text)


def _norm(value, field):
    # 16:14: exact type, not isinstance -- a str subclass can override
    # __eq__/__hash__/strip and lie to every comparison downstream
    # (see record()'s outcome, the one field compared raw).
    if type(value) is not str:
        raise ValueError(f"{field} must be a non-empty string")
    # 15:44: every run of non-alphanumeric characters collapses to one
    # dash -- lane_ledger.py's identity rule since its 05:44 hardening,
    # which this registry never got (it folded only whitespace/
    # underscore/dashes). Before, punctuation/control respellings
    # bypassed every gate: a "prism." / "prism\x00" status key never
    # matched member "prism", so the blocked member submitted; a
    # "seed.a" / "seed/a" / "seed\x00a" basin duplicated "seed-a"; a
    # lane claimed twice as "lane.a" then "lane-a"; "phoenix" plus its
    # "phoenix." twin took two expected seats and submitted twice
    # (blind-first edit bypass); a "weaver." twin split the tie streak
    # and re-registered with the same falsifier. A value with no
    # alphanumeric content ("!!!", control-only) is refused, never an
    # invisible identity. Fail-closed tradeoff, same as lane_ledger:
    # labels differing only by punctuation ("c++" vs "c#") are one
    # identity here.
    dashed = "".join(ch if ch.isalnum() else "-"
                     for ch in _canonical(value))
    cleaned = _SEPARATORS.sub("-", dashed).strip("-")
    if not cleaned:
        raise ValueError(f"{field} must be a non-empty string")
    return cleaned


def _visible_text(value, field):
    """Require real content: whitespace/invisible-only text is blank.

    An invisible-only proposal (zero-width, variation-selector, or
    filler-only) previously counted as a submitted answer, and an
    invisible-only falsifier registered.
    The stored text is the caller's, stripped; only the check is strict.
    """
    # 15:44: require at least one alphanumeric character after
    # canonicalization (lane_ledger's falsifier bar since 06:44).
    # Control-only ("\x00\x01\x7f") and punctuation-only ("!!!")
    # text previously counted as a submitted proposal / stated
    # falsifier. Symbol-only text is refused by design: a proposal
    # or falsifier is stated content, so it needs a letter or digit.
    if type(value) is not str or not any(
            ch.isalnum() for ch in _canonical(value)):
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


# Typographic math symbols folded to their ASCII claim spelling
# before fingerprinting (16:44). Values are then filtered to the
# claim-symbol set below, so "-" (minus, like hyphen) drops out.
_SYMBOL_FOLD = str.maketrans({
    "\u2212": "-", "\u2796": "-",  # minus sign, heavy minus
    "\u00d7": "*", "\u2217": "*", "\u2219": "*", "\u22c5": "*",
    "\u00b7": "*", "\u204e": "*", "\u2716": "*", "\u2731": "*",
    "\u2733": "*", "\u2734": "*", "\u2297": "*", "\u2299": "*",
    "\u00f7": "/", "\u2215": "/", "\u2044": "/", "\u2797": "/",
    "\u2795": "+", "\u271a": "+", "\u271b": "+", "\u271c": "+",
    "\u2264": "<=", "\u2266": "<=", "\u227c": "<=",
    "\u2265": ">=", "\u2267": ">=", "\u227d": ">=",
    "\u2260": "!=", "\u2262": "!==", "\u2248": "~=", "\u2245": "~=",
    "\u2243": "~=", "\u2244": "!~=", "\u2241": "!~", "\u2249": "!~=",
    "\u2261": "==", "\u2550": "=", "\u226a": "<<", "\u226b": ">>",
    "\u226e": "!<", "\u226f": "!>", "\u2270": "!<=", "\u2271": "!>=",
    "\u227a": "<", "\u227b": ">", "\u276e": "<", "\u276f": ">",
    "\u276c": "<<", "\u276d": ">>", "\u2329": "<", "\u232a": ">",
    "\u221a": "sqrt", "\u221e": "inf", "\u00b1": "+-", "\u2213": "-+",
    "\u00ac": "!", "\u2227": "&", "\u2228": "|", "\u223c": "~",
    "\u221d": "~", "\u2295": "^", "\u2296": "-",
    "\u2192": "->", "\u27f6": "->", "\u2190": "<-", "\u27f5": "<-",
    "\u21d2": "=>", "\u27f9": "=>", "\u21d0": "<=", "\u27f8": "<=",
    "\u21d4": "<=>", "\u27fa": "<=>",
})


def _falsifier_fingerprint(value):
    """Canonical form for comparing falsifiers across versions.

    Case, extra whitespace, invisible format chars, hyphen/underscore
    spelling, and trailing sentence punctuation do not make a falsifier
    new; claim symbols are kept, so "margin > 0" and "margin < 0" stay
    distinct claims.
    """
    # 15:44: spacing/punctuation around symbols does not make a
    # falsifier new either -- "margin>0" respelled "margin > 0"
    # (or "fails, if..." for "fails if...") passed the retune gate.
    # Keep only alphanumerics and claim symbols, in order, so symbol
    # spacing and punctuation vanish but "margin > 0" vs
    # "margin < 0" / "x != 0" vs "x = 0" stay distinct. Word-boundary
    # respellings collide too -- the fail-closed direction.
    # 16:44: every Unicode symbol-category character used to be kept,
    # so decorative respellings made the identical falsifier "new"
    # and a falsified claim cycled back active (probe): same text
    # plus a star/emoji/currency/degree sign, or the same claim in
    # typographic math spelling ("margin \u2264 0" for "<=", "\u2260"
    # for "!=", minus sign for hyphen, "\u00d7"/"\u00f7" for "*/",
    # "\u221a" for "sqrt"). Now typographic math folds to its ASCII
    # claim spelling (_SYMBOL_FOLD) and only alphanumerics plus the
    # ASCII claim set survive; every other symbol drops like the
    # punctuation it decorates. Fail-closed tradeoff: falsifiers
    # differing only by a non-claim symbol (currency, degree, star)
    # are one claim here. Residual: exotic math symbols outside the
    # table drop and collide rather than distinguish, and lookalikes
    # outside _CONFUSABLES still differ -- noted, not claimed fixed.
    # (17:14: non-ASCII decimal-digit scripts now fold in _canonical,
    # so "margin > <U+0660>" no longer passes as a new falsifier.)
    # 17:44: the decimal point and the unary sign are part of the
    # claim value. Dropping "." fingerprinted "margin > 1.5" as
    # ">15" -- a distinct falsifier refused as already used -- and
    # dropping "-" fingerprinted "> -1" as ">1"; keeping "+" made
    # "> +1" a supposedly new falsifier for "> 1" (probe). Now a
    # point between digits survives (sentence periods still drop),
    # a unary minus after an operator/opening is marked with a
    # sentinel that caller text cannot forge (stripped first), a
    # unary plus in the same position drops, and -0 is 0. Hyphens
    # elsewhere ("well-known", "margin - 1") still drop as before,
    # so hyphenation never makes a falsifier new. Residual: a
    # signed value after a word ("below -1") still fingerprints
    # unsigned -- fail-closed, noted. (02:44 Dec 20: e/p
    # exponent signs mark with the same sentinel, below, so
    # canonical 1e-1000 and 1e1000 stay distinct claims.)
    # Fold before _canonical: NFKD decomposes the negated relations
    # ("\u2260" -> "=" + combining long solidus overlay U+0338, an Mn
    # mark _canonical drops), which would erase the negation and
    # fingerprint "margin \u2260 0" as "margin = 0". The decomposed
    # spelling (base + U+0338 typed out) folds the same way.
    text = value
    for seq, repl in (("\u2261\u0338", "!=="), ("\u2248\u0338", "!~="),
                      ("\u2264\u0338", "!<="), ("\u2265\u0338", "!>="),
                      ("=\u0338", "!="), ("<\u0338", "!<"),
                      (">\u0338", "!>"), ("~\u0338", "!~")):
        text = text.replace(seq, repl)
    folded = _canonical(text.translate(_SYMBOL_FOLD))
    folded = folded.replace("\ue000", "")
    folded = re.sub(r"(^|[<>=!+*/%&|^~(,\[:;])\s*\+\s*(?=[0-9])",
                    r"\1", folded)
    folded = re.sub(r"(^|[<>=!+*/%&|^~(,\[:;])\s*-\s*(?=[0-9])",
                    "\\1\ue000", folded)
    folded = re.sub(r"\ue0000(?![0-9.])", "0", folded)
    # 02:44 Dec 20: an exponent sign is part of the claim
    # value too. Canonical past-999 forms keep their
    # exponent spelled (1e-1000), and dropping its minus
    # fingerprinted it as 1e1000 -- a distinct falsifier
    # refused as already used. Mark e/p exponent minuses
    # with the same sentinel; in-range forms expand to a
    # plain value and never reach here spelled.
    folded = re.sub(r"(?<=[0-9][ep])-(?=[0-9])", "\ue000", folded)
    folded = re.sub(r"(?<![0-9])\.|\.(?![0-9])", "", folded)
    kept = "".join(ch for ch in folded
                   if ch.isalnum() or ch in "<>=!+*/%&|^~.\ue000")
    # Trailing sentence emphasis is not part of the claim; an internal
    # "!=" stays, so "x != 0" and "x = 0" remain distinct.
    return kept.rstrip("!?")


def _check_count(value, field):
    # 16:14: exact int (bool already excluded by type identity). An
    # int subclass overriding __le__ made `tie_streak >= retire_after`
    # always False, so a hypothesis with retire_after=1 never retired
    # through 5 ties (probe). Reflected subclass comparisons decide
    # the gate unless the type is exact.
    if type(value) is not int or value < 1:
        raise ValueError(f"{field} must be an int >= 1")
    return value


class HypothesisRegistry:
    """Track hypothesis outcomes; retire after consecutive ties."""

    def __init__(self, retire_after=4):
        self.retire_after = _check_count(retire_after, "retire_after")
        self._items = {}
        # key -> fingerprints of every falsifier any version has used.
        # Internal only: the returned item dict keeps its prior shape.
        self._falsifier_history = {}

    def register(self, name, falsifier):
        key = _norm(name, "name")
        falsifier = _visible_text(falsifier, "falsifier")
        if key in self._items and self._items[key]["status"] == "active":
            raise ValueError(f"hypothesis {key} already active")
        # Retuning must state a NEW falsifier. Without this check a
        # falsified/retired hypothesis re-registered unchanged -- same
        # falsifier, fresh version, active again -- so retirement was a
        # revolving door and an already-falsified claim could cycle back
        # in a later version. Any falsifier any prior version used,
        # however cosmetically respelled, is refused.
        fingerprint = _falsifier_fingerprint(falsifier)
        if fingerprint in self._falsifier_history.get(key, ()):
            raise ValueError(
                f"hypothesis {key} retune must state a new falsifier; "
                "this one was already used by a prior version")
        version = self._items.get(key, {}).get("version", 0) + 1
        self._items[key] = {
            "falsifier": falsifier, "status": "active",
            "version": version, "tie_streak": 0, "cycles": 0,
        }
        self._falsifier_history.setdefault(key, set()).add(fingerprint)
        return dict(self._items[key])

    def record(self, name, outcome):
        key = _norm(name, "name")
        # 16:14: outcome is compared raw, so a str subclass whose
        # __eq__ claims "improved" turned a recorded "falsified" into
        # a streak reset -- the falsified hypothesis stayed active
        # (probe); the mirror image retired a "tie" as falsified.
        # Exact str only, then the membership check decides.
        # retire_after is re-validated here too: it is a public
        # attribute, and post-init assignment of a lying int subclass
        # must not reopen the never-retire bypass.
        _check_count(self.retire_after, "retire_after")
        if type(outcome) is not str or outcome not in _OUTCOMES:
            raise ValueError(f"outcome must be one of {_OUTCOMES}")
        item = self._items.get(key)
        if item is None:
            raise ValueError(f"unknown hypothesis {key}")
        if item["status"] != "active":
            raise ValueError(f"hypothesis {key} is {item['status']}")
        item["cycles"] += 1
        if outcome in ("tie", "held"):
            item["tie_streak"] += 1
            if item["tie_streak"] >= self.retire_after:
                item["status"] = "retired-ties"
        elif outcome == "improved":
            item["tie_streak"] = 0
        else:  # falsified
            item["status"] = "retired-falsified"
        return dict(item)

    def status(self, name):
        item = self._items.get(_norm(name, "name"))
        return dict(item) if item else None

    def is_active(self, name):
        item = self._items.get(_norm(name, "name"))
        return bool(item and item["status"] == "active")


class BasinRegistry:
    """One cycle's lane claims; duplicate basins are refused."""

    def __init__(self, hypotheses=None):
        # 16:14: exact HypothesisRegistry or None. Any duck-typed
        # object with is_active() returning True let an unknown /
        # retired hypothesis claim a lane (probe); the gate must
        # consult the real registry, not a caller-supplied oracle.
        if hypotheses is not None and type(hypotheses) is not HypothesisRegistry:
            raise ValueError("hypotheses must be a HypothesisRegistry or None")
        self.hypotheses = hypotheses
        self._claims = {}  # (seed, structure) -> claim dict

    def claim(self, lane, seed_family, structure, hypothesis=None):
        basin = (_norm(seed_family, "seed_family"),
                 _norm(structure, "structure"))
        lane_key = _norm(lane, "lane")
        if basin in self._claims:
            raise ValueError(
                f"duplicate basin {basin} already claimed by "
                f"{self._claims[basin]['lane']}")
        if any(c["lane"] == lane_key for c in self._claims.values()):
            raise ValueError(f"lane {lane_key} already claimed a basin")
        # Re-check at decision time: self.hypotheses is public, and
        # swapping in a fake after construction must not reopen it.
        if (self.hypotheses is not None
                and type(self.hypotheses) is not HypothesisRegistry):
            raise ValueError("hypotheses must be a HypothesisRegistry or None")
        hyp_key = None
        if hypothesis is not None:
            hyp_key = _norm(hypothesis, "hypothesis")
            if self.hypotheses is not None and not self.hypotheses.is_active(hyp_key):
                raise ValueError(
                    f"hypothesis {hyp_key} is not active; retired/unknown "
                    "hypotheses cannot claim lanes")
        claim = {"lane": lane_key, "seed_family": basin[0],
                 "structure": basin[1], "hypothesis": hyp_key}
        self._claims[basin] = claim
        return dict(claim)

    def claims(self):
        return [dict(c) for c in self._claims.values()]


class BlindRound:
    """Blind-first proposals: hidden until all expected members submit.

    `statuses` maps member -> active/bounded/pending/blocked. Pending or
    blocked members can never submit, and are never counted as answers.
    Statuses are canonicalized and validated at construction: a spelling
    variant ("Blocked", " blocked ") still gates, an unknown/non-string
    status is refused rather than silently treated as able to submit,
    and duplicate member keys after normalization are refused rather
    than letting a later "active" overwrite an earlier "blocked".
    """

    def __init__(self, expected, statuses=None):
        # 16:14: exact list/tuple and exact dict only. A list subclass
        # overriding __iter__ minted an expected seat for a member
        # never listed, and a dict subclass overriding items() hid
        # the {"prism": "blocked"} entry so the blocked member
        # submitted (probe). Generators/custom iterables are refused
        # too -- materialize a plain list first. Fail-closed tradeoff.
        if type(expected) not in (list, tuple):
            raise ValueError("expected must be a list or tuple of members")
        expected = list(expected)
        if not expected:
            raise ValueError("expected members required")
        self._expected = [_norm(m, "member") for m in expected]
        if len(set(self._expected)) != len(self._expected):
            raise ValueError("duplicate expected member")
        if statuses is not None and type(statuses) is not dict:
            raise ValueError("statuses must be a dict of member -> status")
        self._statuses = {}
        for member, status in (statuses or {}).items():
            key = _norm(member, "member")
            if key in self._statuses:
                raise ValueError(f"duplicate status for member {key}")
            canonical = _norm(status, "status")
            if canonical not in _STATUSES:
                raise ValueError(
                    f"status for {key} must be one of {_STATUSES}")
            self._statuses[key] = canonical
        self._proposals = {}
        self._closed = False

    def submit(self, member, proposal):
        key = _norm(member, "member")
        if self._closed:
            raise ValueError("round is closed")
        if key not in self._expected:
            raise ValueError(f"{key} is not an expected member")
        if self._statuses.get(key) in ("pending", "blocked"):
            raise ValueError(f"{key} cannot submit while {self._statuses[key]}")
        if key in self._proposals:
            raise ValueError(f"{key} already submitted (blind-first: no edits)")
        self._proposals[key] = _visible_text(proposal, "proposal")
        return {"submitted": len(self._proposals),
                "expected": len(self._expected)}

    def close(self):
        """Coordinator closes early; missing members stay missing, not yes."""
        self._closed = True

    def reveal(self):
        if not self._closed and len(self._proposals) < len(self._expected):
            raise ValueError("blind-first: not all expected members submitted")
        return {
            "proposals": dict(self._proposals),
            "missing": [m for m in self._expected if m not in self._proposals],
        }
