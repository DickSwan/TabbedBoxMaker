"""
Custom exceptions for BoxMaker. 
Conversion routines to and from pixels and user measurement units for BoxMaker
"""

from cmath import log
import sys

class BoxMakerError(Exception):
    """Base exception for BoxMaker errors"""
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

class ValueError(BoxMakerError):
    """Raised when there's invalid value configuration is invalid"""
    pass

class SoftwareError(BoxMakerError):
    """Raised when software detects an invalid state"""
    pass

def printWarning(exceptionMsg : str):
    # self.log(f"Warning: 'f{exceptionMsg}'")
    sys.log(f"⚠️ Warning: 'f{exceptionMsg}'")
    print(f"⚠️ Warning: {exceptionMsg}")
    return

def printError(exceptionMsg : str):
    # self.log(f"Error: 'f{exceptionMsg}'")    
    sys.log(f"Error: 'f{exceptionMsg}'")
    print(f"Error: {exceptionMsg}")
    return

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