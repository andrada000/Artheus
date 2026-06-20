import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ricardo_tracker.specs import extract_specs


def test_full_laptop_title():
    s = extract_specs("Lenovo ThinkPad i7-1165G7 16GB DDR4 512GB SSD")
    assert s.ram_gb == 16
    assert s.ram_generation == 4
    assert s.storage_gb == 512
    assert s.cpu_tier == "intel_i7"


def test_ram_and_storage_without_keywords():
    # No 'RAM'/'SSD' words: heuristic must still split 16 (RAM) vs 512 (storage)
    s = extract_specs("HP i5 16GB 512GB")
    assert s.ram_gb == 16
    assert s.storage_gb == 512
    assert s.cpu_tier == "intel_i5"


def test_storage_before_ram_order():
    s = extract_specs("PC 512GB 16GB")  # unusual order, no keywords
    assert s.ram_gb == 16
    assert s.storage_gb == 512


def test_tb_is_storage():
    s = extract_specs("Gaming PC Ryzen 7 5800X 32GB DDR5 1TB NVMe")
    assert s.ram_gb == 32
    assert s.storage_gb == 1000
    assert s.ram_generation == 5
    assert s.cpu_tier == "ryzen7"


def test_ddr3_detected():
    s = extract_specs("Viejo portatil i7 8GB DDR3 320GB HDD")
    assert s.ram_generation == 3
    assert s.ram_gb == 8


def test_french_units():
    s = extract_specs("Ordinateur i9 32 Go RAM 1 To SSD")
    assert s.ram_gb == 32
    assert s.storage_gb == 1000
    assert s.cpu_tier == "intel_i9"


def test_lpddr5_and_ultra():
    s = extract_specs("Notebook Core Ultra 7 32GB LPDDR5 1TB")
    assert s.ram_generation == 5
    assert s.ram_type == "lpddr5"
    assert s.cpu_tier == "intel_ultra7"


def test_no_specs():
    s = extract_specs("Caja vacía sin nada interesante")
    assert s.ram_gb is None
    assert s.cpu_tier is None
