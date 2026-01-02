"""
4-Vector Parser Module

This module parses C++ ROOT and Python code to extract TLorentzVector
4-momentum vectors for physics calculations.
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple
import re
import math


@dataclass
class FourVector:
    """
    Represents a 4-momentum vector.
    
    Can be initialized with Cartesian (px, py, pz, E) or
    cylindrical (pt, eta, phi, m) coordinates.
    
    Attributes:
        px: x-component of momentum
        py: y-component of momentum
        pz: z-component of momentum
        E: Energy
    """
    
    px: float
    py: float
    pz: float
    E: float
    
    @classmethod
    def from_pt_eta_phi_m(
        cls,
        pt: float,
        eta: float,
        phi: float,
        m: float
    ) -> "FourVector":
        """
        Create 4-vector from cylindrical coordinates.
        
        Physics formulas:
          px = pt * cos(phi)
          py = pt * sin(phi)
          pz = pt * sinh(eta)
          E = sqrt(px^2 + py^2 + pz^2 + m^2)
        
        Args:
            pt: Transverse momentum
            eta: Pseudorapidity
            phi: Azimuthal angle (radians)
            m: Mass
            
        Returns:
            FourVector instance
        """
        px = pt * math.cos(phi)
        py = pt * math.sin(phi)
        pz = pt * math.sinh(eta)
        E = math.sqrt(px**2 + py**2 + pz**2 + m**2)
        
        return cls(px=px, py=py, pz=pz, E=E)
    
    def pt(self) -> float:
        """Calculate transverse momentum."""
        return math.sqrt(self.px**2 + self.py**2)
    
    def eta(self) -> float:
        """Calculate pseudorapidity."""
        p = math.sqrt(self.px**2 + self.py**2 + self.pz**2)
        if p == 0:
            return 0.0
        
        # Handle special case: particle along z-axis (pt = 0)
        pt = math.sqrt(self.px**2 + self.py**2)
        if pt < 1e-10:
            # Use sign of pz to determine if forward or backward
            return float('inf') if self.pz > 0 else float('-inf')
        
        return 0.5 * math.log((p + self.pz) / (p - self.pz))
    
    def phi(self) -> float:
        """Calculate azimuthal angle."""
        return math.atan2(self.py, self.px)
    
    def mass(self) -> float:
        """Calculate invariant mass."""
        m2 = self.E**2 - (self.px**2 + self.py**2 + self.pz**2)
        return math.sqrt(max(0, m2))  # Protect against numerical errors


class FourVectorParser:
    """
    Parser for extracting 4-vectors from code.
    
    Supports parsing of:
    - ROOT C++ TLorentzVector constructors
    - SetPtEtaPhiM/SetPxPyPzE method calls
    - Python vector library syntax
    """
    
    def __init__(self):
        """Initialize parser with regex patterns."""
        # Number pattern: matches integers and floats (10, 10.0, 1.5e-3, etc.)
        num = r'([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)'
        
        # TLorentzVector varname(px, py, pz, E) or TLorentzVector(px, py, pz, E)
        self.px_py_pz_e_pattern = re.compile(
            rf'TLorentzVector\s+\w+\s*\(\s*{num}\s*,\s*{num}\s*,\s*{num}\s*,\s*{num}\s*\)'
        )
        
        # SetPtEtaPhiM(pt, eta, phi, m)
        self.set_pt_eta_phi_m_pattern = re.compile(
            rf'SetPtEtaPhiM\s*\(\s*{num}\s*,\s*{num}\s*,\s*{num}\s*,\s*{num}\s*\)'
        )
        
        # SetPxPyPzE(px, py, pz, E)
        self.set_px_py_pz_e_pattern = re.compile(
            rf'SetPxPyPzE\s*\(\s*{num}\s*,\s*{num}\s*,\s*{num}\s*,\s*{num}\s*\)'
        )
        
        # Python vector.obj(px=..., py=..., pz=..., E=...)
        self.python_vector_pattern = re.compile(
            rf'vector\.obj\s*\(\s*px\s*=\s*{num}\s*,\s*py\s*=\s*{num}\s*,\s*pz\s*=\s*{num}\s*,\s*(?:E|energy)\s*=\s*{num}\s*\)'
        )
    
    def parse_root_cpp(self, code: str) -> List[FourVector]:
        """
        Parse ROOT C++ code to extract 4-vectors.
        
        Recognizes:
          - TLorentzVector(px, py, pz, E)
          - vector.SetPxPyPzE(px, py, pz, E)
          - vector.SetPtEtaPhiM(pt, eta, phi, m)
        
        Args:
            code: C++ ROOT code string
            
        Returns:
            List of extracted FourVector objects
        """
        vectors = []
        
        # Parse TLorentzVector(px, py, pz, E)
        for match in self.px_py_pz_e_pattern.finditer(code):
            px, py, pz, E = map(float, match.groups())
            vectors.append(FourVector(px=px, py=py, pz=pz, E=E))
        
        # Parse SetPxPyPzE(px, py, pz, E)
        for match in self.set_px_py_pz_e_pattern.finditer(code):
            px, py, pz, E = map(float, match.groups())
            vectors.append(FourVector(px=px, py=py, pz=pz, E=E))
        
        # Parse SetPtEtaPhiM(pt, eta, phi, m)
        for match in self.set_pt_eta_phi_m_pattern.finditer(code):
            pt, eta, phi, m = map(float, match.groups())
            vectors.append(FourVector.from_pt_eta_phi_m(pt, eta, phi, m))
        
        return vectors
    
    def parse_python(self, code: str) -> List[FourVector]:
        """
        Parse Python code to extract 4-vectors.
        
        Recognizes:
          - vector.obj(px=..., py=..., pz=..., E=...)
          - vector.obj(px=..., py=..., pz=..., energy=...)
        
        Args:
            code: Python code string
            
        Returns:
            List of extracted FourVector objects
        """
        vectors = []
        
        # Parse vector.obj(px=..., py=..., pz=..., E/energy=...)
        for match in self.python_vector_pattern.finditer(code):
            px, py, pz, E = map(float, match.groups())
            vectors.append(FourVector(px=px, py=py, pz=pz, E=E))
        
        return vectors
    
    def parse(self, code: str, language: str = "cpp") -> List[FourVector]:
        """
        Parse code to extract 4-vectors.
        
        Args:
            code: Source code string
            language: Programming language ("cpp" or "python")
            
        Returns:
            List of extracted FourVector objects
            
        Raises:
            ValueError: If language is not supported
        """
        if language.lower() in ("cpp", "c++", "root"):
            return self.parse_root_cpp(code)
        elif language.lower() in ("python", "py"):
            return self.parse_python(code)
        else:
            raise ValueError(f"Unsupported language: {language}")


def parse_root_cpp(code: str) -> List[FourVector]:
    """
    Convenience function to parse ROOT C++ code.
    
    Args:
        code: C++ ROOT code string
        
    Returns:
        List of extracted FourVector objects
    """
    parser = FourVectorParser()
    return parser.parse_root_cpp(code)


def parse_python(code: str) -> List[FourVector]:
    """
    Convenience function to parse Python code.
    
    Args:
        code: Python code string
        
    Returns:
        List of extracted FourVector objects
    """
    parser = FourVectorParser()
    return parser.parse_python(code)
    
    def __init__(self):
        """Initialize parser with regex patterns."""
        self.patterns = {}
        # Will be populated in Phase 5
    
    def parse_root_cpp(self, code: str) -> List[FourVector]:
        """
        Parse ROOT C++ code to extract 4-vectors.
        
        Args:
            code: C++ code string
            
        Returns:
            List of extracted FourVector objects
        """
        raise NotImplementedError("Will be implemented in Phase 5")
    
    def parse_python(self, code: str) -> List[FourVector]:
        """
        Parse Python code to extract 4-vectors.
        
        Args:
            code: Python code string
            
        Returns:
            List of extracted FourVector objects
        """
        raise NotImplementedError("Will be implemented in Phase 5")
    
    def _extract_vector_constructors(self, code: str) -> List[tuple]:
        """Extract TLorentzVector constructor calls."""
        raise NotImplementedError("Will be implemented in Phase 5")
    
    def _extract_pt_eta_phi_m(self, code: str) -> List[tuple]:
        """Extract SetPtEtaPhiM method calls."""
        raise NotImplementedError("Will be implemented in Phase 5")
