"""
Custom exceptions for BoxMakerEffect. 
Conversion routines to and from pixels and user measurement units for BoxMakerEffect
"""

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

class ConversionError(BoxMakerError):
    """Raised when partially entering UUnit value"""
    pass

class ParameterError(BoxMakerError):
    """Raised when software detects a parameter error"""
    pass

class SoftwareError(BoxMakerError):
    """Raised when software detects an invalid state"""
    pass


try:
    INKSCAPE_AVAILABLE = False
    import inkex # pyright: ignore[reportMissingModuleSource, reportMissingImports]
    INKSCAPE_AVAILABLE = True

except:
    try:
        sys.path.append(r"C:\Program Files\Inkscape\share\inkscape\extensions")
        import inkex #### pyright: ignore[reportMissingImports]
        INKSCAPE_AVAILABLE = True

    except ImportError  as e:
        inkex = None
        INKSCAPE_AVAILABLE = False
        pass

    except Exception as e:
        inkex = None
        INKSCAPE_AVAILABLE = False
        pass

    except:
        inkex = None
        INKSCAPE_AVAILABLE = False
        pass

    finally:
        pass

def printWarning(e: str):
    msg = f"⚠️  Warning: '{e}'\n"
    if INKSCAPE_AVAILABLE and inkex is not None:
        inkex.errormsg(msg)
    else:
        sys.stderr.write(msg)
    return

def printError(e: str):
    msg = f"❌ Error: '{e}'\n"
    if INKSCAPE_AVAILABLE and inkex is not None:
        inkex.errormsg(msg)
    else:
        sys.stderr.write(msg)
    return