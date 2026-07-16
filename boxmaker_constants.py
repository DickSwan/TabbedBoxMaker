"""
Constants and enums for BoxMaker
"""

HAS_DEBUG_MESSAGES = True
SHOW_FACE_OUTLINE = True

from enum import IntEnum
from typing import Final
from boxmaker_conversions import toPixels 

class BoxType(IntEnum):
    """Box types available"""
    FULL_BOX = 1
    NO_TOP = 2
    TWO_SIDES_OPEN = 3
    THREE_SIDES_OPEN = 4
    OPPOSITE_ENDS_OPEN = 5
    TWO_PANELS_ONLY = 6


class LayoutStyle(IntEnum):
    """Layout styles for arranging box pieces"""
    SEPARATED = 1
    NESTED = 2
    COMPACT = 3
    THREE_D = 4
    DEBUG = 5

class KeyDividerType(IntEnum):
    """Key divider types"""
    WALLS_AND_FLOOR = 0
    WALLS_ONLY = 1
    FLOOR_ONLY = 2
    NONE = 3

class TabSymmetry(IntEnum):
    XY_SYMMETRIC_BIG = 0
    ROTATE_SYMMETRIC = 1
    XY_SYMMETRIC_SMALL = 2
    ANTI_SYMMETRIC = 3   # Deprecated

    def pretty_it(self) -> str:
        match (self):
            case TabSymmetry.XY_SYMMETRIC_BIG:    return "SymBig"
            case TabSymmetry.ROTATE_SYMMETRIC:    return "SymRotate"
            case TabSymmetry.XY_SYMMETRIC_SMALL:  return "SymSmll"
            case TabSymmetry.ANTI_SYMMETRIC:      return "AntiSym"


class CornerType(IntEnum):
    SLOT = 0
    TAB  = 1
    UNKNOWN = 2
    
    def get_corner_name(self) -> str: 
        return ("TAB" if (self == CornerType.TAB) else "SLOT" if (self == CornerType.SLOT) else "UNKN") 
    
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


# Default values
DEFAULT_UNIT = 'mm'
DEFAULT_LENGTH = '100.0mm'
DEFAULT_WIDTH = '100.0mm'
DEFAULT_HEIGHT = '100.0mm'
DEFAULT_THICKNESS = '3.0mm'
DEFAULT_TAB_WIDTH = '6.0mm'
DEFAULT_KERF = '0.125in'
VIEW_MARGINS = '10px'
DEFAULT_SPACE_BETWEEN_Parts = '0.25in' 
hAIRLINE_STROKE = '1px'
NORMAL_STROKE = "0.02in"
DEFAULT_DOCUMENT_WIDTH = "20in"
DEFAULT_DOCUMENT_HEIGHT = "12in"
DEFAULT_FIXED_SIZE_TABS = False

DEFAULT_STROKE_COLOR = 'green'
DEFAULT_FILL_COLOR = 'lightgreen'

# Minimum values for validation (realistic for woodworking)
MIN_DIMENSION = '40.0mm'  # 4cm minimum for practical boxes
MIN_THICKNESS = '0.1mm'
MIN_TAB_WIDTH = '2.0mm'   # Minimum practical tab width (2mm is reasonable for thin materials)
MIN_KERF_WIDTH_LASER = '0.0mm'  # Minimum practical kerf width (0.1mm is reasonable for LASER cutting)
MIN_KERF_WIDTH_CNC = '2mm'  # Minimum practical kerf width (2mm is reasonable for CNC cutting)


# Tab sizing guidelines (based on material thickness)
MIN_TAB_TO_THICKNESS_RATIO = 0.5  # Tabs can be thinner but become weak
RECOMMENDED_MIN_TAB_TO_THICKNESS_RATIO = 1.0  # Recommended minimum for strength
MAX_TAB_TO_THICKNESS_RATIO = 20.0  # Very large tabs for big boxes (was 8.0)
RECOMMENDED_MAX_TAB_TO_THICKNESS_RATIO = 8.0  # Typical maximum for most boxes
RECOMMENDED_TAB_TO_THICKNESS_RATIO = 3.0  # 3x thickness is typical

# Maximum reasonable values
MAX_DIMENSION = '10000.0mm'
MAX_THICKNESS = '100.0mm'


# Debugging and development flags
DEBUG_FACE_NAMES = False
DEBUG_FACE_EDGE_NAMES = True

# SVG code defaults
DEFAULT_DOC_TYPE = '<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">'

global stroke_width
stroke_width = toPixels(hAIRLINE_STROKE, 'px') # default unless overridden by settings

global adjustLineThickness
def adjustLineThickness(hairline : bool) -> None:

    # Set line thickness based on bool flag
    if hairline:
        stroke_width = toPixels(hAIRLINE_STROKE, 'px')  # in pixels'
    else:
        stroke_width = toPixels(NORMAL_STROKE, 'px')  # Convert from inches to px
    return

class PathStyles(IntEnum):
    EDGE_LINES = 1
    TEXT = 2
    NO_FACE = 3
    HOLES = 4
    OUTLINE = 5
    DEBUG_1 = 6
    DEBUG_2 = 7

global get_style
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