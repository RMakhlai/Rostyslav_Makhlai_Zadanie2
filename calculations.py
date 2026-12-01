"""Výpočtový modul pre Zadanie 2 – Python (Rostyslav Makhlai | Mendix vzorce)."""

from __future__ import annotations

import csv
import math
import random
import statistics

VAT_MULTIPLIER: float = 1.20

MATERIAL_PRESETS: dict[str, float] = {
    "Oceľ konštrukčná (1800 N/mm²)": 1800.0,
    "Nerezová oceľ (2400 N/mm²)": 2400.0,
    "Sivá liatina (1300 N/mm²)": 1300.0,
    "Hliníková zliatina (750 N/mm²)": 750.0,
    "Mosadz / bronz (1100 N/mm²)": 1100.0,
}

MACHINE_PRESETS: dict[str, float] = {
    "CNC sústruh (15.0 kW)": 15.0,
    "5-osová CNC frézka (22.0 kW)": 22.0,
    "Stojanová vŕtačka (4.5 kW)": 4.5,
    "Laserová rezačka (35.0 kW)": 35.0,
    "Rovinná brúska (11.0 kW)": 11.0,
}


def _is_finite(value: float) -> bool:
    return not (math.isnan(value) or math.isinf(value))


def parse_float(text: str) -> float:
    """Prevedie textový vstup na konečné reálne číslo (podporuje čiarku aj bodku)."""
    if not isinstance(text, str):
        raise ValueError("Vstup musí byť textový reťazec.")
    cleaned = text.strip().replace(",", ".")
    if not cleaned:
        raise ValueError("Zadajte číselnú hodnotu.")
    try:
        value = float(cleaned)
    except ValueError as exc:
        raise ValueError(f"Neplatná číselná hodnota: '{text.strip()}'.") from exc
    if not _is_finite(value):
        raise ValueError("Hodnota musí byť konečné reálne číslo.")
    return value


def parse_int(text: str) -> int:
    """Prevedie textový vstup na celé číslo s jasnou chybovou správou."""
    if not isinstance(text, str):
        raise ValueError("Vstup musí byť textový reťazec.")
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Zadajte celé číslo.")
    try:
        return int(cleaned)
    except ValueError as exc:
        raise ValueError(f"Neplatné celé číslo: '{text.strip()}'.") from exc


def generate_random_values(
    count: int,
    low: float,
    high: float,
    decimals: int = 2,
    seed: int | None = None,
) -> list[float]:
    """Vygeneruje pole náhodných hodnôt s minimálnym počtom 50 prvkov."""
    if not isinstance(count, int) or isinstance(count, bool):
        raise ValueError("Počet hodnôt musí byť celé číslo.")
    if count < 50:
        raise ValueError("Počet náhodných hodnôt musí byť minimálne 50.")
    if not _is_finite(low) or not _is_finite(high):
        raise ValueError("Hranice intervalu musia byť konečné čísla.")
    if low >= high:
        raise ValueError("Dolná hranica intervalu musí byť menšia ako horná hranica.")

    rng = random.Random(seed)
    return [round(rng.uniform(low, high), decimals) for _ in range(count)]


def sort_values(values: list[float], descending: bool = False) -> list[float]:
    """Vráti nové zoradené pole hodnôt (vzostupne alebo zostupne)."""
    return sorted(values, reverse=descending)


def reverse_values(values: list[float]) -> list[float]:
    """Vráti nové pole s obráteným poradím prvkov."""
    return list(reversed(values))


def shuffle_values(values: list[float], seed: int | None = None) -> list[float]:
    """Vráti nové pole s náhodne premiešaným poradím prvkov."""
    copied = list(values)
    rng = random.Random(seed)
    rng.shuffle(copied)
    return copied


def filter_pairs(
    input_values: list[float],
    calc_values: list[float],
    mode: str,
) -> list[tuple[int, float, float]]:
    """Vyfiltruje dvojice (1-based index, pôvodná, vypočítaná) podľa zvoleného režimu."""
    if len(input_values) != len(calc_values):
        raise ValueError("Polia pôvodných a vypočítaných hodnôt musia mať rovnakú dĺžku.")
    if not calc_values:
        return []

    pairs = [
        (idx + 1, inp, calc)
        for idx, (inp, calc) in enumerate(zip(input_values, calc_values))
    ]
    mean_val = statistics.mean(calc_values)

    if mode == "all":
        return pairs
    if mode == "above_mean":
        return [item for item in pairs if item[2] >= mean_val]
    if mode == "below_mean":
        return [item for item in pairs if item[2] < mean_val]
    if mode == "top_10":
        return sorted(pairs, key=lambda item: item[2], reverse=True)[:10]
    if mode == "bottom_10":
        return sorted(pairs, key=lambda item: item[2])[:10]
    raise ValueError(f"Neznámy režim filtra: '{mode}'.")


def compute_statistics(values: list[float]) -> dict[str, float]:
    """Vypočíta štatistické ukazovatele poľa hodnôt."""
    if not values:
        raise ValueError("Pole hodnôt nesmie byť prázdne.")
    min_val = min(values)
    max_val = max(values)
    return {
        "count": float(len(values)),
        "min": min_val,
        "max": max_val,
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "std": statistics.pstdev(values),
        "total": sum(values),
        "range": max_val - min_val,
    }


