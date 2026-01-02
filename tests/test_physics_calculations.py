"""
Tests for Physics Calculations

Tests invariant mass, delta R, and other HEP calculations.
"""

import pytest
import math
from src.physics.parser import FourVector
from src.physics.calculations import (
    invariant_mass, delta_r, add_vectors, pt, eta, phi, mass,
    delta_phi, delta_eta
)


class TestInvariantMass:
    """Test invariant mass calculations."""
    
    def test_single_massless_particle(self):
        """Test mass of single massless particle."""
        v = FourVector(px=3.0, py=4.0, pz=0.0, E=5.0)
        
        m = invariant_mass(v)
        
        assert abs(m - 0.0) < 1e-10
    
    def test_single_massive_particle(self):
        """Test mass of single massive particle."""
        # At rest: E = m, p = 0
        v = FourVector(px=0.0, py=0.0, pz=0.0, E=91.2)
        
        m = invariant_mass(v)
        
        assert abs(m - 91.2) < 1e-10
    
    def test_two_particle_system(self):
        """Test invariant mass of two-particle system."""
        # Two muons back-to-back in transverse plane
        v1 = FourVector(px=50.0, py=0.0, pz=0.0, E=50.0)
        v2 = FourVector(px=-50.0, py=0.0, pz=0.0, E=50.0)
        
        m = invariant_mass([v1, v2])
        
        # Total system: E=100, p=0, so m=100
        assert abs(m - 100.0) < 1e-10
    
    def test_z_boson_decay(self):
        """Test Z → μμ invariant mass (realistic example)."""
        # Two muons from Z decay
        muon1 = FourVector.from_pt_eta_phi_m(50.0, 0.5, 0.0, 0.105)
        muon2 = FourVector.from_pt_eta_phi_m(45.0, -0.3, 3.14, 0.105)
        
        m = invariant_mass([muon1, muon2])
        
        # Should be close to Z mass (91.2 GeV)
        # Exact value depends on kinematics
        assert m > 0.0  # Sanity check
    
    def test_three_particle_system(self):
        """Test mass of three-particle system."""
        v1 = FourVector(px=10.0, py=0.0, pz=0.0, E=10.0)
        v2 = FourVector(px=0.0, py=10.0, pz=0.0, E=10.0)
        v3 = FourVector(px=0.0, py=0.0, pz=10.0, E=10.0)
        
        m = invariant_mass([v1, v2, v3])
        
        # Total: E=30, px=10, py=10, pz=10
        # m^2 = 900 - 300 = 600
        expected = math.sqrt(600)
        assert abs(m - expected) < 1e-6
    
    def test_empty_vector_list_raises_error(self):
        """Test that empty list raises ValueError."""
        with pytest.raises(ValueError, match="Cannot calculate mass of empty"):
            invariant_mass([])
    
    def test_negative_mass_squared_raises_error(self):
        """Test that unphysical configuration raises ValueError."""
        # Unphysical: E < p
        v = FourVector(px=100.0, py=0.0, pz=0.0, E=50.0)
        
        with pytest.raises(ValueError, match="Negative mass squared"):
            invariant_mass(v)


class TestDeltaR:
    """Test ΔR angular separation."""
    
    def test_identical_vectors(self):
        """Test ΔR of identical vectors is zero."""
        v1 = FourVector.from_pt_eta_phi_m(50.0, 0.5, 1.0, 0.0)
        v2 = FourVector.from_pt_eta_phi_m(30.0, 0.5, 1.0, 0.0)
        
        dr = delta_r(v1, v2)
        
        assert abs(dr - 0.0) < 1e-10
    
    def test_eta_separation_only(self):
        """Test ΔR with only η difference."""
        v1 = FourVector.from_pt_eta_phi_m(50.0, 0.0, 0.0, 0.0)
        v2 = FourVector.from_pt_eta_phi_m(50.0, 1.0, 0.0, 0.0)
        
        dr = delta_r(v1, v2)
        
        # Δη = 1.0, Δφ = 0.0, so ΔR = 1.0
        assert abs(dr - 1.0) < 1e-10
    
    def test_phi_separation_only(self):
        """Test ΔR with only φ difference."""
        v1 = FourVector.from_pt_eta_phi_m(50.0, 0.0, 0.0, 0.0)
        v2 = FourVector.from_pt_eta_phi_m(50.0, 0.0, 1.0, 0.0)
        
        dr = delta_r(v1, v2)
        
        # Δη = 0.0, Δφ = 1.0, so ΔR = 1.0
        assert abs(dr - 1.0) < 1e-10
    
    def test_combined_separation(self):
        """Test ΔR with both η and φ differences."""
        v1 = FourVector.from_pt_eta_phi_m(50.0, 0.0, 0.0, 0.0)
        v2 = FourVector.from_pt_eta_phi_m(50.0, 0.6, 0.8, 0.0)
        
        dr = delta_r(v1, v2)
        
        # Δη = 0.6, Δφ = 0.8, so ΔR = sqrt(0.36 + 0.64) = 1.0
        assert abs(dr - 1.0) < 1e-10
    
    def test_phi_wrapping_positive(self):
        """Test φ wrapping for angles > π."""
        v1 = FourVector.from_pt_eta_phi_m(50.0, 0.0, 3.0, 0.0)
        v2 = FourVector.from_pt_eta_phi_m(50.0, 0.0, -3.0, 0.0)
        
        dr = delta_r(v1, v2)
        
        # Δφ raw = 6.0, wrapped = 6.0 - 2π ≈ -0.283
        # Should give small ΔR, not large
        assert dr < 1.0
    
    def test_phi_wrapping_negative(self):
        """Test φ wrapping for angles < -π."""
        v1 = FourVector.from_pt_eta_phi_m(50.0, 0.0, -3.0, 0.0)
        v2 = FourVector.from_pt_eta_phi_m(50.0, 0.0, 3.0, 0.0)
        
        dr = delta_r(v1, v2)
        
        # Wrapped Δφ should be small
        assert dr < 1.0


