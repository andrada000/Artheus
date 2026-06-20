import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ricardo_tracker.config import Config
from ricardo_tracker.filtering import evaluate
from ricardo_tracker.models import Listing
from ricardo_tracker.specs import extract_specs


def _make(title, price, device="laptop"):
    l = Listing(id="1", title=title, url="x", price_chf=price, device_type=device)
    l.specs = extract_specs(l.text)
    l.result = evaluate(l, Config())
    return l


def test_perfect_laptop_passes():
    l = _make("Dell i7 16GB DDR4 512GB SSD", 550)
    assert l.result.passed
    assert not l.result.notes


def test_too_expensive_rejected():
    l = _make("Dell i7 16GB DDR4 512GB SSD", 750)
    assert not l.result.passed
    assert any("precio" in r for r in l.result.rejected)


def test_low_ram_rejected():
    l = _make("Dell i7 8GB DDR4 512GB SSD", 400)
    assert not l.result.passed
    assert any("RAM" in r for r in l.result.rejected)


def test_ddr3_laptop_rejected():
    l = _make("Dell i7 16GB DDR3 512GB SSD", 400)
    assert not l.result.passed


def test_i5_rejected():
    l = _make("Dell i5 16GB DDR4 512GB SSD", 400)
    assert not l.result.passed
    assert any("CPU" in r for r in l.result.rejected)


def test_small_storage_rejected():
    l = _make("Dell i7 16GB DDR4 256GB SSD", 400)
    assert not l.result.passed


def test_unknown_specs_kept_but_noted():
    l = _make("Dell Latitude buen estado", 300)
    # nothing parseable, but price ok -> kept with notes (non-strict default)
    assert l.result.passed
    assert l.result.notes


def test_strict_drops_unknowns():
    l = Listing(id="2", title="Dell Latitude", url="x", price_chf=300, device_type="laptop")
    l.specs = extract_specs(l.text)
    cfg = Config()
    cfg.strict = True
    l.result = evaluate(l, cfg)
    assert not l.result.passed


def test_desktop_ddr5_scores_higher_than_ddr4():
    d5 = _make("PC Ryzen 7 16GB DDR5 1TB", 590, device="desktop")
    d4 = _make("PC Ryzen 7 16GB DDR4 1TB", 590, device="desktop")
    assert d5.result.passed and d4.result.passed
    assert d5.result.score > d4.result.score
