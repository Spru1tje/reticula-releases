"""v2.25.1 (structure branch): anomalous (dispersion) corrections f′ and f″ for X-ray structure factors.

Source of the numbers: the Chantler 2000 tabulation (C. T. Chantler, J. Phys. Chem. Ref. Data 29(4), 597–1048, 2000;
database DOI 10.18434/T4HS32), read through the Python package xraydb (functions f1_chantler and f2_chantler).
Caveat: the Cu Kα values have NOT been checked against the primary NIST table (the FFAST query pages were not reachable).
Energy: E (keV) = 12.398419843320026 / λ (Å). f′ = f1 (real part), f″ = f2 (imaginary part); both are in electrons."""
from __future__ import annotations

import functools

HC_KEV_A = 12.398419843320026   # hc in keV·Å


def energy_kev(wavelength_A: float) -> float:
    if wavelength_A <= 0:
        raise ValueError("wavelength must be positive")
    return HC_KEV_A / float(wavelength_A)


@functools.lru_cache(maxsize=512)
def f1f2(element: str, wavelength_A: float) -> tuple[float, float]:
    """(f′, f″) of an element at a wavelength (Å), from the Chantler tables via xraydb."""
    import xraydb
    E_ev = energy_kev(wavelength_A) * 1000.0
    return float(xraydb.f1_chantler(element, E_ev)), float(xraydb.f2_chantler(element, E_ev))
