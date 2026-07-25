"""
Custom exceptions for BoxMakerEffect. 
Conversion routines to and from pixels and user measurement units for BoxMakerEffect
"""

from cmath import log
import sys

class BoxMakerError(Exception):
    """Base exception for BoxMakerEffect errors"""
    pass

class DimensionError(BoxMakerError):
    """Raised when box dimensions are invalid"""
    pass
    
class TabSizeError(BoxMakerError):
    """Raised when tab size configuration is invalid"""
    pass

class UUnitError(BoxMakerError):
    """Raised when argument conversion to universal units fails"""
    pass

class MaterialError(BoxMakerError):
    """Raised when material thickness configuration is invalid"""
    pass

class ParameterError(BoxMakerError):
    """Raised when software detects a parameter error"""
    pass

class SoftwareError(BoxMakerError):
    """Raised when software detects an invalid state"""
    pass




def check_validity_of_SVG_box(svg : str) -> None:
    """
    raises AssertionError if 'svg' is not a string containing valid SVG code
    """
    try:
        assert ('<g' in svg) and ('</g' in svg),        "Generated SVG should contain <group> elements"
        assert ('<path' in svg) or ('<polygon' in svg),"Generated SVG should contain <path> elements"

    except AssertionError as e:
        print(f"❌ Error: {e}")
        raise AssertionError(e)
    return

def check_validity_of_SVG_file(svg : str) -> None:
    """
    raises AssertionError if 'svg' is not a string containing valid SVG code
    """
    check_validity_of_SVG_box(svg)
    try:
        assert ('<path' in svg) or ('<polygon' in svg),"Generated SVG should contain <path> elements"
        assert '<svg' in svg,                           "Generated SVG should contain <svg> element"
        assert '</svg>' in svg,                         "Generated SVG should end with </svg>' closing tag"

    except AssertionError as e:
        print(f"❌ Error: {e}")
        raise AssertionError(e)
    return

try:
    import inkex  # pyright: ignore[reportMissingImports]
    INKSCAPE_AVAILABLE = True
except ImportError:
    inkex = None
    INKSCAPE_AVAILABLE = False

def printWarning(e: str):
    msg = f"⚠️ Warning: '{e}'\n"
    if INKSCAPE_AVAILABLE:
        inkex.errormsg(msg)
    else:
        sys.stderr.write(msg)
    return

def printError(e: str):
    msg = f"❌ Error: '{e}'\n"
    if INKSCAPE_AVAILABLE:
        inkex.errormsg(msg)
    else:
        sys.stderr.write(msg)
    return