"""Evaluate listings against the configured criteria."""

from __future__ import annotations

from .config import Config
from .models import FilterResult, Listing

_DDR_NAME = {3: "DDR3", 4: "DDR4", 5: "DDR5"}


def evaluate(listing: Listing, cfg: Config) -> FilterResult:
    s = listing.specs
    r = FilterResult(passed=True)
    assert s is not None, "extract specs before evaluating"

    # --- Price -------------------------------------------------------------
    if listing.price_chf is not None:
        if listing.price_chf > cfg.max_price_chf:
            r.rejected.append(f"precio {listing.price_chf:.0f} CHF > {cfg.max_price_chf:.0f} CHF")
        else:
            r.matched.append(f"precio {listing.price_chf:.0f} CHF")
            # Cheaper is better: small score bonus for headroom.
            r.score += int(max(0, cfg.max_price_chf - listing.price_chf) // 50)
    else:
        r.notes.append("precio desconocido")

    # --- RAM amount --------------------------------------------------------
    if s.ram_gb is not None:
        if s.ram_gb < cfg.min_ram_gb:
            r.rejected.append(f"RAM {s.ram_gb} GB < {cfg.min_ram_gb} GB")
        else:
            r.matched.append(f"RAM {s.ram_gb} GB")
            r.score += 3
    else:
        r.notes.append("RAM (GB) desconocida")

    # --- RAM generation (DDR) ---------------------------------------------
    min_gen = cfg.laptop_min_ram_gen if listing.device_type == "laptop" else cfg.desktop_min_ram_gen
    if s.ram_generation is not None:
        if s.ram_generation < min_gen:
            r.rejected.append(
                f"{_DDR_NAME.get(s.ram_generation, s.ram_type)} < "
                f"{_DDR_NAME.get(min_gen)} requerido"
            )
        else:
            r.matched.append(_DDR_NAME.get(s.ram_generation, s.ram_type or "DDR?"))
            if listing.device_type == "desktop":
                if s.ram_generation >= cfg.desktop_preferred_ram_gen:
                    r.score += 2  # DDR5 desktop is the ideal
                else:
                    r.notes.append("DDR4 (lo ideal en PC sería DDR5)")
            else:
                r.score += 1
    else:
        r.notes.append("tipo de RAM (DDR) desconocido")

    # --- Storage -----------------------------------------------------------
    if s.storage_gb is not None:
        if s.storage_gb < cfg.min_storage_gb:
            r.rejected.append(f"almacenamiento {s.storage_gb} GB < {cfg.min_storage_gb} GB")
        else:
            r.matched.append(f"almacenamiento {s.storage_gb} GB")
            r.score += 1
    else:
        r.notes.append("almacenamiento desconocido")

    # --- CPU ---------------------------------------------------------------
    if s.cpu_tier is not None:
        if s.cpu_tier in cfg.acceptable_cpu_tiers:
            r.matched.append(f"CPU {s.cpu_label}")
            r.score += 3
        else:
            r.rejected.append(f"CPU {s.cpu_label} no es i7/Ryzen 7 o superior")
    else:
        r.notes.append("CPU desconocida")

    # --- Decision ----------------------------------------------------------
    if r.rejected:
        r.passed = False
    elif cfg.strict and r.notes:
        r.passed = False
        r.rejected.append("modo estricto: faltan specs (" + ", ".join(r.notes) + ")")

    return r
