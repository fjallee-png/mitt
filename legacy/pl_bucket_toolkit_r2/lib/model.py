"""Model selector: PLB_MODEL=PL1600 (default, PL1600 MALL profile + S60) or PL1800 (pl 1800 s70 ny profile + S70)."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
if _os.environ.get('PLB_MODEL', 'PL1600').upper() == 'PL1800':
    from pl1800_build import *
    from pl1800_build import __doc__ as MODEL_DOC
else:
    from plb_build import *
    from plb_build import __doc__ as MODEL_DOC
