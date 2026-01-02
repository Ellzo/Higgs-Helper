"""
Tests for Physics 4-Vector Parser

Tests the FourVector dataclass and FourVectorParser functionality.
"""

import pytest
import math
from src.physics.parser import FourVector, FourVectorParser, parse_root_cpp, parse_python


class TestFourVector:
    """Test FourVector dataclass and coordinate transformations."""
    
    def test_cartesian_initialization(self):
        """Test creating FourVector with Cartesian coordinates."""
        v = FourVector(px=10.0, py=20.0, pz=30.0, E=50.0)
        
        assert v.px == 10.0
        assert v.py == 20.0
        assert v.pz == 30.0
        assert v.E == 50.0
    
    def test_pt_calculation(self):
        """Test transverse momentum calculation."""
        v = FourVector(px=3.0, py=4.0, pz=0.0, E=5.0)
        
        # pt = sqrt(px^2 + py^2) = sqrt(9 + 16) = 5.0
        assert abs(v.pt() - 5.0) < 1e-10
    
    def test_eta_calculation(self):
        """Test pseudorapidity calculation."""
        # Forward particle (pz > 0, along z-axis)
        v1 = FourVector(px=0.0, py=0.0, pz=10.0, E=10.0)
        eta1 = v1.eta()
        assert math.isinf(eta1) and eta1 > 0  # Forward direction → +∞
        
        # Backward particle (pz < 0, along z-axis)
        v2 = FourVector(px=0.0, py=0.0, pz=-10.0, E=10.0)
        eta2 = v2.eta()
        assert math.isinf(eta2) and eta2 < 0  # Backward direction → -∞
        
        # Central particle (pz ~ 0)
        v3 = FourVector(px=10.0, py=0.0, pz=0.0, E=10.0)
        eta3 = v3.eta()
        assert abs(eta3) < 1e-10  # Near zero
    
    def test_phi_calculation(self):
        """Test azimuthal angle calculation."""
        # Along x-axis: phi = 0
        v1 = FourVector(px=10.0, py=0.0, pz=0.0, E=10.0)
        assert abs(v1.phi() - 0.0) < 1e-10
        
        # Along y-axis: phi = π/2
        v2 = FourVector(px=0.0, py=10.0, pz=0.0, E=10.0)
        assert abs(v2.phi() - math.pi/2) < 1e-10
        
        # Along -x-axis: phi = π
        v3 = FourVector(px=-10.0, py=0.0, pz=0.0, E=10.0)
        assert abs(abs(v3.phi()) - math.pi) < 1e-10
    
    def test_mass_calculation(self):
        """Test invariant mass calculation."""
        # Massless particle: E = p
        v1 = FourVector(px=3.0, py=4.0, pz=0.0, E=5.0)
        assert abs(v1.mass() - 0.0) < 1e-10
        
        # Massive particle
        v2 = FourVector(px=0.0, py=0.0, pz=0.0, E=10.0)
        assert abs(v2.mass() - 10.0) < 1e-10
    
    def test_from_pt_eta_phi_m(self):
        """Test construction from cylindrical coordinates."""
        pt, eta, phi, m = 50.0, 0.5, 0.0, 0.0
        
        v = FourVector.from_pt_eta_phi_m(pt, eta, phi, m)
        
        # Verify conversion roundtrip
        assert abs(v.pt() - pt) < 1e-6
        assert abs(v.eta() - eta) < 1e-6
        assert abs(v.phi() - phi) < 1e-6
        assert abs(v.mass() - m) < 1e-6
    
    def test_from_pt_eta_phi_m_massive(self):
        """Test construction with non-zero mass."""
        pt, eta, phi, m = 30.0, 1.0, 1.57, 91.2  # Z boson-like
        
        v = FourVector.from_pt_eta_phi_m(pt, eta, phi, m)
        
        # Verify coordinates
        assert abs(v.pt() - pt) < 1e-4
        assert abs(v.eta() - eta) < 1e-4
        assert abs(v.phi() - phi) < 1e-4
        assert abs(v.mass() - m) < 1e-4


