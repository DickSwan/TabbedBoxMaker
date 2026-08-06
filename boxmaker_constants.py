"""
Constants and enums for BoxMakerEffect
"""

HAS_DEBUG_MESSAGES = True

from enum import IntEnum

from types import NoneType
from boxmaker_exceptions import UUnitError

class LayoutStyle(IntEnum):
    """Layout styles for arranging box pieces"""
    SEPARATED = 1
    NESTED = 2
    COMPACT = 3
    THREE_D = 4
    DEBUG = 5

class DividerKeys(IntEnum):
    """Layout styles for arranging box pieces"""
    NONE  = 0
    ALL   = 1
    WALLS = 2
    FLOOR = 3

class TabSymmetry(IntEnum):
    XY_SYMMETRIC_BIG = 0
    XY_SYMMETRIC_SMALL = 1
    ROTATE_SYMMETRIC = 2
    ANTI_SYMMETRIC = 3   # Deprecated

class CornerType(IntEnum):
    SLOT = 0
    TAB  = 1
    UNKNOWN = 2
    
    def get_corner_name(self) -> str: 
        match  self:
            case CornerType.TAB: return "TAB"
            case CornerType.SLOT: return "SLOT"
            case _: return "UNKN" 
    
class Corner():
    """
    Contains the "IN" (aka "TAB_END" or FALSE) or "OUT" (aka "TAB_STRT" or TRUE) orientation for horizontal and vertical corner or a face"
    """
    def __init__(self, vert : CornerType, horiz : CornerType) -> None:
        self.vert = vert
        self.horiz = horiz

    def flip(self):
        return Corner(self.horiz, self.vert)

    def get_corner_string(self) -> str:
        if self.vert == CornerType.TAB:
            if self.horiz == CornerType.TAB :     return "TAB_TAB"
            elif self.horiz == CornerType.SLOT:   return "TAB_SLOT"
        elif self.vert == CornerType.SLOT:
            if self.horiz == CornerType.TAB :     return "SLOT_TAB"
            elif self.horiz == CornerType.SLOT:   return "SLOT_SLOT" 
        assert False, "S/W Error. Invalid corner type" 
      
    
TAB_TAB   = Corner(CornerType.TAB,  CornerType.TAB)
TAB_SLOT  = Corner(CornerType.TAB,  CornerType.SLOT)
SLOT_SLOT = Corner(CornerType.SLOT, CornerType.SLOT)
SLOT_TAB  = Corner(CornerType.SLOT, CornerType.TAB)
UNK_UNK   = Corner(CornerType.UNKNOWN, CornerType.UNKNOWN)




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
HAIRLINE_STROKE         =  get_UUnitParm_from_string('1px')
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

stroke_width = HAIRLINE_STROKE.px() # default unless overridden by settings

class PathStyles(IntEnum):
    EDGE_LINES = 1
    TEXT = 2
    NO_FACE = 3
    HOLES = 4
    OUTLINE = 5
    DEBUG_1 = 6
    DEBUG_2 = 7
    KERF = 8
    FILLED = 9
    NULL = 10
    INVISIBLE = 11 # For invisible faces. Draw name with GRAY color

_style_strings = [""] * 15 # hopefully we'll never need more than 15 styles, but this is a safe upper bound
    
_options = (                  "stroke",     "stroke-width", 'fill',     'fill-opacity')
_styles = (
    (PathStyles.EDGE_LINES,  ('black',      stroke_width,   'lightblue',     0.5)),
    (PathStyles.TEXT,        ('blue',       '1px',          'blue',          1)),
    (PathStyles.NO_FACE,     ('pink',       stroke_width,   'lightpink',     0.4)),
    (PathStyles.HOLES,       ('red',        stroke_width,   'white',         1.0)),
    (PathStyles.OUTLINE,     ('purple',     '1px',          None,            0.4)),
    (PathStyles.DEBUG_1,     ('purple',     '2px',          'lightgreen',    0.1)),
    (PathStyles.DEBUG_2,     ('green',      '2px',          'lightblue',     0.1)),
    (PathStyles.KERF,        ('green',      None,           'lightblue',     0.5)),
    (PathStyles.FILLED,      ('purple',     '1px',          'palegray',      0.4)),
    (PathStyles.INVISIBLE,   ('lightgray',  '1px',          'lightgray',     0.4)), # Text color for non-existant faces
    )

def calculate_one_style(type_key : PathStyles, kerf : float | None) -> str:

    for idx, path_style in enumerate(_styles):
        key = path_style[0]
        if type_key == key:
            style_info = "stroke-linejoin:round"
            for i, option in enumerate(_options):
                if (option == "stroke_width") and (type_key == PathStyles.KERF) and (kerf is not None):
                    option_style = f"{kerf}px"
                else:
                    option_style = path_style[1][i]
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

    if (style == PathStyles.KERF):
        return calculate_one_style(PathStyles.KERF, kerf)

    if ((len(_style_strings) <= int(style))
            or not isinstance(_style_strings[style], str)
            or (len(_style_strings[style]) == 0)):
        calculate_styles(kerf)
    assert isinstance(_style_strings[style], str) and (len(_style_strings[style]) > 0), f"Invalid style string for {style}"
    return _style_strings[style]

