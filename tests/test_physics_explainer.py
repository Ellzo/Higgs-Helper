"""
Tests for Code Explainer and Translator

Tests ROOT code explanation and Python translation functionality.
"""

import pytest
from src.physics.code_explainer import CodeExplainer, explain_root_code, translate_to_python


class TestCodeExplainer:
    """Test CodeExplainer pattern recognition and explanation."""
    
    def test_initialize_explainer(self):
        """Test CodeExplainer initialization."""
        explainer = CodeExplainer()
        
        assert len(explainer.root_patterns) > 0
        assert len(explainer.explanations) > 0
        assert len(explainer.python_equivalents) > 0
    
    def test_identify_tlorentzvector_construction(self):
        """Test identifying TLorentzVector construction."""
        code = "TLorentzVector muon(10.0, 20.0, 30.0, 50.0);"
        explainer = CodeExplainer()
        
        patterns = explainer._identify_root_patterns(code)
        
        assert 'four_vector_construction' in patterns
    
    def test_identify_set_pt_eta_phi_m(self):
        """Test identifying SetPtEtaPhiM pattern."""
        code = "muon.SetPtEtaPhiM(50.0, 1.0, 0.0, 0.105);"
        explainer = CodeExplainer()
        
        patterns = explainer._identify_root_patterns(code)
        
        assert 'set_pt_eta_phi_m' in patterns
    
    def test_identify_invariant_mass(self):
        """Test identifying invariant mass calculation."""
        code = "double mass = dimuon.M();"
        explainer = CodeExplainer()
        
        patterns = explainer._identify_root_patterns(code)
        
        assert 'invariant_mass' in patterns
    
    def test_identify_delta_r(self):
        """Test identifying ΔR calculation."""
        code = "double dr = muon1.DeltaR(muon2);"
        explainer = CodeExplainer()
        
        patterns = explainer._identify_root_patterns(code)
        
        assert 'delta_r_separation' in patterns
    
    def test_identify_tfile_operations(self):
        """Test identifying TFile operations."""
        code = 'TFile *file = new TFile("data.root");'
        explainer = CodeExplainer()
        
        patterns = explainer._identify_root_patterns(code)
        
        assert 'open_root_file' in patterns
    
    def test_identify_histogram_creation(self):
        """Test identifying histogram creation."""
        code = 'TH1F *h = new TH1F("h", "Mass", 100, 0, 200);'
        explainer = CodeExplainer()
        
        patterns = explainer._identify_root_patterns(code)
        
        assert 'create_1d_histogram' in patterns
    
    def test_identify_pt_cut(self):
        """Test identifying pT cut pattern."""
        code = "if (muon.pt > 20.0) { ... }"
        explainer = CodeExplainer()
        
        patterns = explainer._identify_root_patterns(code)
        
        assert 'pt_cut' in patterns
    
    def test_identify_multiple_patterns(self):
        """Test identifying multiple patterns in code."""
        code = """
        TLorentzVector muon(10, 20, 30, 40);
        double pt = muon.Pt();
        double mass = muon.M();
        """
        explainer = CodeExplainer()
        
        patterns = explainer._identify_root_patterns(code)
        
        assert 'four_vector_construction' in patterns
        assert 'transverse_momentum' in patterns
        assert 'invariant_mass' in patterns
    
    def test_explain_empty_code(self):
        """Test explanation for code with no patterns."""
        code = "int x = 5;"
        explainer = CodeExplainer()
        
        explanation = explainer.explain(code)
        
        assert "No recognizable ROOT physics patterns" in explanation
    
    def test_explain_four_vector_code(self):
        """Test explanation for four-vector code."""
        code = "TLorentzVector muon(10.0, 20.0, 30.0, 50.0);"
        explainer = CodeExplainer()
        
        explanation = explainer.explain(code)
        
        assert "four-vector" in explanation.lower()
        assert "Cartesian" in explanation
    
    def test_explain_includes_python_equivalent(self):
        """Test that explanation includes Python equivalent."""
        code = "TLorentzVector muon(10.0, 20.0, 30.0, 50.0);"
        explainer = CodeExplainer()
        
        explanation = explainer.explain(code)
        
        assert "Python equivalent" in explanation
        assert "vector.obj" in explanation
    
    def test_explain_python_not_supported(self):
        """Test that Python code explanation returns message."""
        code = "x = 5"
        explainer = CodeExplainer()
        
        explanation = explainer.explain(code, language="python")
        
        assert "only available for ROOT C++" in explanation


