"""v2.25.1: anisotropic atomic displacement parameters (ADP) for the structure factor.

Conventions (one Cartesian frame throughout: a ∥ x, b in the xy-plane; rows of A are a, b, c):
  * U_cart: symmetric 3×3 displacement tensor in Å² (Cartesian);
  * U*: the dimensionless fractional tensor <δ δᵀ> of the fractional displacement δ = A* u, so U* = A* U_cart A*ᵀ with A* = inv(A)ᵀ;
  * Debye–Waller factor of a reflection h (Miller indices): exp(-2 π² hᵀ U* h). An isotropic U_cart = u·I gives exp(-2π² u |h*|²)
    = exp(-B s²) with B = 8π²u (exact; tests/test_v2251_adp.py);
  * a symmetry operation x' = R x + t (R fractional) maps U* to R U* Rᵀ; a site's U* must satisfy U* = R U* Rᵀ for every
    operation of its site symmetry (International Tables Vol. C, 8.3; Peterse & Palm 1966).
Source: standard crystallographic convention; the checks are exact identities, not external data."""
from __future__ import annotations

import numpy as np

_SYM6 = [(0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)]


def direct_basis(cell) -> np.ndarray:
    """Rows a, b, c in the Cartesian frame a ∥ x, b in the xy-plane."""
    a, b, c, al, be, ga = (float(v) for v in cell)
    al, be, ga = np.radians([al, be, ga])
    ca, cb, cg, sg = np.cos(al), np.cos(be), np.cos(ga), np.sin(ga)
    vol = a * b * c * np.sqrt(1 - ca * ca - cb * cb - cg * cg + 2 * ca * cb * cg)
    return np.array([[a, 0, 0],
                     [b * cg, b * sg, 0],
                     [c * cb, c * (ca - cb * cg) / sg, vol / (a * b * sg)]], float)


def reciprocal_u(U_cart: np.ndarray, cell: tuple) -> np.ndarray:
    """U* = A* U_cart A*ᵀ (A* rows = reciprocal vectors a*, b*, c* in the same Cartesian frame)."""
    As = np.linalg.inv(direct_basis(cell)).T
    return As @ np.asarray(U_cart, float) @ As.T


def cartesian_u(Ustar: np.ndarray, cell: tuple) -> np.ndarray:
    """Inverse of reciprocal_u: U_cart = Aᵀ U* A."""
    A = direct_basis(cell)
    return A.T @ np.asarray(Ustar, float) @ A


def dw_factor(h: np.ndarray, Ustar: np.ndarray) -> np.ndarray:
    """exp(-2π² hᵀ U* h) per reflection (h: N×3 Miller indices)."""
    h = np.asarray(h, float)
    q = np.einsum("ni,ij,nj->n", h, Ustar, h)
    return np.exp(-2.0 * np.pi ** 2 * q)


def symmetrize_ustar(Ustar: np.ndarray, rotations) -> np.ndarray:
    """Average of R U* Rᵀ over the site-symmetry rotations (fractional): the closest site-symmetric tensor."""
    Rs = [np.asarray(R, float) for R in rotations] or [np.eye(3)]
    return sum(R @ Ustar @ R.T for R in Rs) / len(Rs)


def allowed_fractional_basis(rotations) -> list[np.ndarray]:
    """Basis of the symmetric 3×3 tensors X with X = R X Rᵀ for all given rotations (the ADP allowed by the site symmetry)."""
    S = []
    for i, j in _SYM6:
        E = np.zeros((3, 3)); E[i, j] = E[j, i] = 1.0
        S.append(E)
    T = np.zeros((6, 6))
    for k, E in enumerate(S):
        Y = symmetrize_ustar(E, rotations)
        T[:, k] = [Y[i, j] for i, j in _SYM6]
    _, sv, vt = np.linalg.svd(T - np.eye(6))
    null = vt[int(np.sum(sv > 1e-8)):]
    return [sum(c * S[k] for k, c in enumerate(vec)) for vec in null]


def cartesian_adp_basis(frac_basis, cell) -> list[np.ndarray]:
    """The allowed tensors in Cartesian form (U_cart = Aᵀ X A), orthonormalised (Frobenius) and oriented so that the
    isotropic tensor has a positive coefficient on the first basis tensor."""
    A = direct_basis(cell)
    C = np.array([(A.T @ X @ A).ravel() for X in frac_basis])
    if len(C) == 0:
        return []
    q, _ = np.linalg.qr(C.T)
    out = [q[:, k].reshape(3, 3) for k in range(q.shape[1])]
    out = [0.5 * (M + M.T) for M in out]
    iso = np.eye(3).ravel()
    # put the isotropic direction first when it lies in the space (always for a crystallographic site)
    proj = np.array([np.dot(M.ravel(), iso) for M in out])
    if np.any(np.abs(proj) > 1e-9):
        e0 = sum(p * M for p, M in zip(proj, out)); e0 = e0 / np.linalg.norm(e0)
        rest = [M - np.dot(M.ravel(), e0.ravel()) * e0 for M in out]
        basis = [e0]
        for M in rest:
            for B in basis[1:]:
                M = M - np.dot(M.ravel(), B.ravel()) * B
            n = np.linalg.norm(M)
            if n > 1e-9:
                basis.append(M / n)
        out = basis[:len(out)]
    return out
