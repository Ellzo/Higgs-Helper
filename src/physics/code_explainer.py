"""
ROOT Code Explainer and Translator

This module provides explanation and Python translation of ROOT C++ code,
helping physicists migrate to PyHEP tools.
"""

from typing import Dict, List, Optional, Tuple
import re


class CodeExplainer:
    """
    Explains ROOT C++ code and suggests Python equivalents.
    
    Maintains a database of common ROOT patterns and their
    explanations, including PyHEP alternatives using uproot,
    awkward, vector, and coffea libraries.
    """
    
    def __init__(self):
        """Initialize code explainer with pattern database."""
        # Number pattern for matching floats
        num = r'[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?'
        
        self.root_patterns = {
            # Four-vector construction
            rf'TLorentzVector\s+\w+\s*\(\s*{num}\s*,\s*{num}\s*,\s*{num}\s*,\s*{num}\s*\)': 
                'four_vector_construction',
            r'\.SetPtEtaPhiM\s*\(': 
                'set_pt_eta_phi_m',
            r'\.SetPxPyPzE\s*\(': 
                'set_px_py_pz_e',
            
            # Four-vector arithmetic
            r'\w+\s*\+\s*\w+.*TLorentzVector': 
                'vector_addition',
            r'\.M\s*\(\s*\)': 
                'invariant_mass',
            r'\.Pt\s*\(\s*\)': 
                'transverse_momentum',
            r'\.Eta\s*\(\s*\)': 
                'pseudorapidity',
            r'\.Phi\s*\(\s*\)': 
                'azimuthal_angle',
            r'\.DeltaR\s*\(': 
                'delta_r_separation',
            
            # File and tree operations
            r'TFile\s*\*\s*\w+\s*=\s*(?:new\s+TFile|TFile::Open)\s*\(': 
                'open_root_file',
            r'->Get\s*\(\s*"': 
                'get_tree_or_object',
            r'TTree\s*\*': 
                'tree_pointer',
            r'->SetBranchAddress\s*\(': 
                'set_branch_address',
            r'->GetEntries\s*\(\s*\)': 
                'get_num_entries',
            r'->GetEntry\s*\(': 
                'read_tree_entry',
            
            # Histograms
            r'TH1[FDI]\s*\*?\s*\w+\s*=\s*new\s+TH1[FDI]': 
                'create_1d_histogram',
            r'TH2[FDI]\s*\*?\s*\w+\s*=\s*new\s+TH2[FDI]': 
                'create_2d_histogram',
            r'->Fill\s*\(': 
                'fill_histogram',
            r'->Draw\s*\(': 
                'draw_histogram',
            
            # Cuts and selections
            r'if\s*\([^)]*\bpt\b[^)]*>': 
                'pt_cut',
            r'if\s*\([^)]*\beta\b[^)]*<': 
                'eta_cut',
            r'if\s*\([^)]*\bDeltaR\b': 
                'delta_r_cut',
            r'if\s*\([^)]*\bM\(\)[^)]*>': 
                'mass_cut',
        }
        
        self.explanations = {
            'four_vector_construction': 
                'Creates a four-vector with Cartesian components (px, py, pz, E)',
            'set_pt_eta_phi_m': 
                'Sets four-vector using cylindrical coordinates (pt, η, φ, m)',
            'set_px_py_pz_e': 
                'Sets four-vector using Cartesian coordinates (px, py, pz, E)',
            'vector_addition': 
                'Adds two four-vectors to combine particle momenta',
            'invariant_mass': 
                'Calculates invariant mass M = √(E² - p²) of the particle',
            'transverse_momentum': 
                'Calculates transverse momentum pt = √(px² + py²)',
            'pseudorapidity': 
                'Calculates pseudorapidity η = -ln(tan(θ/2))',
            'azimuthal_angle': 
                'Calculates azimuthal angle φ = atan2(py, px)',
            'delta_r_separation': 
                'Calculates angular separation ΔR = √(Δη² + Δφ²) between particles',
            'open_root_file': 
                'Opens a ROOT file for reading physics data',
            'get_tree_or_object': 
                'Retrieves a TTree or histogram from the ROOT file',
            'tree_pointer': 
                'Creates a pointer to a TTree containing event data',
            'set_branch_address': 
                'Links a tree branch to a C++ variable for reading',
            'get_num_entries': 
                'Gets the total number of events in the tree',
            'read_tree_entry': 
                'Loads a specific event from the tree',
            'create_1d_histogram': 
                'Creates a 1D histogram for data distribution',
            'create_2d_histogram': 
                'Creates a 2D histogram for correlations',
            'fill_histogram': 
                'Adds a data point to the histogram',
            'draw_histogram': 
                'Displays the histogram on a canvas',
            'pt_cut': 
                'Applies a selection cut on transverse momentum',
            'eta_cut': 
                'Applies a selection cut on pseudorapidity',
            'delta_r_cut': 
                'Applies a selection cut on angular separation',
            'mass_cut': 
                'Applies a selection cut on invariant mass',
        }
        
        self.python_equivalents = {
            'four_vector_construction': 
                'vector.obj(px=..., py=..., pz=..., E=...)',
            'set_pt_eta_phi_m': 
                'vector.obj(pt=..., eta=..., phi=..., mass=...)',
            'set_px_py_pz_e': 
                'vector.obj(px=..., py=..., pz=..., E=...)',
            'vector_addition': 
                'v1 + v2  # vector library supports addition',
            'invariant_mass': 
                'v.mass  # or use calculations.mass(v)',
            'transverse_momentum': 
                'v.pt  # or use calculations.pt(v)',
            'pseudorapidity': 
                'v.eta  # or use calculations.eta(v)',
            'azimuthal_angle': 
                'v.phi  # or use calculations.phi(v)',
            'delta_r_separation': 
                'calculations.delta_r(v1, v2)',
            'open_root_file': 
                'file = uproot.open("filename.root")',
            'get_tree_or_object': 
                'tree = file["tree_name"]',
            'tree_pointer': 
                'tree = file["tree_name"]  # Returns awkward array',
            'set_branch_address': 
                'data = tree.arrays(["branch1", "branch2"])',
            'get_num_entries': 
                'num_events = tree.num_entries',
            'read_tree_entry': 
                'event = data[i]  # Access i-th event',
            'create_1d_histogram': 
                'hist, bins = np.histogram(data, bins=...)',
            'create_2d_histogram': 
                'hist, xbins, ybins = np.histogram2d(x, y, bins=...)',
            'fill_histogram': 
                'hist, _ = np.histogram(data, bins=bins)',
            'draw_histogram': 
                'plt.hist(data, bins=bins) or mplhep.histplot(hist, bins)',
            'pt_cut': 
                'mask = data.pt > threshold',
            'eta_cut': 
                'mask = abs(data.eta) < threshold',
            'delta_r_cut': 
                'mask = delta_r(v1, v2) > threshold',
            'mass_cut': 
                'mask = data.mass > threshold',
        }
    
    def explain(self, code: str, language: str = "cpp") -> str:
        """
        Generate natural language explanation of code.
        
        Args:
            code: Code snippet to explain
            language: Programming language ('cpp' or 'python')
            
        Returns:
            Natural language explanation
        """
        if language.lower() not in ("cpp", "c++", "root"):
            return "Code explanation is currently only available for ROOT C++ code."
        
        patterns = self._identify_root_patterns(code)
        
        if not patterns:
            return "No recognizable ROOT physics patterns found in this code."
        
        explanation_parts = ["This ROOT code performs the following operations:\n"]
        
        for i, pattern in enumerate(patterns, 1):
            explanation = self._explain_root_idiom(pattern)
            python_equiv = self.python_equivalents.get(pattern, "")
            
            explanation_parts.append(f"{i}. {explanation}")
            if python_equiv:
                explanation_parts.append(f"   Python equivalent: {python_equiv}")
        
        return "\n".join(explanation_parts)
    
    def _identify_root_patterns(self, code: str) -> List[str]:
        """
        Identify ROOT idioms in code.
        
        Args:
            code: C++ code string
            
        Returns:
            List of identified pattern names
        """
        found_patterns = []
        
        for pattern_regex, pattern_name in self.root_patterns.items():
            if re.search(pattern_regex, code):
                # Avoid duplicates
                if pattern_name not in found_patterns:
                    found_patterns.append(pattern_name)
        
        return found_patterns
    
    def _explain_root_idiom(self, pattern: str) -> str:
        """
        Get explanation for a ROOT pattern.
        
        Args:
            pattern: Pattern name
            
        Returns:
            Explanation string
        """
        return self.explanations.get(pattern, "Unknown ROOT pattern")
    
    def _suggest_python_equivalent(self, root_code: str) -> str:
        """
        Suggest Python/PyHEP equivalent for ROOT code.
        
        Args:
            root_code: ROOT C++ code
            
        Returns:
            Suggested Python code
        """
        patterns = self._identify_root_patterns(root_code)
        
        if not patterns:
            return "# No direct Python equivalent found"
        
        suggestions = []
        for pattern in patterns:
            equiv = self.python_equivalents.get(pattern)
            if equiv:
                suggestions.append(f"# {self.explanations[pattern]}")
                suggestions.append(equiv)
        
        return "\n".join(suggestions)
    
    def translate_to_python(self, root_code: str) -> str:
        """
        Translate ROOT C++ code to Python/PyHEP.
        
        Args:
            root_code: ROOT C++ code to translate
            
        Returns:
            Equivalent Python code using PyHEP libraries
        """
        # Start with required imports
        python_code = ["import uproot", "import awkward as ak", 
                       "import vector", "import numpy as np", 
                       "import matplotlib.pyplot as plt", ""]
        
        # Apply conversion patterns
        converted = root_code
        converted = self._convert_tlorentzvector_to_vector(converted)
        converted = self._convert_tfile_to_uproot(converted)
        converted = self._convert_ttree_to_awkward(converted)
        converted = self._convert_hist_to_mplhep(converted)
        
        python_code.append(converted)
        
        return "\n".join(python_code)
    
    def _convert_tlorentzvector_to_vector(self, code: str) -> str:
        """Convert TLorentzVector to vector library."""
        # TLorentzVector construction
        code = re.sub(
            r'TLorentzVector\s+(\w+)\s*\(\s*([\d.eE+-]+)\s*,\s*([\d.eE+-]+)\s*,\s*([\d.eE+-]+)\s*,\s*([\d.eE+-]+)\s*\)',
            r'\1 = vector.obj(px=\2, py=\3, pz=\4, E=\5)',
            code
        )
        
        # SetPtEtaPhiM calls
        code = re.sub(
            r'(\w+)\.SetPtEtaPhiM\s*\(\s*([\d.eE+-]+)\s*,\s*([\d.eE+-]+)\s*,\s*([\d.eE+-]+)\s*,\s*([\d.eE+-]+)\s*\)',
            r'\1 = vector.obj(pt=\2, eta=\3, phi=\4, mass=\5)',
            code
        )
        
        # Method calls
        code = re.sub(r'\.M\s*\(\s*\)', '.mass', code)
        code = re.sub(r'\.Pt\s*\(\s*\)', '.pt', code)
        code = re.sub(r'\.Eta\s*\(\s*\)', '.eta', code)
        code = re.sub(r'\.Phi\s*\(\s*\)', '.phi', code)
        
        return code
    
    def _convert_tfile_to_uproot(self, code: str) -> str:
        """Convert TFile operations to uproot."""
        # TFile::Open or new TFile
        code = re.sub(
            r'TFile\s*\*\s*(\w+)\s*=\s*(?:TFile::Open|new\s+TFile)\s*\(\s*"([^"]+)"\s*\)',
            r'\1 = uproot.open("\2")',
            code
        )
        
        # Get method
        code = re.sub(
            r'(\w+)->Get\s*\(\s*"([^"]+)"\s*\)',
            r'\1["\2"]',
            code
        )
        
        return code
    
    def _convert_ttree_to_awkward(self, code: str) -> str:
        """Convert TTree operations to awkward arrays."""
        # SetBranchAddress -> arrays
        code = re.sub(
            r'(\w+)->SetBranchAddress\s*\(\s*"([^"]+)"\s*,\s*&(\w+)\s*\)',
            r'\3 = \1.arrays(["\2"])',
            code
        )
        
        # GetEntry -> indexing
        code = re.sub(
            r'(\w+)->GetEntry\s*\(\s*(\w+)\s*\)',
            r'# Access event: data[\2]',
            code
        )
        
        # GetEntries
        code = re.sub(
            r'(\w+)->GetEntries\s*\(\s*\)',
            r'\1.num_entries',
            code
        )
        
        return code
    
    def _convert_hist_to_mplhep(self, code: str) -> str:
        """Convert histogram plotting to matplotlib/mplhep."""
        # TH1F creation
        code = re.sub(
            r'TH1F\s*\*?\s*(\w+)\s*=\s*new\s+TH1F\s*\(\s*"[^"]*"\s*,\s*"[^"]*"\s*,\s*(\d+)\s*,\s*([\d.eE+-]+)\s*,\s*([\d.eE+-]+)\s*\)',
            r'\1_hist, \1_bins = np.histogram(data, bins=\2, range=(\3, \4))',
            code
        )
        
        # Fill -> already handled by histogram
        code = re.sub(r'(\w+)->Fill\s*\([^)]+\)', r'# Data already in histogram', code)
        
        # Draw -> plot
        code = re.sub(r'(\w+)->Draw\s*\([^)]*\)', r'plt.hist(data, bins=\1_bins)', code)
        
        return code


# Convenience functions
def explain_root_code(code: str) -> str:
    """
    Explain what ROOT C++ code does.
    
    Args:
        code: ROOT C++ code snippet
        
    Returns:
        Natural language explanation
    """
    explainer = CodeExplainer()
    return explainer.explain(code)


def translate_to_python(root_code: str) -> str:
    """
    Translate ROOT C++ to Python/PyHEP.
    
    Args:
        root_code: ROOT C++ code
        
    Returns:
        Equivalent Python code
    """
    explainer = CodeExplainer()
    return explainer.translate_to_python(root_code)