class TestPythonTranslation:
    """Test ROOT C++ to Python translation."""
    
    def test_translate_tlorentzvector(self):
        """Test translating TLorentzVector construction."""
        code = "TLorentzVector muon(10.0, 20.0, 30.0, 50.0);"
        explainer = CodeExplainer()
        
        python = explainer.translate_to_python(code)
        
        assert "import vector" in python
        assert "vector.obj" in python
        assert "px=10.0" in python
        assert "E=50.0" in python
    
    def test_translate_set_pt_eta_phi_m(self):
        """Test translating SetPtEtaPhiM."""
        code = "muon.SetPtEtaPhiM(50.0, 1.0, 0.0, 0.105);"
        explainer = CodeExplainer()
        
        python = explainer.translate_to_python(code)
        
        assert "vector.obj" in python
        assert "pt=50.0" in python
        assert "eta=1.0" in python
        assert "phi=0.0" in python
        assert "mass=0.105" in python
    
    def test_translate_method_calls(self):
        """Test translating method calls like .M(), .Pt()."""
        code = """
        double mass = muon.M();
        double pt = muon.Pt();
        """
        explainer = CodeExplainer()
        
        python = explainer.translate_to_python(code)
        
        assert ".mass" in python
        assert ".pt" in python
    
    def test_translate_tfile_open(self):
        """Test translating TFile::Open."""
        code = 'TFile *file = new TFile("data.root");'
        explainer = CodeExplainer()
        
        python = explainer.translate_to_python(code)
        
        assert "import uproot" in python
        assert 'uproot.open("data.root")' in python
    
    def test_translate_tree_get(self):
        """Test translating tree Get operation."""
        code = 'file->Get("Events");'
        explainer = CodeExplainer()
        
        python = explainer.translate_to_python(code)
        
        assert '["Events"]' in python
    
    def test_translate_includes_imports(self):
        """Test that translation includes necessary imports."""
        code = "TLorentzVector v(1, 2, 3, 4);"
        explainer = CodeExplainer()
        
        python = explainer.translate_to_python(code)
        
        assert "import uproot" in python
        assert "import awkward" in python
        assert "import vector" in python
        assert "import numpy" in python
    
    def test_translate_histogram(self):
        """Test translating histogram creation."""
        code = 'TH1F *h = new TH1F("h", "Mass", 100, 0.0, 200.0);'
        explainer = CodeExplainer()
        
        python = explainer.translate_to_python(code)
        
        assert "np.histogram" in python
        assert "bins=100" in python


class TestConvenienceFunctions:
    """Test module-level convenience functions."""
    
    def test_explain_root_code_function(self):
        """Test explain_root_code() convenience function."""
        code = "TLorentzVector muon(10.0, 20.0, 30.0, 50.0);"
        
        explanation = explain_root_code(code)
        
        assert "four-vector" in explanation.lower()
        assert len(explanation) > 0
    
    def test_translate_to_python_function(self):
        """Test translate_to_python() convenience function."""
        code = "TLorentzVector muon(10.0, 20.0, 30.0, 50.0);"
        
        python = translate_to_python(code)
        
        assert "import vector" in python
        assert "vector.obj" in python


class TestComplexCodeExamples:
    """Test explanation and translation of complex code snippets."""
    
    def test_z_to_muons_analysis(self):
        """Test realistic Z → μμ analysis code."""
        code = """
        TLorentzVector muon1, muon2;
        muon1.SetPtEtaPhiM(50.0, 0.5, 0.0, 0.105);
        muon2.SetPtEtaPhiM(45.0, -0.3, 3.14, 0.105);
        
        TLorentzVector dimuon = muon1 + muon2;
        double mass = dimuon.M();
        
        if (mass > 60.0 && mass < 120.0) {
            hist->Fill(mass);
        }
        """
        explainer = CodeExplainer()
        
        patterns = explainer._identify_root_patterns(code)
        
        # Should identify multiple patterns
        assert len(patterns) >= 3
        assert 'set_pt_eta_phi_m' in patterns
        assert 'invariant_mass' in patterns
        assert 'fill_histogram' in patterns
    
    def test_file_tree_analysis(self):
        """Test file and tree analysis code."""
        code = """
        TFile *file = TFile::Open("events.root");
        TTree *tree = (TTree*)file->Get("Events");
        
        int nEntries = tree->GetEntries();
        for (int i = 0; i < nEntries; i++) {
            tree->GetEntry(i);
        }
        """
        explainer = CodeExplainer()
        
        patterns = explainer._identify_root_patterns(code)
        
        assert 'open_root_file' in patterns
        assert 'get_tree_or_object' in patterns
        assert 'get_num_entries' in patterns
        assert 'read_tree_entry' in patterns