def calc_cutting_force(
    sirka_zaberu: float,
    hrubka_triesky: float,
    rezny_odpor: float,
) -> float:
    """Vypočíta reznú silu Fc = SirkaZaberu * HrubkaTriesky * ReznyOdpor [N]."""
    if not _is_finite(sirka_zaberu) or sirka_zaberu < 0:
        raise ValueError("Šírka záberu musí byť nezáporné konečné číslo (>= 0).")
    if not _is_finite(hrubka_triesky) or hrubka_triesky <= 0:
        raise ValueError("Hrúbka triesky musí byť kladné číslo väčšie ako 0.")
    if not _is_finite(rezny_odpor) or rezny_odpor <= 0:
        raise ValueError("Rezný odpor musí byť kladné číslo väčšie ako 0.")
    return sirka_zaberu * hrubka_triesky * rezny_odpor


def calc_cutting_force_array(
    sirka_values: list[float],
    hrubka_triesky: float,
    rezny_odpor: float,
) -> list[float]:
    """Vypočíta reznú silu Fc pre celé pole šírok záberu."""
    if not _is_finite(hrubka_triesky) or hrubka_triesky <= 0:
        raise ValueError("Hrúbka triesky musí byť kladné číslo väčšie ako 0.")
    if not _is_finite(rezny_odpor) or rezny_odpor <= 0:
        raise ValueError("Rezný odpor musí byť kladné číslo väčšie ako 0.")
    return [
        calc_cutting_force(sirka, hrubka_triesky, rezny_odpor)
        for sirka in sirka_values
    ]


def calc_operating_cost(
    vykon_stroja: float,
    cas_prevadzky: float,
    cena_za_kwh: float,
) -> float:
    """Vypočíta náklady s DPH: VykonStroja * CasPrevadzky * CenaZaKwh * 1.20 [€]."""
    if not _is_finite(vykon_stroja) or vykon_stroja <= 0:
        raise ValueError("Výkon stroja musí byť kladné číslo väčšie ako 0.")
    if not _is_finite(cas_prevadzky) or cas_prevadzky < 0:
        raise ValueError("Čas prevádzky musí byť nezáporné konečné číslo (>= 0).")
    if not _is_finite(cena_za_kwh) or cena_za_kwh <= 0:
        raise ValueError("Cena za kWh musí byť kladné číslo väčšie ako 0.")
    return vykon_stroja * cas_prevadzky * cena_za_kwh * VAT_MULTIPLIER


def calc_operating_cost_array(
    vykon_stroja: float,
    cas_values: list[float],
    cena_za_kwh: float,
) -> list[float]:
    """Vypočíta náklady na prevádzku stroja s DPH pre celé pole časov prevádzky."""
    if not _is_finite(vykon_stroja) or vykon_stroja <= 0:
        raise ValueError("Výkon stroja musí byť kladné číslo väčšie ako 0.")
    if not _is_finite(cena_za_kwh) or cena_za_kwh <= 0:
        raise ValueError("Cena za kWh musí byť kladné číslo väčšie ako 0.")
    return [
        calc_operating_cost(vykon_stroja, cas, cena_za_kwh)
        for cas in cas_values
    ]


def export_dataset_csv(
    filepath: str,
    formula_title: str,
    input_header: str,
    output_header: str,
    input_values: list[float],
    calc_values: list[float],
) -> None:
    """Exportuje pôvodné a vypočítané hodnoty vrátane štatistiky do CSV (UTF-8 BOM)."""
    if len(input_values) != len(calc_values):
        raise ValueError("Polia pôvodných a vypočítaných hodnôt musia mať rovnakú dĺžku.")
    if not input_values:
        raise ValueError("Nie sú dostupné žiadne dáta na export.")

    in_stats = compute_statistics(input_values)
    calc_stats = compute_statistics(calc_values)

    with open(filepath, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(["Vzorec", formula_title])
        writer.writerow([])
        writer.writerow(["Index", input_header, output_header])
        for idx, (in_val, calc_val) in enumerate(zip(input_values, calc_values), start=1):
            writer.writerow([idx, f"{in_val:.4f}", f"{calc_val:.4f}"])

        writer.writerow([])
        writer.writerow(["Štatistika", input_header, output_header])
        stat_rows = [
            ("Počet", f"{int(in_stats['count'])}", f"{int(calc_stats['count'])}"),
            ("Minimum", f"{in_stats['min']:.4f}", f"{calc_stats['min']:.4f}"),
            ("Maximum", f"{in_stats['max']:.4f}", f"{calc_stats['max']:.4f}"),
            ("Priemer", f"{in_stats['mean']:.4f}", f"{calc_stats['mean']:.4f}"),
            ("Medián", f"{in_stats['median']:.4f}", f"{calc_stats['median']:.4f}"),
            ("Smerodajná odchýlka", f"{in_stats['std']:.4f}", f"{calc_stats['std']:.4f}"),
            ("Rozpätie (Max - Min)", f"{in_stats['range']:.4f}", f"{calc_stats['range']:.4f}"),
            ("Súčet", f"{in_stats['total']:.4f}", f"{calc_stats['total']:.4f}"),
        ]
        for row in stat_rows:
            writer.writerow(row)
