"""
Constants and enums for BoxMakerEffect
"""

HAS_DEBUG_MESSAGES = False 

# from asyncio.windows_events import NULL
from enum import IntEnum

from types import NoneType
from boxmaker_exceptions import UUnitError

class LayoutStyle(IntEnum):
    """Layout styles for arranging box pieces"""
    SEPARATED = 1
    NESTED = 2
    THREE_D = 3

class TopShape(IntEnum):
    TOP_BIG = 0
    TOP_SMALL = 1

class SideShape(IntEnum):
    SIDE_SYMMETRIC_ODD = 0
    SIDE_SYMMETRIC_EVEN = 1
    SIDE_ASYMMETRIC_ODD = 2
    SIDE_ASYMMETRIC_EVEN = 3

class DividerKeys(IntEnum):
    """Layout styles for arranging box pieces"""
    NONE  = 0
    ALL   = 1
    WALLS = 2
    FLOOR = 3

# Conversion factors
PIXELS_PER_INCH = 96
PIXEL_PER_CM  = PIXELS_PER_INCH / 2.54
PIXEL_PER_MM  = PIXEL_PER_CM / 10.0

def to_pixel_units(value : float, units : str) -> float:

    if (value == 0):
        return 0    # Handles units == None
    match (units):
        case '':   return value
        case 'px': return value
        case 'in': return value * PIXELS_PER_INCH
        case 'mm': return value * PIXEL_PER_MM 
        case 'cm': return value * PIXEL_PER_CM
        case _:    raise UUnitError(f"Unknown measurement unit type '{units}' for value '{value}'")


def to_Uunit_Value(raw_value : float, units : str) -> str:

    if isinstance(raw_value, str):
        raw_value = float(raw_value)

    match (units):
        case 'px':      uunit = f"{raw_value:.1f}px"
        case 'in':      uunit = f"{(raw_value / PIXELS_PER_INCH):.3f}in"
        case 'mm':      uunit = f"{(raw_value / PIXEL_PER_MM):.1f}mm"
        case 'cm':      uunit = f"{(raw_value / PIXEL_PER_CM):.2f}cm"
        case _:         
            raise UUnitError(f"Unknown measurement unit type '{units}'")
            return "Bad Value ({raw_value})"
    return uunit

def to_Raw_Value(raw_value : str, units : str) -> float:
    numberPart = raw_value
    units_part = ""
    if len(raw_value) >= 2:
        units_part = raw_value[-2:]
        if units_part in ['px', 'in', 'mm', 'cm']:
            numberPart = raw_value[:-2]
            units = units_part

    if len(numberPart) > 0:
        try:
            number = float(numberPart)
        except ValueError:
            raise UUnitError(f"Cannot convert '{numberPart}' to float")

        return to_pixel_units(number, units)
       
    raise UUnitError(f"Unknown measurement unit type '{units}' for value '{raw_value}'")
    return numberPart

class UUnitParm:

    def __init__(self, value : float, units : str = ""):
             
        if units == "":
            self.px_value = value
            self.str_value = f"{value}"
            return
        
        self.str_value = f"{value}{units}"
        self.px_value = to_pixel_units(value, units)
        return

    def __str__(self):
        return self.str_value 

    def px(self):
        return self.px_value

def get_UUnitParm_from_float(value: float, units : str) -> UUnitParm: 
    return UUnitParm(value, units)

def get_UUnitParm_from_string(value: str, units : str | None = None) -> UUnitParm: 

    # First check if 'value' is a simple number with no postfix 'px'|'mm'|'cm'|'in'

    str_value = str(value)
    numerical_value = None

    try: # is it an 'int' string?
        numerical_value = int(value) 
       
    except ValueError:
        try: # is it an 'float' string?
            numerical_value = float(value) 

        except ValueError:
            pass

    if isinstance(numerical_value, int | float):
        if isinstance(units, str):
            px_value = to_pixel_units(numerical_value, units)
            result = UUnitParm(0.0, "")
            result.px_value = px_value
            result.str_value = value
            return result
        
        assert False, f"Invalid conversion for value: '{value}' and units: '{units}'"

    # Now check that 'value' is a simple number with required postfix of 'px'|'mm'|'cm'|'in'
        
    unitsPart = value[-2:]
    if unitsPart in ['px', 'in', 'mm', 'cm']:
        str_value = str(value)
        px_value  = to_pixel_units(float(value[:-2]), unitsPart)
        result = UUnitParm(0.0, "")
        result.px_value = px_value
        result.str_value = str_value
        return result
    
    assert False, f"Not a valid measurement format. Value '{value}' and units: '{units}'"

