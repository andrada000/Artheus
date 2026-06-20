"""Configuration: defaults pre-filled with the requested criteria."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

try:  # Python 3.11+ ships tomllib in the stdlib
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None


# Acceptable CPU tiers: Intel Core i7/i9 (and Core Ultra 7/9) or the AMD
# equivalents Ryzen 7/9. Adjust to taste in the config file.
DEFAULT_CPU_TIERS = [
    "intel_i7", "intel_i9", "intel_ultra7", "intel_ultra9",
    "ryzen7", "ryzen9",
]


@dataclass
class Query:
    name: str
    terms: list[str]
    device_type: str  # 'laptop' or 'desktop'


@dataclass
class Config:
    # Hard limits
    max_price_chf: float = 600.0
    min_ram_gb: int = 16
    min_storage_gb: int = 500

    # RAM generation rules (DDR3 = 3, DDR4 = 4, DDR5 = 5)
    laptop_min_ram_gen: int = 4          # laptops: at least DDR4
    desktop_min_ram_gen: int = 4         # desktops: reject older than DDR4
    desktop_preferred_ram_gen: int = 5   # desktops: DDR5 is "ideal" (scored)

    acceptable_cpu_tiers: list[str] = field(default_factory=lambda: list(DEFAULT_CPU_TIERS))

    # In strict mode a listing is rejected when a required spec is unknown.
    # By default unknown specs are kept but flagged, so you don't miss deals
    # where the seller simply didn't write the full specs.
    strict: bool = False

    queries: list[Query] = field(default_factory=lambda: [
        Query("laptop", ["laptop", "notebook"], "laptop"),
        Query("desktop", ["pc", "desktop computer"], "desktop"),
    ])

    # Files
    state_path: str = "state.json"

    @classmethod
    def load(cls, path: str | None) -> "Config":
        cfg = cls()
        if not path:
            return cfg
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Config not found: {path}")
        if tomllib is None:  # pragma: no cover
            raise RuntimeError("tomllib unavailable; need Python 3.11+")
        data = tomllib.loads(p.read_text())

        search = data.get("search", {})
        for key in (
            "max_price_chf", "min_ram_gb", "min_storage_gb",
            "laptop_min_ram_gen", "desktop_min_ram_gen",
            "desktop_preferred_ram_gen", "strict", "state_path",
        ):
            if key in search:
                setattr(cfg, key, search[key])
        if "acceptable_cpu_tiers" in search:
            cfg.acceptable_cpu_tiers = list(search["acceptable_cpu_tiers"])

        if "queries" in data:
            cfg.queries = [
                Query(q["name"], list(q["terms"]), q["device_type"])
                for q in data["queries"]
            ]
        return cfg
