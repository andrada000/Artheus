"""Extract hardware specs from free-text listing titles/descriptions.

Marketplace listings rarely have structured spec fields, so we parse the
title + description with context-aware heuristics. This module is the core
value of the tracker and is covered by unit tests.
"""

from __future__ import annotations

import re

from .models import Specs

# --- RAM type / DDR generation ------------------------------------------------
# Matches ddr3/ddr4/ddr5 and the low-power lpddr4x / lpddr5 variants.
_DDR_RE = re.compile(r"\b(lp)?ddr\s*([2-5])x?\b", re.IGNORECASE)

# --- Sizes (RAM / storage) ----------------------------------------------------
# Any "16 GB", "1 TB", French "512 Go" / "1 To".
_SIZE_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(tb|to|gb|go)\b", re.IGNORECASE)

# Keyword groups used for *adjacency* matching (number glued to its keyword).
_RAM_KW = r"ram|lpddr[2-5]x?|ddr[2-5]|arbeitsspeicher|memoria|memory|m[ée]moire"
# Explicit RAM words only (no DDR) for the "keyword before number" case, so
# that "DDR4 512GB SSD" doesn't get mis-read as 512 GB of RAM.
_RAM_WORD = r"ram|arbeitsspeicher|memoria|memory|m[ée]moire"
_STORE_KW = r"ssd|hdd|nvme|emmc|festplatte|speicher|storage|disque|almacenamiento|disco|sata"

# "16GB DDR4", "16 GB RAM"  -> number BEFORE the keyword
_RAM_AFTER_RE = re.compile(r"(\d+)\s*(?:gb|go)\s*(?:" + _RAM_KW + r")", re.IGNORECASE)
# "RAM: 16GB"               -> keyword BEFORE the number
_RAM_BEFORE_RE = re.compile(r"(?:" + _RAM_WORD + r")\s*:?\s*(\d+)\s*(?:gb|go)", re.IGNORECASE)
# "512GB SSD", "1 TB NVMe"  -> number BEFORE the storage keyword
_STORE_AFTER_RE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(tb|to|gb|go)\s*(?:" + _STORE_KW + r")", re.IGNORECASE)
# "SSD 512GB"               -> keyword BEFORE the number
_STORE_BEFORE_RE = re.compile(
    r"(?:" + _STORE_KW + r")\s*:?\s*(\d+(?:[.,]\d+)?)\s*(tb|to|gb|go)", re.IGNORECASE)

# Sizes that are plausibly RAM (used only when there is no nearby keyword).
_RAM_LIKE = {2, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128}

# --- CPU ----------------------------------------------------------------------
_INTEL_ULTRA_RE = re.compile(r"core\s*ultra\s*([3579])", re.IGNORECASE)
_INTEL_CORE_RE = re.compile(r"core\s*i\s*([3579])", re.IGNORECASE)
# Bare model numbers like "i7-1165G7" or "i5 12400".
_INTEL_MODEL_RE = re.compile(r"\bi([3579])[\- ]?\d{3,5}[a-z]{0,2}\b", re.IGNORECASE)
# Standalone "i7" with no "Core" and no model number.
_INTEL_BARE_RE = re.compile(r"\bi([3579])\b", re.IGNORECASE)
_RYZEN_RE = re.compile(r"ryzen\s*(?:ai\s*)?([3579])", re.IGNORECASE)


def _to_gb(value: float, unit: str) -> int:
    if unit.lower() in ("tb", "to"):
        return int(round(value * 1000))
    return int(round(value))


def _parse_ram_type(low: str, s: Specs) -> None:
    gens = []
    for m in _DDR_RE.finditer(low):
        lp = (m.group(1) or "").lower()
        gen = int(m.group(2))
        gens.append((gen, f"{lp}ddr{gen}"))
    if gens:
        gen, label = max(gens, key=lambda x: x[0])
        s.ram_generation = gen
        s.ram_type = label


def _parse_sizes(low: str, s: Specs) -> None:
    rams: list[int] = []
    stores: list[int] = []
    claimed: set[int] = set()  # start offsets of numbers already attributed

    # 1) Adjacency: a size glued to an explicit RAM/storage keyword wins.
    for m in _RAM_AFTER_RE.finditer(low):
        rams.append(int(m.group(1)))
        claimed.add(m.start(1))
    for m in _RAM_BEFORE_RE.finditer(low):
        rams.append(int(m.group(1)))
        claimed.add(m.start(1))
    for rx in (_STORE_AFTER_RE, _STORE_BEFORE_RE):
        for m in rx.finditer(low):
            stores.append(_to_gb(float(m.group(1).replace(",", ".")), m.group(2)))
            claimed.add(m.start(1))

    # 2) Leftover sizes with no keyword: TB -> storage; otherwise the first
    #    RAM-like value (when RAM is still missing) is RAM, the rest storage.
    for m in _SIZE_RE.finditer(low):
        if m.start(1) in claimed:
            continue
        unit = m.group(2).lower()
        gb = _to_gb(float(m.group(1).replace(",", ".")), unit)
        if unit not in ("tb", "to") and not rams and gb in _RAM_LIKE and gb <= 128:
            rams.append(gb)
        else:
            stores.append(gb)

    plausible_ram = [r for r in rams if r <= 256]
    if plausible_ram:
        s.ram_gb = max(plausible_ram)
    if stores:
        s.storage_gb = max(stores)


def _parse_cpu(low: str, s: Specs) -> None:
    m = _INTEL_ULTRA_RE.search(low)
    if m:
        n = m.group(1)
        s.cpu_brand, s.cpu_tier, s.cpu_label = "intel", f"intel_ultra{n}", f"Core Ultra {n}"
        return

    m = _RYZEN_RE.search(low)
    if m:
        n = m.group(1)
        s.cpu_brand, s.cpu_tier, s.cpu_label = "amd", f"ryzen{n}", f"Ryzen {n}"
        return

    m = _INTEL_CORE_RE.search(low) or _INTEL_MODEL_RE.search(low) or _INTEL_BARE_RE.search(low)
    if m:
        n = m.group(1)
        s.cpu_brand, s.cpu_tier, s.cpu_label = "intel", f"intel_i{n}", f"Core i{n}"


def extract_specs(text: str) -> Specs:
    """Parse RAM, storage and CPU from a listing's text."""
    s = Specs()
    low = text.lower()
    _parse_ram_type(low, s)
    _parse_sizes(low, s)
    _parse_cpu(low, s)
    return s
