"""
Convert between 'raw' (i.e. number) and pretty formats (e.g. 1px, 2.5in, 60cm, )
"""


# Conversion factors
PIXELS_Per_Inch = 96
PIXEL_PER_MM  = PIXELS_Per_Inch / 25.4
PIXEL_PER_CM  = PIXEL_PER_MM * 10.0

from unittest import case

from boxmaker_exceptions import UUnitError


def is_number(s) -> bool:
    """check if parameter 's' is a number"""
    try:
        float(s)
        return True
    except ValueError:
        return False
    
def has_explicit_units(value) -> bool:
    """check if parameter 'value' has explicit unit mearsurement [px | mm | cm | in] specification"""
    
    if not isinstance(value, str):
        return False
    
    unit = value[-2:]
    match (unit):
        case 'in' | 'mm' | 'cm' | 'px':
            return True
    return False

global toPixels
def toPixels(value, units : str) -> float:
    """Convert a value with optional units to a raw number (px)
    
    Args:
        value (str): Value with units (e.g., "10mm", "2.5in", "10cm", "50px", )
    
    Returns:
        float: value converted to internal units (px)
    
    Raises:
        UUnitError: If conversion fails
    """    
   
    if is_number(value):
        raw = float(value)
        match (units):
            case 'px':
                numbOfPixels = raw
            case 'in':
                numbOfPixels = raw * PIXELS_Per_Inch
            case 'mm':
                numbOfPixels = raw * PIXEL_PER_MM
            case 'cm':
                numbOfPixels = raw * PIXEL_PER_CM
            case _:
                numbOfPixels = raw
                if (units is None):
                    raise UUnitError(f"Measurement unit type is not specified")    
                else:
                    raise UUnitError(f"Unknown measurement unit type '{units}'")
                    return None    
        return numbOfPixels    
          
    elif isinstance(value, str):
        raw = value
        units = value[-2:]
        match (units):
            case 'in': 
                raw = float(value[:-2]) * PIXELS_Per_Inch
            case 'mm':
                raw = float(value[:-2]) * PIXEL_PER_MM
            case 'cm':
                raw = float(value[:-2]) * PIXEL_PER_CM
            case 'px':
                raw = float(value[:-2])
            case _:
                try:
                    raw = float(value)
                except ValueError as e:
                    raise UUnitError(f"Cannot convert '{value}' to 'float'")
                    return None
        return raw
      
        
global toPrettyValue
def toPrettyValue(numbOfPixels : float | int | str, defaultUnit : str) -> str:
    """Convert pixel to inkscape extension units (px, mm, cm, in)
    
    Args:
        numbOfPixels: Value in pixels to convert
        units:        String representing the measurementunits to convert to (px, mm, cm, in)
    
    Returns:
        string value converted to units used internally (e.g. 10px, 78.6mm, 30cm, 5.4in)
    """

    if has_explicit_units(numbOfPixels):
        return numbOfPixels

    if isinstance(numbOfPixels, str):
        numbOfPixels = toPixels(numbOfPixels, defaultUnit)

    match (defaultUnit):
        case 'px':
            prettyNumber = f"{numbOfPixels:.1f}px"
        case 'in':
            prettyNumber = f"{(numbOfPixels / PIXELS_Per_Inch):.3f}in"
        case 'mm':
            prettyNumber = f"{(numbOfPixels / PIXEL_PER_MM):.1f}mm"
        case 'cm':
            prettyNumber = f"{(numbOfPixels / PIXEL_PER_CM):.2f}cm"
        case None:
            raise UUnitError(f"Nil measurement unit type '{defaultUnit}'")
        case _:
            raise UUnitError(f"Unknown measurement unit type '{defaultUnit}'")
            return "Bad Value"
    return prettyNumber