class TestFourVectorParser:
    """Test FourVectorParser for extracting vectors from code."""
    
    def test_parse_tlorentzvector_cartesian(self):
        """Test parsing TLorentzVector(px, py, pz, E) syntax."""
        code = "TLorentzVector v(10.0, 20.0, 30.0, 50.0);"
        parser = FourVectorParser()
        
        vectors = parser.parse_root_cpp(code)
        
        assert len(vectors) == 1
        v = vectors[0]
        assert v.px == 10.0
        assert v.py == 20.0
        assert v.pz == 30.0
        assert v.E == 50.0
    
    def test_parse_multiple_vectors(self):
        """Test parsing multiple TLorentzVector instances."""
        code = """
        TLorentzVector muon1(10.0, 20.0, 30.0, 40.0);
        TLorentzVector muon2(5.0, 10.0, 15.0, 20.0);
        """
        parser = FourVectorParser()
        
        vectors = parser.parse_root_cpp(code)
        
        assert len(vectors) == 2
        assert vectors[0].px == 10.0
        assert vectors[1].px == 5.0
    
    def test_parse_set_pt_eta_phi_m(self):
        """Test parsing SetPtEtaPhiM calls."""
        code = "muon.SetPtEtaPhiM(50.0, 0.5, 0.0, 0.105);"
        parser = FourVectorParser()
        
        vectors = parser.parse_root_cpp(code)
        
        assert len(vectors) == 1
        v = vectors[0]
        assert abs(v.pt() - 50.0) < 1e-4
        assert abs(v.eta() - 0.5) < 1e-4
        assert abs(v.phi() - 0.0) < 1e-4
        assert abs(v.mass() - 0.105) < 1e-4
    
    def test_parse_set_px_py_pz_e(self):
        """Test parsing SetPxPyPzE calls."""
        code = "jet.SetPxPyPzE(100.0, 50.0, 200.0, 250.0);"
        parser = FourVectorParser()
        
        vectors = parser.parse_root_cpp(code)
        
        assert len(vectors) == 1
        v = vectors[0]
        assert v.px == 100.0
        assert v.py == 50.0
        assert v.pz == 200.0
        assert v.E == 250.0
    
    def test_parse_python_vector(self):
        """Test parsing Python vector library syntax."""
        code = "v = vector.obj(px=10.0, py=20.0, pz=30.0, E=50.0)"
        parser = FourVectorParser()
        
        vectors = parser.parse_python(code)
        
        assert len(vectors) == 1
        v = vectors[0]
        assert v.px == 10.0
        assert v.py == 20.0
        assert v.pz == 30.0
        assert v.E == 50.0
    
    def test_parse_python_vector_energy_alias(self):
        """Test parsing Python vector with 'energy' instead of 'E'."""
        code = "v = vector.obj(px=10.0, py=20.0, pz=30.0, energy=50.0)"
        parser = FourVectorParser()
        
        vectors = parser.parse_python(code)
        
        assert len(vectors) == 1
        assert vectors[0].E == 50.0
    
    def test_parse_scientific_notation(self):
        """Test parsing numbers in scientific notation."""
        code = "TLorentzVector v(1.5e2, 2.0e1, 3.5e2, 4.0e2);"
        parser = FourVectorParser()
        
        vectors = parser.parse_root_cpp(code)
        
        assert len(vectors) == 1
        v = vectors[0]
        assert v.px == 150.0
        assert v.py == 20.0
        assert v.pz == 350.0
        assert v.E == 400.0
    
    def test_parse_negative_values(self):
        """Test parsing negative coordinate values."""
        code = "TLorentzVector v(-10.0, -20.0, 30.0, 50.0);"
        parser = FourVectorParser()
        
        vectors = parser.parse_root_cpp(code)
        
        assert len(vectors) == 1
        v = vectors[0]
        assert v.px == -10.0
        assert v.py == -20.0
    
    def test_parse_empty_code(self):
        """Test parsing code with no vectors."""
        code = "int x = 5; double y = 10.0;"
        parser = FourVectorParser()
        
        vectors = parser.parse_root_cpp(code)
        
        assert len(vectors) == 0
    
    def test_parse_generic_api(self):
        """Test generic parse() method with language parameter."""
        code_cpp = "TLorentzVector v(10.0, 20.0, 30.0, 50.0);"
        code_python = "v = vector.obj(px=10.0, py=20.0, pz=30.0, E=50.0)"
        parser = FourVectorParser()
        
        vectors_cpp = parser.parse(code_cpp, language="cpp")
        vectors_python = parser.parse(code_python, language="python")
        
        assert len(vectors_cpp) == 1
        assert len(vectors_python) == 1
        assert vectors_cpp[0].px == vectors_python[0].px
    
    def test_parse_unsupported_language(self):
        """Test that unsupported language raises ValueError."""
        parser = FourVectorParser()
        
        with pytest.raises(ValueError, match="Unsupported language"):
            parser.parse("some code", language="fortran")


class TestConvenienceFunctions:
    """Test module-level convenience functions."""
    
    def test_parse_root_cpp_function(self):
        """Test parse_root_cpp() convenience function."""
        code = "TLorentzVector v(10.0, 20.0, 30.0, 50.0);"
        
        vectors = parse_root_cpp(code)
        
        assert len(vectors) == 1
        assert vectors[0].px == 10.0
    
    def test_parse_python_function(self):
        """Test parse_python() convenience function."""
        code = "v = vector.obj(px=10.0, py=20.0, pz=30.0, E=50.0)"
        
        vectors = parse_python(code)
        
        assert len(vectors) == 1
        assert vectors[0].E == 50.0