def get_UUnitParm_from_UUnitParm(src: UUnitParm) -> UUnitParm:
    result = UUnitParm(0)
    result.px = src.px
    result.str_value = src.str_value
    return result

def toPixels(value : float | int | str | UUnitParm, units : str) -> float:
    """Convert a value with optional units to a raw number (px)
    
    Args:
        value (str): Value with units (e.g., "10mm", "2.5in", "10cm", "50px", )
    
    Returns:
        float: value converted to internal units (px)
    
    Raises:
        UUnitError: If conversion fails
    """    

    try:
        if (isinstance(value, UUnitParm)):
            value = value.px()

        if isinstance(value, (float, int)):
            raw = float(value)  

        elif isinstance(value, str):
  
            return to_Raw_Value(value, units)

        else:
            assert False, f"Invalid type '{type(value)}' of '{value}' for UUnit conversion"

        match (units):
            case 'px':  return raw
            case 'in':  return raw * PIXELS_PER_INCH
            case 'mm':  return raw * PIXEL_PER_MM
            case 'cm':  return raw * PIXEL_PER_CM
            case _:
                numbOfPixels = raw
                raise UUnitError(f"Unknown measurement unit type '{units}'")
                return None      
                    
    except ValueError as e:
            raise UUnitError(f"Cannot convert '{value}' to 'float'. '{e}'")


# Default values
DEFAULT_UNIT = 'mm'
DEFAULT_LENGTH          =  get_UUnitParm_from_string('100.0mm')
DEFAULT_WIDTH           =  get_UUnitParm_from_string('100.0mm')
DEFAULT_HEIGHT          =  get_UUnitParm_from_string('100.0mm')
DEFAULT_THICKNESS       =  get_UUnitParm_from_string('3.0mm')
DEFAULT_TAB_WIDTH       =  get_UUnitParm_from_string('6.0mm')
DEFAULT_KERF            =  get_UUnitParm_from_string('0.1in')
VIEW_MARGINS            =  get_UUnitParm_from_string('10px')
DEFAULT_SPACE_BETWEEN_PARTS =  get_UUnitParm_from_string('15px') 
DOCUMENT_MARGINS        =  get_UUnitParm_from_string('15px') 
HAIRLINE_STROKE         =  get_UUnitParm_from_string('.1px')
NORMAL_STROKE           =  get_UUnitParm_from_string("0.02in")
DEFAULT_DOCUMENT_WIDTH = "20in"
DEFAULT_DOCUMENT_HEIGHT = "12in"
DEFAULT_FIXED_SIZE_TABS = False

DEFAULT_STROKE_COLOR = 'green'
DEFAULT_FILL_COLOR = 'lightgreen'

# Minimum values for validation (realistic for woodworking)
MIN_DIMENSION        = get_UUnitParm_from_string('4.0cm')  # 4cm minimum for practical boxes
MIN_THICKNESS        = get_UUnitParm_from_string('0.1mm')
MIN_TAB_WIDTH        = get_UUnitParm_from_string('2.0mm')  # Minimum practical tab width (2mm is reasonable for thin materials)
MIN_KERF_WIDTH_LASER = get_UUnitParm_from_string('0.0mm')  # Minimum practical kerf width (0.1mm is reasonable for LASER cutting)
MIN_KERF_WIDTH_CNC   = get_UUnitParm_from_string('2mm') # Minimum practical kerf width (2mm is reasonable for CNC cutting)

# Maximum reasonable values
MAX_DIMENSION = get_UUnitParm_from_string('10000.0mm')
MAX_THICKNESS = get_UUnitParm_from_string('100.0mm')

