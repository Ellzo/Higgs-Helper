"""
Physics Calculations Module

This module provides standard particle physics calculations including
invariant mass, angular separations, and kinematic variables.
"""

from typing import List, Union
import math
from .parser import FourVector


def invariant_mass(vectors: Union[FourVector, List[FourVector]]) -> float:
    """
    Calculate invariant mass of a system of particles.
    
    The invariant mass is calculated as:
    M² = (ΣE)² - (Σpx)² - (Σpy)² - (Σpz)²
    
    Args:
        vectors: Single FourVector or list of 4-momentum vectors
        
    Returns:
        Invariant mass in GeV/c²
    """
    if isinstance(vectors, FourVector):
        vectors = [vectors]
    
    if not vectors:
        raise ValueError("Cannot calculate mass of empty vector list")
    
    # Sum all components
    total_E = sum(v.E for v in vectors)
    total_px = sum(v.px for v in vectors)
    total_py = sum(v.py for v in vectors)
    total_pz = sum(v.pz for v in vectors)
    
    # m² = E² - p²
    mass_squared = total_E**2 - (total_px**2 + total_py**2 + total_pz**2)
    
    # Handle numerical precision issues
    if mass_squared < 0 and mass_squared > -1e-10:
        mass_squared = 0.0
    elif mass_squared < 0:
        raise ValueError(f"Negative mass squared: {mass_squared}")
    
    return math.sqrt(mass_squared)


def delta_r(v1: FourVector, v2: FourVector) -> float:
    """
    Calculate ΔR separation between two particles.
    
    ΔR = √(Δη² + Δφ²)
    
    Args:
        v1: First 4-vector
        v2: Second 4-vector
        
    Returns:
        ΔR separation
    """
    delta_eta = v1.eta() - v2.eta()
    delta_phi = v1.phi() - v2.phi()
    
    # Wrap delta_phi to [-π, π]
    while delta_phi > math.pi:
        delta_phi -= 2 * math.pi
    while delta_phi < -math.pi:
        delta_phi += 2 * math.pi
    
    return math.sqrt(delta_eta**2 + delta_phi**2)


def pt(vector: FourVector) -> float:
    """
    Calculate transverse momentum.
    
    pT = √(px² + py²)
    
    Args:
        vector: 4-momentum vector
        
    Returns:
        Transverse momentum in GeV/c
    """
    return vector.pt()


def eta(vector: FourVector) -> float:
    """
    Calculate pseudorapidity.
    
    η = -ln(tan(θ/2)) where θ is the polar angle
    
    Args:
        vector: 4-momentum vector
        
    Returns:
        Pseudorapidity
    """
    return vector.eta()


def phi(vector: FourVector) -> float:
    """
    Calculate azimuthal angle.
    
    φ = atan2(py, px)
    
    Args:
        vector: 4-momentum vector
        
    Returns:
        Azimuthal angle in radians
    """
    return vector.phi()


def add_vectors(vectors: List[FourVector]) -> FourVector:
    """
    Add 4-vectors component-wise.
    
    Args:
        vectors: List of 4-vectors to sum
        
    Returns:
        Summed 4-vector
    """
    if not vectors:
        raise ValueError("Cannot add empty vector list")
    
    total_px = sum(v.px for v in vectors)
    total_py = sum(v.py for v in vectors)
    total_pz = sum(v.pz for v in vectors)
    total_E = sum(v.E for v in vectors)
    
    return FourVector(px=total_px, py=total_py, pz=total_pz, E=total_E)


def mass(vector: FourVector) -> float:
    """
    Calculate rest mass of a particle.
    
    m² = E² - px² - py² - pz²
    
    Args:
        vector: 4-momentum vector
        
    Returns:
        Rest mass in GeV/c²
    """
    return vector.mass()


def delta_phi(v1: FourVector, v2: FourVector) -> float:
    """
    Calculate Δφ between two vectors, wrapped to [-π, π].
    
    Args:
        v1: First four-vector
        v2: Second four-vector
        
    Returns:
        Azimuthal separation Δφ in radians
    """
    delta = v1.phi() - v2.phi()
    
    # Wrap to [-π, π]
    while delta > math.pi:
        delta -= 2 * math.pi
    while delta < -math.pi:
        delta += 2 * math.pi
    
    return delta


def delta_eta(v1: FourVector, v2: FourVector) -> float:
    """
    Calculate Δη between two vectors.
    
    Args:
        v1: First four-vector
        v2: Second four-vector
        
    Returns:
        Pseudorapidity separation Δη
    """
    return v1.eta() - v2.eta()
