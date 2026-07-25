"""
Constants and enums for BoxMakerEffect
"""

HAS_DEBUG_MESSAGES = True

from enum import IntEnum
from typing import Final
from boxmaker_conversions import toPixels 
import shlex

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

class UUnitParm:

    def __init__(self, value : str | float | int, units : str = "px"):

        self.str_value = str(value)
        self.px_value  = toPixels(value, units)
        return

    def __str__(self):
        return self.str_value

    def px(self):
        return self.px_value
    
# Default values
DEFAULT_UNIT = 'mm'
DEFAULT_LENGTH          =  UUnitParm('100.0mm')
DEFAULT_WIDTH           =  UUnitParm('100.0mm')
DEFAULT_HEIGHT          =  UUnitParm('100.0mm')
DEFAULT_THICKNESS       =  UUnitParm('3.0mm')
DEFAULT_TAB_WIDTH       =  UUnitParm('6.0mm')
DEFAULT_KERF            =  UUnitParm('0.125in')
VIEW_MARGINS            =  UUnitParm('10px')
DEFAULT_SPACE_BETWEEN_PARTS =  UUnitParm('15px') 
HAIRLINE_STROKE         =  UUnitParm('1px')
NORMAL_STROKE           =  UUnitParm("0.02in")
DEFAULT_DOCUMENT_WIDTH = "20in"
DEFAULT_DOCUMENT_HEIGHT = "12in"
DEFAULT_FIXED_SIZE_TABS = False

DEFAULT_STROKE_COLOR = 'green'
DEFAULT_FILL_COLOR = 'lightgreen'

# Minimum values for validation (realistic for woodworking)
MIN_DIMENSION        = UUnitParm('40.0mm')  # 4cm minimum for practical boxes
MIN_THICKNESS        = UUnitParm('0.1mm')
MIN_TAB_WIDTH        = UUnitParm('2.0mm')   # Minimum practical tab width (2mm is reasonable for thin materials)
MIN_KERF_WIDTH_LASER = UUnitParm('0.0mm')  # Minimum practical kerf width (0.1mm is reasonable for LASER cutting)
MIN_KERF_WIDTH_CNC   = UUnitParm('2mm') # Minimum practical kerf width (2mm is reasonable for CNC cutting)

# Maximum reasonable values
MAX_DIMENSION = UUnitParm('10000.0mm')
MAX_THICKNESS = UUnitParm('100.0mm')

# Tab sizing guidelines (based on material thickness)
MIN_TAB_TO_THICKNESS_RATIO = 0.5  # Tabs can be thinner but become weak
RECOMMENDED_MIN_TAB_TO_THICKNESS_RATIO = 1.0  # Recommended minimum for strength
MAX_TAB_TO_THICKNESS_RATIO = 20.0  # Very large tabs for big boxes (was 8.0)
RECOMMENDED_MAX_TAB_TO_THICKNESS_RATIO = 8.0  # Typical maximum for most boxes
RECOMMENDED_TAB_TO_THICKNESS_RATIO = 3.0  # 3x thickness is typical

# Debugging and development flags
DEBUG_FACE_NAMES = False
DEBUG_FACE_EDGE_NAMES = True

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

def get_style(style : PathStyles | None = None) -> str :
    """Convert to SVG 'style' string"""

    EDGE_STROKE_COLOR = 'black'
    EDGE_FILL_COLOR = 'lightblue'

    TEXT_STROKE_COLOR = 'blue'
    TEXT_FILL_COLOR = 'blue'

    HOLES_STROKE_COLOR = 'red'
    HOLES_FILL_COLOR = 'lightgray'

    NO_FACE_STROKE_COLOR = 'pink'
    NO_FACE_FILL_COLOR = 'lightpink'

    OUTLINE_STROKE_COLOR = 'purple'
    OUTLINE_FILL_COLOR = None

    DEBUG_1_STROKE_COLOR = 'purple'
    DEBUG_1_FILL_COLOR = 'lightgreen'

    DEBUG_2_STROKE_COLOR = 'green'
    DEBUG_2_FILL_COLOR = 'lightblue'

    match (style):
        case PathStyles.EDGE_LINES:  styleStr = f"stroke:{EDGE_STROKE_COLOR};    stroke-width:{'3px'};       fill:{EDGE_FILL_COLOR};fill-opacity:0.4"
        case PathStyles.TEXT:        styleStr = f"stroke:{TEXT_STROKE_COLOR};    stroke-width:{stroke_width};fill:{TEXT_FILL_COLOR}"
        case PathStyles.NO_FACE:     styleStr = f"stroke:{NO_FACE_STROKE_COLOR}; stroke-width:{stroke_width};fill:{NO_FACE_FILL_COLOR};fill-opacity:0.4"
        case PathStyles.HOLES:       styleStr = f"stroke:{HOLES_STROKE_COLOR};   stroke-width:{stroke_width};fill:{HOLES_FILL_COLOR};fill-opacity:0.4"
        case PathStyles.OUTLINE:     styleStr = f"stroke:{OUTLINE_STROKE_COLOR}; stroke-width:{'1px'};       fill:{OUTLINE_FILL_COLOR};fill-opacity:0.4"
        case PathStyles.DEBUG_1:     styleStr = f"stroke:{DEBUG_1_STROKE_COLOR}; stroke-width:{'2px'};       fill:{DEBUG_1_FILL_COLOR};fill-opacity:0.1"
        case PathStyles.DEBUG_2:     styleStr = f"stroke:{DEBUG_2_STROKE_COLOR}; stroke-width:{'2px'};       fill:{DEBUG_2_FILL_COLOR};fill-opacity:0.1" 
        case _:
            assert False, "Invalid parameter value. S/W exception."
    return styleStr


def splitCommmandStr(command_str : str) :
    """Split the string safely into a list""" 
    assert (isinstance(command_str, str | None)) , "Bad command string"     
    command_list = shlex.split(command_str)
    return command_list