class TestAddVectors:
    """Test four-vector addition."""
    
    def test_add_two_vectors(self):
        """Test adding two vectors."""
        v1 = FourVector(px=10.0, py=20.0, pz=30.0, E=50.0)
        v2 = FourVector(px=5.0, py=10.0, pz=15.0, E=25.0)
        
        result = add_vectors([v1, v2])
        
        assert result.px == 15.0
        assert result.py == 30.0
        assert result.pz == 45.0
        assert result.E == 75.0
    
    def test_add_three_vectors(self):
        """Test adding three vectors."""
        v1 = FourVector(px=1.0, py=2.0, pz=3.0, E=4.0)
        v2 = FourVector(px=5.0, py=6.0, pz=7.0, E=8.0)
        v3 = FourVector(px=9.0, py=10.0, pz=11.0, E=12.0)
        
        result = add_vectors([v1, v2, v3])
        
        assert result.px == 15.0
        assert result.py == 18.0
        assert result.pz == 21.0
        assert result.E == 24.0
    
    def test_add_opposite_vectors(self):
        """Test adding opposite vectors cancels."""
        v1 = FourVector(px=10.0, py=20.0, pz=30.0, E=50.0)
        v2 = FourVector(px=-10.0, py=-20.0, pz=-30.0, E=50.0)
        
        result = add_vectors([v1, v2])
        
        assert abs(result.px) < 1e-10
        assert abs(result.py) < 1e-10
        assert abs(result.pz) < 1e-10
        assert result.E == 100.0
    
    def test_add_empty_list_raises_error(self):
        """Test that empty list raises ValueError."""
        with pytest.raises(ValueError, match="Cannot add empty"):
            add_vectors([])


class TestKinematicAccessors:
    """Test pt, eta, phi, mass accessor functions."""
    
    def test_pt_accessor(self):
        """Test pt() accessor function."""
        v = FourVector(px=3.0, py=4.0, pz=0.0, E=5.0)
        
        assert pt(v) == 5.0
    
    def test_eta_accessor(self):
        """Test eta() accessor function."""
        v = FourVector.from_pt_eta_phi_m(50.0, 1.5, 0.0, 0.0)
        
        assert abs(eta(v) - 1.5) < 1e-6
    
    def test_phi_accessor(self):
        """Test phi() accessor function."""
        v = FourVector.from_pt_eta_phi_m(50.0, 0.0, 2.0, 0.0)
        
        assert abs(phi(v) - 2.0) < 1e-6
    
    def test_mass_accessor(self):
        """Test mass() accessor function."""
        v = FourVector(px=0.0, py=0.0, pz=0.0, E=125.0)
        
        assert mass(v) == 125.0


class TestDeltaPhiDeltaEta:
    """Test Δφ and Δη helper functions."""
    
    def test_delta_phi(self):
        """Test Δφ calculation."""
        v1 = FourVector.from_pt_eta_phi_m(50.0, 0.0, 0.0, 0.0)
        v2 = FourVector.from_pt_eta_phi_m(50.0, 0.0, 1.5, 0.0)
        
        dphi = delta_phi(v1, v2)
        
        assert abs(dphi + 1.5) < 1e-10  # v1.phi - v2.phi = -1.5
    
    def test_delta_phi_wrapping(self):
        """Test Δφ wrapping."""
        v1 = FourVector.from_pt_eta_phi_m(50.0, 0.0, 3.0, 0.0)
        v2 = FourVector.from_pt_eta_phi_m(50.0, 0.0, -3.0, 0.0)
        
        dphi = delta_phi(v1, v2)
        
        # Should wrap to small value, not ±6
        assert abs(dphi) < 1.0
    
    def test_delta_eta(self):
        """Test Δη calculation."""
        v1 = FourVector.from_pt_eta_phi_m(50.0, 1.0, 0.0, 0.0)
        v2 = FourVector.from_pt_eta_phi_m(50.0, 0.5, 0.0, 0.0)
        
        deta = delta_eta(v1, v2)
        
        assert abs(deta - 0.5) < 1e-10