# Tab sizing guidelines (based on material thickness)
MIN_TAB_TO_THICKNESS_RATIO = 0.5  # Tabs can be thinner but become weak
RECOMMENDED_MIN_TAB_TO_THICKNESS_RATIO = 1.0  # Recommended minimum for strength
MAX_TAB_TO_THICKNESS_RATIO = 20.0  # Very large tabs for big boxes (was 8.0)
RECOMMENDED_MAX_TAB_TO_THICKNESS_RATIO = 8.0  # Typical maximum for most boxes
RECOMMENDED_TAB_TO_THICKNESS_RATIO = 3.0  # 3x thickness is typical


DIRECTORY_FOR_TEST_FILES = "test_assets/"

# SVG code defaults
DEFAULT_DOC_TYPE = '<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">'

STROKE_WIDTH = HAIRLINE_STROKE.px() # default unless overridden by settings

class PathStyles(IntEnum):
    EDGE_LINES = 1
    TEXT = 2
    NO_FACE = 3
    HOLES = 4
    OUTLINE = 5
    OUTLINE_DIVIDERS = 6
    OUTLINE_FACE = 7
    KERF = 8
    FILLED = 9
    INVISIBLE = 10 # For invisible faces. Draw name with GRAY color
    NULL = 13
    

_style_strings = [""] * 15 # hopefully we'll never need more than 15 styles, but this is a safe upper bound
    
_options = (                        "stroke",     "stroke-width",  'fill',          'fill-opacity')
_styles = (
    (PathStyles.EDGE_LINES,         ('black',      STROKE_WIDTH,   'khaki',         0.6)),
    (PathStyles.TEXT,               ('purple',     '1px',          'purple',        1)),
    (PathStyles.NO_FACE,            ('pink',       STROKE_WIDTH,   'lightblue',     0.4)),
    (PathStyles.HOLES,              ('blue',       STROKE_WIDTH,   'white',         1)),
    (PathStyles.KERF,               ('gray',       None,           'purple',        0.5)), # Kerf is drawn as a line with no fill
    (PathStyles.FILLED,             ('purple',     '1px',          'white',         0.4)),
    (PathStyles.OUTLINE,            ('purple',     '1px',          'pink',          0.5)),
    (PathStyles.OUTLINE_FACE,       ('purple',     '1px',          'blue',          0.5)),
    (PathStyles.OUTLINE_DIVIDERS,   ('green',      '1px',          'lightgreen',    0.5)),
    (PathStyles.INVISIBLE,          ('green',      '1px',          'white',         0.8)), # Text color for non-existant faces
    )

def calculate_one_style(type_key : PathStyles, kerf : float | None) -> str:

    for idx, path_style in enumerate(_styles):
        key = path_style[0]
        if type_key == key:
            style_info = "stroke-linejoin:round"
            for i, option in enumerate(_options):

                if (option == "stroke-width") and (type_key == PathStyles.KERF) and (kerf is not None):
                    option_style = f"{kerf}px"
                else:
                    option_style = path_style[1][i]

                if (option == 'fill-opacity') and False:
                    # Debugging. Set opacity to 1.0
                    option_style = '1.0' 

                if not isinstance(option_style, NoneType):
                    if len(style_info) > 0:
                        style_info += "; "
                    style_info += (f"{option}:{option_style}")
            return style_info
    assert False, f"Invalid style index {type_key} for calculate_one_style()"
        

                    
def calculate_styles(kerf : float | None) -> None :
    for idx, one_style in enumerate(_styles):
        key = one_style[0]
        _style_strings[int(key)] = calculate_one_style(key, kerf)
    return

        
def get_style(style : PathStyles, kerf : float | None = None) -> str :

    if (style == PathStyles.NULL):
            return ""
    
    if (style == PathStyles.KERF):
        return calculate_one_style(PathStyles.KERF, kerf)

    if ((len(_style_strings) <= int(style))
            or not isinstance(_style_strings[style], str)
            or (len(_style_strings[style]) == 0)):
        calculate_styles(kerf)
    assert isinstance(_style_strings[style], str) and (len(_style_strings[style]) > 0), f"Invalid style string for {style}"
    return _style_strings[style]
