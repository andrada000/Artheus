"""Data models shared across the tracker."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Specs:
    """Hardware specs extracted from a listing's text."""

    ram_gb: Optional[int] = None
    ram_generation: Optional[int] = None  # 3, 4, 5 ...
    ram_type: Optional[str] = None        # 'ddr4', 'lpddr5' ...
    storage_gb: Optional[int] = None
    cpu_brand: Optional[str] = None       # 'intel' / 'amd'
    cpu_tier: Optional[str] = None        # 'intel_i7', 'ryzen7', ...
    cpu_label: Optional[str] = None       # human readable, e.g. 'Core i7'

    def as_dict(self) -> dict:
        return dict(self.__dict__)


@dataclass
class FilterResult:
    """Outcome of evaluating a listing against the configured criteria."""

    passed: bool = False
    score: int = 0
    rejected: list[str] = field(default_factory=list)  # hard failures
    notes: list[str] = field(default_factory=list)     # unknown / warnings
    matched: list[str] = field(default_factory=list)   # positive matches


@dataclass
class Listing:
    """A single ricardo.ch listing."""

    id: str
    title: str
    url: str
    price_chf: Optional[float] = None
    description: str = ""
    device_type: str = "unknown"          # 'laptop' / 'desktop' / 'unknown'
    specs: Optional[Specs] = None
    result: Optional[FilterResult] = None

    @property
    def text(self) -> str:
        return f"{self.title}\n{self.description}".strip()
