"""
Constants and enums for BoxMaker
"""


global has_debug_messages     # flag to indicate whether debugging messages should be generated
has_debug_messages = True
global show_face_outline
show_face_outlines = True


from enum import IntEnum
from boxmaker_conversions import toRawNumber 

class BoxType(IntEnum):
    """Box types available"""
    FULL_BOX = 1
    NO_TOP = 2
    TWO_SIDES_OPEN = 3
    THREE_SIDES_OPEN = 4
    OPPOSITE_ENDS_OPEN = 5
    TWO_PANELS_ONLY = 6

class TabType(IntEnum):
    """Tab cutting types"""
    LASER = 0  # Standard tabs for laser cutting
    CNC = 1    # Dogbone tabs for CNC milling

class LayoutStyle(IntEnum):
    """Layout styles for arranging box pieces"""
    SEPARATED = 1
    NESTED = 2
    COMPACT = 3

class KeyDividerType(IntEnum):
    """Key divider types"""
    WALLS_AND_FLOOR = 0
    WALLS_ONLY = 1
    FLOOR_ONLY = 2
    NONE = 3

class TabSymmetry(IntEnum):
    XY_SYMMETRIC = 0
    ROTATE_SYMMETRIC = 1
    ANTI_SYMMETRIC = 2   # Deprecated


class CornerType():
    """
    Contains the "IN" or "OUT" orientation for horizontal and vertical corner or a face"
    """
    def __init__(self, vert : bool, horiz : bool) -> None:
        self.vert = vert
        self.horiz = horiz
    

TAB_TAB = CornerType(True,  True)
TAB_GAP = CornerType(True,  False)
GAP_GAP = CornerType(False, False)
GAP_TAB = CornerType(False, True)
    

global get_corner_string
def get_corner_string(type : CornerType):
    if type.vert:
        if type.horiz : return "TAB_TAB"
        else:           return "TAB_GAP"
    else:
        if type.horiz : return "GAP_TAB"
        else:           return "GAP_GAP"  
            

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

# Tab sizing guidelines (based on material thickness)
MIN_TAB_TO_THICKNESS_RATIO = 0.5  # Tabs can be thinner but become weak
RECOMMENDED_MIN_TAB_TO_THICKNESS_RATIO = 1.0  # Recommended minimum for strength
MAX_TAB_TO_THICKNESS_RATIO = 20.0  # Very large tabs for big boxes (was 8.0)
RECOMMENDED_MAX_TAB_TO_THICKNESS_RATIO = 8.0  # Typical maximum for most boxes
RECOMMENDED_TAB_TO_THICKNESS_RATIO = 3.0  # 3x thickness is typical

# Maximum reasonable values
MAX_DIMENSION = '10000.0mm'
MAX_THICKNESS = '100.0mm'

# SVG code defaults
DEFAULT_DOC_TYPE = '<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">'

global stroke_width
stroke_width = toRawNumber(hAIRLINE_STROKE, 'px') # default unless overridden by settings

global adjustLineThickness
def adjustLineThickness(hairline) -> None:

    # Set line thickness based on bool flag
    if hairline:
        stroke_width = toRawNumber(hAIRLINE_STROKE, 'px')  # in pixels'
    else:
        stroke_width = toRawNumber(NORMAL_STROKE, 'px')  # Convert from inches to mm
    return

class PathStyles(IntEnum):
    EDGE_LINES = 1
    TEXT = 2
    NO_FACE = 3
    HOLES = 4
    OUTLINE = 5

global get_style
def get_style(style : PathStyles | None = None) -> str :
    """Convert to SVG 'style' string"""

    EDGE_STROKE_COLOR = 'black'
    EDGE_FILL_COLOR = 'lightblue'

    TEXT_STROKE_COLOR = 'blue'
    TEXT_FILL_COLOR = 'blue'

    HOLES_STROKE_COLOR = 'red'
    HOLES_FILL_COLOR = 'white'

    NO_FACE_STROKE_COLOR = 'pink'
    NO_FACE_FILL_COLOR = 'lightpink'

    OUTLINE_STROKE_COLOR = 'purple'
    OUTLINE_FILL_COLOR = None

    match (style):
        case PathStyles.EDGE_LINES:  styleStr = f"stroke:{EDGE_STROKE_COLOR};"    f"stroke-width:{stroke_width};fill:{EDGE_FILL_COLOR}"
        case PathStyles.TEXT:        styleStr = f"stroke:{TEXT_STROKE_COLOR};"    f"stroke-width:{stroke_width};fill:{TEXT_FILL_COLOR}"
        case PathStyles.NO_FACE:     styleStr = f"stroke:{NO_FACE_STROKE_COLOR};" f"stroke-width:{stroke_width};fill:{NO_FACE_FILL_COLOR}"
        case PathStyles.HOLES:       styleStr = f"stroke:{HOLES_STROKE_COLOR};"   f"stroke-width:{stroke_width};fill:{HOLES_FILL_COLOR}"
        case PathStyles.OUTLINE:     styleStr = f"stroke:{OUTLINE_STROKE_COLOR};" f"stroke-width:{'1px'};       fill:{OUTLINE_FILL_COLOR}"
        case _:
            assert False, "Invalid parameter value. S/w exception."
    return styleStr