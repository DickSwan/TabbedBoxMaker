"""
Core BoxMaker functionality - refactored for testability
"""
from __future__ import annotations
# other imports or code come afterwards
from email import parser
from typing import Final, Tuple, List

#! /usr/bin/env python -t

from doctest import debug
import math
import os
import sys
import argparse
import copy


from pathlib import Path
from copy import deepcopy
# from turtle import left
from typing import List, Tuple, Optional, Dict, Any

from boxmaker_conversions import toPixels, toPrettyValue, toPrettyValue

from boxmaker_constants import (
    MIN_KERF_WIDTH_CNC, BoxType, TabSymmetry, LayoutStyle, KeyDividerType, 
    hAIRLINE_STROKE, NORMAL_STROKE,
    DEFAULT_DOC_TYPE, DEFAULT_KERF, DEFAULT_TAB_WIDTH, DEFAULT_LENGTH, DEFAULT_HEIGHT,
    DEFAULT_UNIT, DEFAULT_STROKE_COLOR,DEFAULT_FILL_COLOR, MIN_DIMENSION,
    DEFAULT_WIDTH,DEFAULT_FIXED_SIZE_TABS, DEFAULT_THICKNESS, MAX_DIMENSION,DEFAULT_DOCUMENT_HEIGHT,DEFAULT_DOCUMENT_WIDTH,
    DEFAULT_SPACE_BETWEEN_Parts, MIN_THICKNESS, MAX_THICKNESS, MIN_TAB_WIDTH,VIEW_MARGINS, RECOMMENDED_MAX_TAB_TO_THICKNESS_RATIO,
    MIN_TAB_TO_THICKNESS_RATIO ,MAX_TAB_TO_THICKNESS_RATIO, RECOMMENDED_MIN_TAB_TO_THICKNESS_RATIO,
    stroke_width, adjustLineThickness, get_style, HAS_DEBUG_MESSAGES,
    get_style, PathStyles,MIN_KERF_WIDTH_LASER, MIN_KERF_WIDTH_CNC,
    KeyDividerType, 
    Corner, CornerType, TAB_TAB, TAB_SLOT, SLOT_SLOT, SLOT_TAB, UNK_UNK,
    SHOW_FACE_OUTLINE,
    DEBUG_FACE_NAMES, DEBUG_FACE_EDGE_NAMES
    )

from boxmaker_exceptions import (
    DimensionError, MaterialError, ValueError, TabSizeError, SoftwareError,  
    check_validity_of_SVG_file, check_validity_of_SVG_box,
)

from boxmaker_svg import (
    formatNumeric, rect, group_start, group_end, title, 
    svg_start, svg_end, 
    path_start, path_end, polygon_start, polygon_end, 
    SVG_Point, SvgString
)

from boxmaker_face_edge import (
    FaceElements, 
)
from boxmaker_drawing_utilities import (
    PolygonBlock, GroupBlock, Transform, skew_point
)

kerf = toPixels(DEFAULT_KERF, None)
#unit = DEFAULT_UNIT

class Corners():

    def __init__(self):
        """corner types for a face""" 
        self.top_left     = UNK_UNK
        self.top_right    = UNK_UNK
        self.bottom_right = UNK_UNK
        self.bottom_left  = UNK_UNK
        return
    
    def set_corners(self, top_left : Corner, top_right : Corner, bottom_right : Corner, bottom_left : Corner):
        """
        Set the tab "corner type" orientation of each corner of face
        
        :param top_left:        Top-left     corner type
        :param top_right:       bottom-right corner type
        :param bottom_right:    bottom-right corner type
        :param bottom_left:     bottom-left  cornertype
        """
        self.top_left     = top_left
        self.top_right    = top_right
        self.bottom_right = bottom_right
        self.bottom_left  = bottom_left
        return
    
def getBoxMakerCore() -> object:
    core = BoxMakerCore()
    return core


def add_parser_arguments_CLI(parser: object, cmdPrefix: str) -> None:
    """Create command line argument parser"""

    def getPixels(value) -> float:
         return toPixels(value, DEFAULT_UNIT)

    def add_arg(name, **kwargs):
        temp = cmdPrefix + name
        parser.add_argument(temp, **kwargs)
        return

    def add_units_argument(name : str, default_value, help_text : str):
        defaultVal = str(getPixels(default_value))
        add_arg(name, type = str, default = defaultVal, help = help_text)
        return


    add_arg("unit",         type=str, default=DEFAULT_UNIT, help="Measurement Unit (px, mm, cm, in)")

    add_units_argument("length",       DEFAULT_LENGTH,      "Length of box (px, mm, cm, in)")
    add_units_argument("width",        DEFAULT_WIDTH,       "Width of box")
    add_units_argument("height",       DEFAULT_HEIGHT,      "Height of box")
    add_units_argument("thickness",    DEFAULT_THICKNESS,   "Material thickness")
    add_units_argument("kerf",         DEFAULT_KERF,        "Kerf width", )
    add_units_argument("spacing",      DEFAULT_SPACE_BETWEEN_Parts, "Space Between Parts")
    add_units_argument("tab",          DEFAULT_TAB_WIDTH,   "Tab and slot width")
    add_units_argument("dimpleheight", 0,                   "Dimple Height")
    add_units_argument("dimplelength", 0,                   "Dimple Width")

    add_arg("tabsymmetry",  type = int, choices = [
                TabSymmetry.XY_SYMMETRIC_BIG,
                TabSymmetry.XY_SYMMETRIC_SMALL,
                TabSymmetry.ROTATE_SYMMETRIC, 
                TabSymmetry.ANTI_SYMMETRIC, 
                ], 
        default = TabSymmetry.XY_SYMMETRIC_BIG, help = "Tab style")

    add_arg("style",        type = int, choices = [
                LayoutStyle.SEPARATED, 
                LayoutStyle.NESTED, 
                LayoutStyle.COMPACT,
                LayoutStyle.THREE_D,
                LayoutStyle.DEBUG
                ], 
        default=LayoutStyle.SEPARATED, help="Layout style of box in SVG file")
    
    add_arg("boxtype",      type=int, choices=[
                BoxType.FULL_BOX, 
                BoxType.NO_TOP, 
                BoxType.TWO_SIDES_OPEN, 
                BoxType.THREE_SIDES_OPEN, 
                BoxType.OPPOSITE_ENDS_OPEN,
                BoxType.TWO_PANELS_ONLY
                ],
        default = BoxType.FULL_BOX, help = "Select which sides of box to create")
    
    add_arg("fixed_size_tabs",action='store_true',  help="Fixed or Proportional Tabs")
    add_arg("divideredges",   action='store_true',  help="Divider holes on edges")
    add_arg("facerect",       action='store_true',  help="Draw outlines of each box face")
    add_arg("dividerrect",    action='store_true',  help="Draw divider rectangle outlines")
    add_arg("inside",         action='store_true',  help="Dimensions are for inside box")

    group = parser.add_mutually_exclusive_group()
    group.add_argument(cmdPrefix + 'CNC',   action='store_true', help = "Cut with CNC using dogbones")
    group.add_argument(cmdPrefix + 'laser', action='store_true', help = "Cut with laser (no dogbones)")
    
    add_arg("div_l",        type = int, default = 0, help = "Dividers (left-right plane)")
    add_arg("div_w",        type = int, default = 0, help = "Dividers (front-back plane)")
    add_arg("div_h",        type = int, default = 0, help = "Dividers (top-bottom plane)")
    add_arg("keydiv",       type = int, choices = [
                KeyDividerType.WALLS_AND_FLOOR,
                KeyDividerType.FLOOR_ONLY,
                KeyDividerType.WALLS_ONLY,
                KeyDividerType.NONE
                ], 
        default = KeyDividerType.WALLS_AND_FLOOR, help = "Key dividers into walls/floor")
    
#     if cmdPrefix == '--':
#         add_arg('--output', '-o', type = str, default='box._svg', help = 'Output SVG file')
#     else:
#         add_arg('-output', '-o', type = str, default='box._svg', help = 'Output SVG file')
    return

def format_coord(valueX: float, valueY: float) -> str:
    """formatted string value for a co-ordinate"""
    return f"{formatNumeric(valueX)},{formatNumeric(valueY)}"

class BoxMakerCore:
    """Core logic for generating tabbed box SVG files"""

    def initialize_place_face_at(self) -> None:
        """Initialize min/max box extents for placing faces and calculating bounds of SVG path"""
        self.min_x = float("inf")
        self.min_y = float("inf")
        self.max_x = float("-inf")
        self.max_y = float("-inf")
        return

    class Parms:
        def initializeParameterDefaults(self, units: str) -> None:
            """Initialize parameters to default"""

            def toRawValue(value) -> float:
                return toPixels(value, units)

            self.unit = units
            self.length = toRawValue(DEFAULT_LENGTH)
            self.width  = toRawValue(DEFAULT_WIDTH)
            self.height = toRawValue(DEFAULT_HEIGHT)
            self.tab    = toRawValue(DEFAULT_TAB_WIDTH)
            self.thickness = toRawValue(DEFAULT_THICKNESS)
            self.kerf      = toRawValue(DEFAULT_KERF)
            self.spacing   = toRawValue(DEFAULT_SPACE_BETWEEN_Parts)  
            self.dimpleheight = toRawValue(0)
            self.dimplelength = toRawValue(0)

            self.fixedSizeTabs = DEFAULT_FIXED_SIZE_TABS
            self.hairline = False
            self.inside   = False

            self.div_l = 0
            self.div_w = 0
            self.div_h = 0
            self.tabsymmetry = TabSymmetry.XY_SYMMETRIC_BIG
            self.divideredges = True
            self.dividerrect  = True
            self.facerect     = True
            
            self.dogbone = False

            self.style = LayoutStyle.SEPARATED
            self.boxtype = BoxType.FULL_BOX

            self.keydiv = KeyDividerType.NONE
            return
        
        def __init__(self, units : str) :
            super().__init__()
            self.initializeParameterDefaults(units)
            return

    def initializeParameterDefaults(self, units: str) -> None:
        """Initialize parameters to default"""

        self.parms = self.Parms("mm")

        # Internal state variables, not user modifiable

        self.initialize_place_face_at()
        self.parms.marginsInPixels = VIEW_MARGINS
        return

    def __init__(self) -> None:
        """Initialize default values using constants"""
        self.initializeParameterDefaults("mm")

        # Create 'BoxFace' for each side and divider

        self.front     = self.allocate_BoxFace("Front")
        self.back      = self.allocate_BoxFace("Back")
        self.div_front_back = self.allocate_BoxFace("Div Front Back")

        self.left      = self.allocate_BoxFace("Left")
        self.right     = self.allocate_BoxFace("Right")
        self.div_left_right  = self.allocate_BoxFace("Div Left Right")
        self.top       = self.allocate_BoxFace("Top")
        self.bottom    = self.allocate_BoxFace("Bottom")
        self.div_top_bottom = self.allocate_BoxFace("Div Top Bottom")
        return

    def calculate_gap_tab_sizes(self, name : str, horiz : bool, side_length : float,  left_corner : Corner, right_corner : Corner) \
                -> tuple[SVG_Point, SVG_Point, float, int, bool, float, float]:
        """
        Calculates the starting and ending points, gap/tab sizes, and related parameters for generating tabbed edges on a box face.
        Args:
            name (str): The name or identifier for the edge being processed (used for debug output).
            horiz (bool): True if the edge is horizontal, False if vertical.
            side_length (float): The total length of the edge.
            left_corner (Corner): The Corner object representing the left (or top) corner of the edge.
            right_corner (Corner): The Corner object representing the right (or bottom) corner of the edge.
        Returns:
            tuple[SVG_Point, SVG_Point, bool, float, int, bool, float, float]:
                - start_pt (SVG_Point): The starting point of the edge.
                - end_pt (SVG_Point): The ending point of the edge.
                - gap_width (float): The calculated width of each gap/tab.
                - divisions (int): The number of divisions (tabs/gaps) along the edge.
                - material_thickness (float): The thickness of the material.
                - half_kerf (float): Half the width of the cutting tool (kerf).
        """
        #
        #  Move to the first point where the edge face will begin
    
        tab_width = self.parms.tab
        material_thickness = self.parms.thickness 
        half_kerf = self.parms.kerf / 2

        if horiz:
            left_pt = left_corner
            right_pt = right_corner
        else:
            left_pt = left_corner.flip()
            right_pt = right_corner.flip()

        start_pt = SVG_Point(0.0 - half_kerf + (0 if (left_pt.vert == CornerType.TAB) else material_thickness),
                             0.0 - half_kerf + (0 if (left_pt.horiz  == CornerType.TAB) else material_thickness)) 
        
        end_pt   = SVG_Point(side_length + half_kerf - (0 if (right_pt.vert  == CornerType.TAB) else material_thickness),
                             0.0 - half_kerf + (0 if (right_pt.horiz  == CornerType.TAB) else material_thickness))          

        if (HAS_DEBUG_MESSAGES and False):
            print(f"End at   '{formatNumeric(x)}, {formatNumeric(y)}'") 

        # determine whether even or odd number of tab - gap = tab =... requiured
        # 
        inside_length = side_length - 2 * material_thickness
        even_numb_of_gaps = (left_pt.horiz != right_pt.horiz)
        divisions = int(inside_length / tab_width)
        if divisions == 29:
            pass
        if divisions == 30:
            pass
        if even_numb_of_gaps:
            if ((divisions % 2) == 1):
                divisions -= 1
        else:
            if ((divisions % 2) == 0):
                divisions -= 1 
        if (divisions == 1):
            divisions = 3   
    
        if divisions == 29:
            pass
        if divisions == 30:
            pass
        gap_width = (inside_length / divisions)

        if (HAS_DEBUG_MESSAGES and False):
            print(f"{name} :: {"Horiz" if horiz else "Vert"}  {divisions}, {formatNumeric(side_length)}, {formatNumeric(gap_width)}"\
             f" {left_pt.horiz.get_corner_name()}--{right_pt.horiz.get_corner_name()} {left_corner.get_corner_string()} {right_corner.get_corner_string()} "\
             f"{start_pt.__str__()} {end_pt.__str__()}")
        return [start_pt, end_pt, gap_width, divisions, material_thickness, half_kerf]
    

    def get_space_between_faces(self) -> float:
        """returns the space between faces"""
        return self.parms.spacing + 2 * self.parms.kerf

    def get_uunit_value(self, value) -> float:
        return toPixels(value, self.parms.unit)

    class BoxFace():
        """class to hold definition of one face (sides or dividers) of a box definition"""

        def __init__(self, name: str, theBox: BoxMakerCore) -> None:
            """
            Initialize a BoxFace instance.
            Args:
                name (str): The name identifier for this face.
                theBox (BoxMakerCore): Reference to the parent BoxMakerCore object.
            Attributes:
                _name (str): The name identifier for this face.
                _theBox (BoxMakerCore): Reference to the parent BoxMakerCore object.
                _faceTop (BoxFace | None): Reference to the top edge's corresponding BoxFace.
                _faceRight (BoxFace | None): Reference to the right edge's corresponding BoxFace.
                _faceBottom (BoxFace | None): Reference to the bottom edge's corresponding BoxFace.
                _faceLeft (BoxFace | None): Reference to the left edge's corresponding BoxFace.
                _hasface (bool): Flag indicating whether this face has been defined.
                _length (float): The length dimension of the face.
                _width (float): The width dimension of the face.
                _is_divider (bool): Flag indicating whether this face is a divider.
                corners (Corners): Object managing the corner properties of this face.
                _face_elements (FaceElements): Object managing the elements contained within this face.
            """
            # super().__init__()
            self._faceName = name
            self._theBox = theBox

            # link the four edges of the face to their coresponding 'BoxFace'
            self._faceTop  = None
            self._faceRight = None
            self._faceBottom = None
            self._faceLeft = None

            self._hasface = False
            self._length = 0
            self._width = 0
            self._is_divider = False
            self.corners = Corners()
            self._face_elements = FaceElements(self._theBox)
            return
    
        def get_start_corner(self, other) -> Corner:
            if (self._faceTop == other):     return self.corners.top_left
            if (self._faceLeft == other):    return self.corners.top_right
            if (self._faceBottom == other):  return self.corners.bottom_right
            if (self._faceRight == other):   return self.corners.bottom_left
            return None
        
        def get_end_corner(self, other) -> Corner:
            if (self._faceTop == other):    return self.corners.top_right
            if (self._faceLeft == other):   return self.corners.bottom_right
            if (self._faceRight == other):  return self.corners.top_left
            if (self._faceBottom == other): return self.corners.bottom_left
            return None
        
        def check_integrity_of_corners(self, alias = None):
            
            def _check_corner_integrity(alias, other):

                # check back linkage

                if (self._faceTop == other):         found = True
                elif (self._faceLeft == other):      found = True
                elif (self._faceRight == other):     found = True
                elif (self._faceBottom == other):    found = True
                else:                                found = False
                if (not found):
                    print (f"Face '{self._faceName}' and '{other._na_faceNameme}' has bad linkage 1")
                    return
                
                if (alias is None):
                    alias = self
                
                elif (other._faceTop == alias):      found = True
                elif (other._faceLeft == alias):     found = True
                elif (other._faceRight == alias):    found = True
                elif (other._faceBottom == alias):   found = True
                else:                                found = False
                if (not found):
                    print (f"Face '{self._faceName}' and '{other._faceName}' has bad linkage 2")
                    return
                
                # check that matching corner has opposing value
                
                start_this = self.get_start_corner(other)
                end_this = self.get_end_corner(other)
            
                start_other = other.get_end_corner(alias)
                end_other = other.get_start_corner(alias)
                
                # valid = (start_this.horiz != end_other.horiz) and (end_this.horiz != start_other.horiz)
                valid = True
                valid = valid and (start_this.vert != CornerType.UNKNOWN) and (end_other.vert != CornerType.UNKNOWN) and (end_this.vert != CornerType.UNKNOWN)
                valid = valid and (start_this.vert != end_other.vert) and (end_this.vert != start_other.vert)
                if (not valid and False):
                    print (f"Face {self._faceName} and {other._faceName} has bad left_corner corner integrity")
                    print (f"Edge for {self._faceName} and {other._faceName} has "
                            + f"'{start_this.get_corner_string()}, {end_this.get_corner_string()}'  "
                            + f"'{start_other.get_corner_string()}, {end_other.get_corner_string()}'")
                return valid 
        
            _check_corner_integrity(alias, self._faceLeft)
            _check_corner_integrity(alias, self._faceBottom)
            _check_corner_integrity(alias, self._faceRight)
            _check_corner_integrity(alias, self._faceTop)
            return

        def _get_line_style(self) -> str:  return get_style(PathStyles.EDGE_LINES)
            
        def _get_hole_style(self) -> str:  return get_style(PathStyles.HOLES)
            
        def _get_text_style(self) -> str:  return get_style(PathStyles.TEXT)

        def initialize_position_to_origin(self) -> None:
            self._face_elements.reset_position_to_origin()
            return
            
        def place_face_at(self, _svg : SvgString, x_pos: float , y_pos : float, angle : float, shx : float = 0.0 , shy : float = 0.0) -> tuple[float, float]:
            """place the face at specified location in the generated SVG"""
            
            # self._face_elements = FaceElements(self._theBox)
            self.initialize_position_to_origin()

            if DEBUG_FACE_NAMES:
                print(f"***Place face '{self._faceName}' at {formatNumeric(x_pos)}, {formatNumeric(y_pos)}, angle {formatNumeric(angle)}, "
                        f"Corners: [{self.corners.top_left.get_corner_string()} {self.corners.top_right.get_corner_string()} "
                        f"{self.corners.bottom_right.get_corner_string()} {self.corners.bottom_left.get_corner_string()}] ")

            # print(f"Transform  to {formatNumeric(0)}, {formatNumeric(0)}, angle {angle}")
            self.build_face_at_origin()
            
            [min_x, min_y, max_x, max_y] = self.get_face_bounding_box_after_rotation_and_skew(angle, shx, shy)
            width  = max_x - min_x
            height = max_y - min_y
     
            self._rotation = angle
            self._face_elements.skew_all_elements(shx, shy)
            self._face_elements.transform_all_elements(x_pos - min_x, y_pos - min_y, angle)

            # integrity checks
            assert (width >= 0),  f"Face '{self._faceName}' width '{toPrettyValue(width, self.parms._theBox.parms.unit)}' must be non-negative"
            assert (height >= 0), f"Face '{self._faceName}' height '{toPrettyValue(height, self._theBox.parms.unit)}' must be non-negative"

            [block_left, block_top, block_right, block_bottom] = self._face_elements.get_bounding_box()
            # try:
            #     assert(block_right - block_left)  == (max_x - min_x), f"Face '{self._faceName}' length '{formatNumeric(block_right  - block_left)}' != calculated '{formatNumeric(max_x - min_x)}'"
            #     assert(block_bottom - block_top)  == (max_y - min_y), f"Face '{self._faceName}' width  '{formatNumeric(block_bottom - block_top)}'  != calculated '{formatNumeric(max_y - min_y)}'"
            # except AssertionError as e:
            #     print(e)
                
            self._theBox.min_x = min(self._theBox.min_x, block_left)
            self._theBox.min_y = min(self._theBox.min_y, block_top)
            self._theBox.max_x = max(self._theBox.max_x, block_right)
            self._theBox.max_y = max(self._theBox.max_y, block_bottom)
            
            # width  = block_right - block_left
            # height = block_bottom - block_top
            
            self.generate_svg_string(_svg)
            return [x_pos + width  + self._theBox.get_space_between_faces(),
                    y_pos + height + self._theBox.get_space_between_faces()]
    
        def draw_face_edge(self, x : float, y : float, angle_face : float, horiz : bool, adjacent_face_name : str, 
                        angle_edge : float, is_divider : bool,
                        side_length : float, side_width : float, numb_of_dividers : int,
                        left_corner : Corner, right_corner : Corner, 
                        divider_left_corner : Corner):

            self._face_elements._transform.setup(x, y, angle_edge)
            self._face_elements.draw_face_one_edge(self._faceName, adjacent_face_name, horiz, is_divider, side_length, side_width, numb_of_dividers, left_corner, right_corner, divider_left_corner)
            if DEBUG_FACE_EDGE_NAMES:
                # temp = f"{adjacent_face_name}:: {left_corner.get_corner_string()}, {right_corner.get_corner_string()})"
                temp = adjacent_face_name
                self._face_elements._draw_face_edge_name(temp, side_length, angle_edge, self._theBox.parms.thickness)
            return
        
        def draw_divider_holes(self, x : float, y : float, angle_face : float, horiz : bool, angle_edge : float, 
                        side_length : float, side_width : float, numb_of_dividers : int,  left_corner : Corner, right_corner : Corner):
                        
            def draw_hole(transform : Transform, cx : float, y_pos : float) -> PolygonBlock: 

                hole_length = gap_width
                _x = cx - material_thickness / 2 # 'cx' is the mid=point on _x-axis

                if (y_pos < 2 * gap_width) and False:
                    print(f"***draw Hole depth {formatNumeric(y_pos - half_kerf + hole_length)}, length {formatNumeric(side_width)}, gap {formatNumeric(gap_width)} ")
            
                _y = y_pos 
                if (self._theBox.parms.dogbone):
                    hole_points: Final[List[Tuple[float,  float]]] = [
                            SVG_Point(_x - half_kerf,                        _y + half_kerf),  # dogbone - top left
                            SVG_Point(_x + half_kerf,                        _y + half_kerf),  # top left
                            SVG_Point(_x + half_kerf + material_thickness,   _y + half_kerf),  # dogbone - top right
                            SVG_Point(_x - half_kerf + material_thickness,   _y + half_kerf),  # top right
                            SVG_Point(_x - half_kerf + material_thickness,   _y + hole_length - half_kerf), # bottom right
                            SVG_Point(_x + half_kerf + material_thickness,   _y + hole_length - half_kerf), # dogbone bottom right
                            SVG_Point(_x - half_kerf,                        _y + hole_length - half_kerf), # bottom right 
                            SVG_Point(_x + half_kerf,                        _y + hole_length - half_kerf), # bottom left
                            SVG_Point(_x - half_kerf,                        _y + hole_length - half_kerf), # dogbone bottom left
                            SVG_Point(_x + half_kerf,                        _y + hole_length - half_kerf), # bottom left
                            SVG_Point(_x + half_kerf,                        _y + half_kerf)   # top left
                            ] 
                else:
                    hole_points: Final[List[Tuple[float,  float]]] = [
                            SVG_Point(_x + half_kerf,                        _y + half_kerf), # top left
                            SVG_Point(_x - half_kerf + material_thickness,   _y + half_kerf), # top right
                            SVG_Point(_x - half_kerf + material_thickness,   _y + hole_length - half_kerf), # bottom right
                            SVG_Point(_x + half_kerf,                        _y + hole_length - half_kerf), # bottom left
                            SVG_Point(_x + half_kerf,                        _y + half_kerf) # top left
                            ]
                
                polygon = PolygonBlock(PathStyles.HOLES)
                for index, point in enumerate(hole_points):
                    polygon.transform_and_append_SVG_Point(transform, point)
                return polygon
            
            def draw_line(transform : Transform, _x : float) -> PolygonBlock: 
                # for debugging -- draw a rectangle around the line of holes       
                line_points: Final[List[Tuple[float,  float]]] = [
                        SVG_Point(_x - material_thickness / 2 + half_kerf,  0 - half_kerf), 
                        SVG_Point(_x + material_thickness / 2 - half_kerf,  0 - half_kerf),
                        SVG_Point(_x + material_thickness / 2 - half_kerf,  0 + side_width + half_kerf), 
                        SVG_Point(_x - material_thickness / 2 + half_kerf,  0 + side_width + half_kerf), 
                        SVG_Point(_x - material_thickness / 2 + half_kerf,  0 - half_kerf)  
                        ] 
                
                if (angle_edge == 0):
                    style_index = PathStyles.DEBUG_1
                else:       
                    style_index = PathStyles.DEBUG_2
                polygon = PolygonBlock(style_index)
                for index, point in enumerate(line_points):
                    polygon.transform_and_append_SVG_Point(transform, point)
                return polygon
            
            if (self._is_divider):
                # Divider faces don't have holes!
                return
                
            [dummy, dummy, gap_width, numb_of_holes_and_gaps,
                material_thickness, half_kerf] = self._theBox.calculate_gap_tab_sizes("Divider holes ", horiz, side_width, left_corner, right_corner)
           
            if (numb_of_dividers > 0):
                transform_edge = Transform(0, 0, angle_edge)
                transform_face = Transform(x, y, angle_face)
                transform_null = Transform(0, 0, 0)
 
                divider_spacing = (side_length - (2 * material_thickness)) / (numb_of_dividers + 1)
                for i in range(0, numb_of_dividers):
                    name = f"Divider holes {i+1} of {numb_of_dividers}. Angles: face({angle_face}, edge({angle_edge})"
                    # print(name)
                    group_block = GroupBlock(name)

                    x_pos = material_thickness + divider_spacing * (i + 1)
                    
                    if True:
                        # For debugging -- draw a rectangle around this line of holes
                        polygon_block = draw_line(transform_edge, x_pos)
                        group_block.append_block(transform_null, polygon_block)
                    
                    temp = ((material_thickness * 2) + (gap_width * numb_of_holes_and_gaps))
                    if (not math.isclose(temp, side_width, rel_tol = 1e-5)):
                        assert math.isclose(temp, side_width, rel_tol = 1e-5), "S/W error in 'gap_width' calculation"
                    y_pos = material_thickness
                    numb_holes = 0
                    numb_gaps = 0
                    _tab = left_corner.vert == CornerType.SLOT
                    for index in range(0, numb_of_holes_and_gaps):
                        # print(f" {index}: {'TAB_STRT' if _tab else 'TAB_END '} {formatNumeric(y_pos)}, holes:{numb_holes}  gaps:{numb_gaps}")
                        y_pos = material_thickness + (index * gap_width)
                        if (index == 0):
                            y_pos = 0
                        elif (index == (numb_of_holes_and_gaps - 1)):
                            y_pos += material_thickness
                        if (_tab): 
                            if (index == 0):
                                # skip the first hole. It's handled by a slot in the face edge   
                                numb_holes += 1
                                pass
                            elif (index == (numb_of_holes_and_gaps - 1)):
                                    # skip the last whole. It's handled by a slot in the face edge 
                                numb_holes += 1
                                break
                            else:
                                numb_holes += 1
                                hole_polygon = draw_hole(transform_edge, x_pos, y_pos)
                                group_block.append_block(transform_null, hole_polygon)
                        else:
                            numb_gaps += 1
                        _tab = not _tab
                    
                    self._face_elements.blocks.append_block(transform_face, group_block)
                    temp = numb_holes + numb_gaps
                    if (numb_of_holes_and_gaps != temp):
                        print(f"Divider '{self._faceName}' hole count mismatch. Expected {numb_of_holes_and_gaps} vs {temp}")
                        pass
                    # raise SoftwareError(f"Divider '{self._faceName}' hole count mismatch {numb_of_holes_and_gaps} vs {temp}")
                    else:
                        # print(f"Divider '{self._faceName}' hole count match {numb_of_holes_and_gaps}")
                        pass
                return

        def build_face_at_origin(self) -> None:      

            unit = self._theBox.parms.unit

            def formatUuint(value: float | int) -> str:
                strValue = toPrettyValue(value, unit, unit)
                return str(strValue)

            # Create elements with face located at (0, 0)

            left   = 0
            top    = 0
            right  = left + self._length
            bottom = top + self._width
            angle  = 0

            s = f"{self._faceName} ({self.numb_of_horiz_dividers}, {self.numb_of_vert_dividers})"
            self._face_elements._draw_face_name(s, (left + right) / 2, (top + bottom) / 2, 0)            

            # draw the four side of the face. 

            if self._faceName == "Top" and False:
                print(f"\nBuild face '{self._faceName}' symmetry: {self._theBox.parms.tabsymmetry.pretty_it()}  top corners: {self.corners.top_left.get_corner_string()} {self.corners.top_right.get_corner_string()}")
                pass
            match(self._theBox.parms.tabsymmetry):
                # NOTE:  four 'flip' calls are required in each case (FOR THE FIRST TWO CORNERS)!!
                case TabSymmetry.XY_SYMMETRIC_BIG | TabSymmetry.ROTATE_SYMMETRIC:
                    self.draw_face_edge(left,  top,    angle, True,  self._faceTop._faceName,      0, self._is_divider, self._length, self._width,  self.numb_of_horiz_dividers, self.corners.top_left,     self.corners.top_right,    self.corners.bottom_right)
                    self.draw_face_edge(right, top,    angle, False, self._faceRight._faceName,   90, self._is_divider, self._width,  self._length, self.numb_of_vert_dividers,  self.corners.top_right,    self.corners.bottom_right, self.corners.bottom_left)
                    self.draw_face_edge(right, bottom, angle, True,  self._faceBottom._faceName, 180, self._is_divider, self._length, self._width,  self.numb_of_horiz_dividers, self.corners.bottom_right, self.corners.bottom_left,  self.corners.top_left)
                    self.draw_face_edge(left,  bottom, angle, False, self._faceLeft._faceName,   270, self._is_divider, self._width,  self._length, self.numb_of_vert_dividers,  self.corners.bottom_left,  self.corners.top_left,     self.corners.top_right)
                  
                case TabSymmetry.XY_SYMMETRIC_SMALL:
                    self.draw_face_edge(left,  top,    angle, True,  self._faceTop._faceName,      0, self._is_divider, self._length, self._width,  self.numb_of_horiz_dividers, self.corners.top_left,     self.corners.top_right,    self.corners.bottom_right)
                    self.draw_face_edge(right, top,    angle, False, self._faceRight._faceName,   90, self._is_divider, self._width,  self._length, self.numb_of_vert_dividers,  self.corners.top_right,    self.corners.bottom_right, self.corners.bottom_left)
                    self.draw_face_edge(right, bottom, angle, True,  self._faceBottom._faceName, 180, self._is_divider, self._length, self._width,  self.numb_of_horiz_dividers, self.corners.bottom_right, self.corners.bottom_left,  self.corners.top_left)
                    self.draw_face_edge(left,  bottom, angle, False, self._faceLeft._faceName,   270, self._is_divider, self._width,  self._length, self.numb_of_vert_dividers,  self.corners.bottom_left,  self.corners.top_left,     self.corners.top_right)
                
                case _:
                    assert False, "S/W error. Unknown 'tabsymmetry' value"                    
                    #  Note: match 'flip' calls
            
            if (self.numb_of_horiz_dividers > 0):
                self.draw_divider_holes(left,  top, angle, True,   0, self._length, self._width,  self.numb_of_horiz_dividers, self.corners.top_left,        self.corners.top_right)
            if (self.numb_of_vert_dividers > 0):
                self.draw_divider_holes(right, top, angle, False, 90, self._width,  self._length, self.numb_of_vert_dividers,  self.corners.top_right.flip(), self.corners.bottom_right.flip())            

            if SHOW_FACE_OUTLINE:
                # draw a unfilled rectangle around the face
                self._face_elements.draw_face_outline(left, top, angle, self._width, self._length) 

            return
        
        def generate_svg_string(self, _svg : SvgString) -> None:
            
            group_start(_svg, self._faceName)
            self._face_elements.edge_points.generate_svg_string(_svg)

            # draw any other blocks (i.e. either 'text' | 'polygon' | 'group' )
            self._face_elements.blocks.generate_svg_string(_svg)

            if SHOW_FACE_OUTLINE:
                # draw a unfilled rectangle around the face                      
                self._face_elements.outline_points.generate_svg_string(_svg)
                 
            group_end(_svg)
            return 

        def setBoxFace(self, faceTop: object, faceRight: 
                object, faceBottom: object, faceLeft: object,
                length: float, width: float, hasFace: bool,
                is_divider: bool, numb_of_horiz_dividers: int, numb_of_vert_dividers: int) -> None:
            """initialize parameters for a face. It links the 'edges' to other faces in the box

            The four edges of a face are linked to the other edges of the box.
            If a face is not used then there are no tabs on the edges of the four connecting 'sides' (faces) for this side
            """

            self._faceTop = faceTop
            self._faceRight = faceRight
            self._faceBottom = faceBottom
            self._faceLeft = faceLeft
            self._length = length
            self._width = width
            self.numb_of_horiz_dividers = numb_of_horiz_dividers
            self.numb_of_vert_dividers = numb_of_vert_dividers
            self._is_divider = is_divider  # if (isDivider): a interior divider face else: one of six sides (top, bottom, left, right, front, back)
            self._hasface = hasFace

            self.corners = Corners()
            return

        def get_face_bounding_box_after_rotation_and_skew(self, angle : float, shx : float, shy : float) -> tuple[float, float, float, float]:
            """Returns the bounding box for the face as [min_x, min_y, max_x, max_y] or [left, top, right, bottom]"""
            # Note: does not include kerf!!!

            def rotate(X : float, Y : float, angle : float) -> SVG_Point :

                _sin = math.sin(math.radians(angle))
                _cos = math.cos(math.radians(angle))            # rotate about (0, 0)  
                _x = (X * _cos) - (Y * _sin)
                _y = (X * _sin) + (Y * _cos)
                return SVG_Point(_x, _y) 
                
            match (angle):
                #                                      ................... aftter rotation ...................
                #                                      ....left             top             right         bottom ....
                case   0:     [left, top, right, bottom] = [0,              0,              self._length, self._width]
                case  90:     [left, top, right, bottom] = [- self._width,  0,              0,            self._length]
                case 180:     [left, top, right, bottom] = [- self._length, - self._width,  0,            0]
                case 270:     [left, top, right, bottom] = [0,              - self._length, self._width,  0]
                case   _:     AssertionError("Bad software")

            check = rotate(self._length, self._width, angle)
            # if not math.isclose(check.x, left, rel_tol=1e-9):
            #     assert(False), f"Bad calculation rotation {angle} x"
            # if not math.isclose(check.y, top, rel_tol=1e-9):
            #     assert(False), f"Bad calculation rotation {angle} y"

            rect_pts = [
                SVG_Point(0,              0),
                SVG_Point(self._length,   0),
                SVG_Point(self._length,   self._width),
                SVG_Point(0,              self._width)]

            max_x = - float("inf")
            max_y = - float("inf")
            min_x = + float("inf")    
            min_y = + float("inf")    

            for index, rect_pt in enumerate(rect_pts):
                pt1 = skew_point(rect_pt.x, rect_pt.y, shx, shy)
                # max_x = max(max_x, pt1.x)
                # max_y = max(max_y, pt1.y)
                # min_x = min(min_x, pt1.x)
                # min_y = min(min_y, pt1.y)   
                
                pt = rotate(pt1.x, pt1.y, angle)
                max_x = max(max_x, pt.x)
                max_y = max(max_y, pt.y)
                min_x = min(min_x, pt.x)
                min_y = min(min_y, pt.y)       
 
            length_after_skew = max_x - min_x
            width_after_skew  = max_y - min_y  
            # length_after_skew = bottom_right.x - top_left.x
            # width_after_skew  = bottom_right.y - top_left.y 
            # x = min(top_left.x, bottom_right.x)
            # y = min(top_left.y, bottom_right.y) 
            return [min_x, min_y, max_x, max_y]       

        def get_face_width_after_rotation_and_skew(self, rotation : float, shx : float, shy : float) -> float:
            [left, top, right, bottom] = self.get_face_bounding_box_after_rotation_and_skew(rotation, shx, shy)
            return abs(right - left)

        def get_face_height_after_rotation_and_skew(self, rotation : float, shx : float, shy : float) -> float:
            [left, top, right, bottom] = self.get_face_bounding_box_after_rotation_and_skew(rotation, shx, shy)
            return abs(bottom - top)

    def allocate_BoxFace(self, name: str) -> BoxFace:
        """get a new 'face' object for one face (top, bottom, left, right, front, back, divider faces)"""
        theFace = self.BoxFace(name, self)
        return theFace

    def printIt(self, name, kwargValue, parsed, px="", mm="", cm="", inch="") -> None:
        """print input paraameter in various 'unit' conversions (px, mm, cm, in) for debugging"""

        if isinstance(kwargValue, int) or isinstance(kwargValue, float):
            kwargValue = f"{kwargValue:>8}"

        print(f"   {name:>20} {(kwargValue):>10} {(parsed):>10} {px:>10} {mm:>10} {cm:>10} {inch:>10}")

    def prettyPrintParms(self, kwargs) -> None:

        def getParserInput(name):
            for key, value in kwargs.items():
                if key == name:
                    return value

            # Not found. Not specified in 'kwargs'
            return ".."
      
        def printUnit(self) -> None:
            value = getattr(self, "unit")
            self.printIt("unit", value, "pixels", "px", "mm", "cm", "in")
            return

        def printSimple(self, name) -> None:
            value = getattr(self, name)
            self.printIt("unit", getParserInput(name), value, "", "", "", "")
            return

        def printMeasurement(name) -> None:

            def toRawValue(value) -> str:
                temp = f"{toPixels(value, self):10.1f}"
                return temp

            if hasattr(self, name):
                inputValue = getattr(self, name)
                value = inputValue
                self.printIt(name, getParserInput(name),  inputValue, toPrettyValue(value, "px", "px"), toPrettyValue(value, "px", "mm").
                        toPrettyValue(value, "px", "cm"), toPrettyValue(value, "px", "in"))
            else:
                self.printIt(name, "UNDEFINED", "", "")
            return
       
        print("\n    Pretty and Raw formats for measurement parameters")
        printSimple("unit")
        self.printIt("Name", "**kwargs", "Parsed", "")
        printUnit()

        measurementParms = [
            "length",
            "width",
            "height",
            "tab",
            "thickness",
            "stroke_width",
            "kerf",
            "spacing",
            "dimpleheight",
            "dimplelength",
        ]

        # verify the fields that are based on 'measurement' (px, mm, cc, in) qualifiers
        for name in measurementParms:
            printMeasurement(name)
        return

    def setParametersForCLI(self, **kwargs) -> None:
        """Set box parameters from keyword arguments for test programs.

            Dump them on console in raw and pretty format for debugging

        Args:
            **kwargs: Parameter name-value pairs to set
        """

        def getPixels(value) -> float:
            # inputValue = getattr(self, key, value)
            number = toPixels(value, unit)
            if value == number:
                return value
            else:
                return number

        parser = argparse.ArgumentParser(description = "Generate tabbed box SVG files")
        add_parser_arguments_CLI(parser, "--")

        for key, value in kwargs.items():  # store the parameters from 'kwargs'
            if hasattr(self.parms, key):
                setattr(self.parms, key, value)
            else:
                pass

        unit = self.parms.unit

        self.parms.length =  self.parms.length
        self.parms.width = self.parms.width
        self.parms.height = self.parms.height
        self.parms.thickness = self.parms.thickness
        self.parms.kerf = self.parms.kerf
        self.parms.spacing = self.parms.spacing
        self.parms.tab = self.parms.tab
        self.parms.dimpleheight = self.parms.dimpleheight
        self.parms.dimplelength = self.parms.dimplelength
        self.parms.tabsymmetry  = self.parms.tabsymmetry
        self.parms.divideredges = self.parms.divideredges
        self.parms.dividerrect  = self.parms.dividerrect
        self.parms.facerect     = self.parms.facerect 

        self.parms.inside       = self.parms.inside

        self.parms.style = self.parms.style
        self.parms.boxtype = self.parms.boxtype
        
        self.parms.dogbone = self.parms.dogbone

        self.parms.div_l = self.parms.div_l
        self.parms.div_w = self.parms.div_w
        self.parms.div_h = self.parms.div_h
        self.parms.keydiv = self.parms.keydiv
        # self.parms.inside = True if self.parms.inside else False
        self.parms.inside = self.parms.inside

        # 0 = output file name

        # self.prettyPrintParms(kwargs)
        return

    def set_parameters(self):
        pass

    def toFormattedValue(self, value) -> str:
        if isinstance(value, str):
            units = value[-2:]
            match (units):
                case 'in' | 'mm' | 'cm'  | 'px':
                    return value
        
        return toPrettyValue(value, self.parms.unit, self.parms.unit)

    def _validate_dimensions(self) -> None:
        """Validate box dimensions are within acceptable ranges"""

        def printWarning(e: str):
            self.log(f"Warning: 'f{e}'")
            return

        dimensions = [
            ("length", self.parms.length),
            ("width", self.parms.width),
            ("height", self.parms.height),
        ]

        # Material thickness validation

        minValue = self.get_uunit_value(MIN_THICKNESS)
        if self.parms.thickness < self.get_uunit_value(MIN_THICKNESS):
            e =  MaterialError(f"Material thickness '{self.toFormattedValue(self.parms.thickness)}' must be at least '{self.toFormattedValue(MIN_THICKNESS)}")
            raise MaterialError(e)

        if self.parms.thickness > self.get_uunit_value(MAX_THICKNESS):
            e = f"Material thickness '{self.toFormattedValue(self.parms.thickness)}' must be less than '{self.toFormattedValue(MAX_THICKNESS)}'"
            raise MaterialError(e)

        # check minimum tab size
        if self.parms.tab < self.get_uunit_value(MIN_TAB_WIDTH):
            e = f"Tab width '{self.toFormattedValue(self.parms.tab)}' must be at least '{self.toFormattedValue(MIN_TAB_WIDTH)}"
            raise TabSizeError(e)
                    
        # check minimum kerf width for dogbone
        if (self.parms.dogbone):
            if self.parms.kerf < self.get_uunit_value(MIN_KERF_WIDTH_CNC):
                e = f"CNC Kerf width '{self.toFormattedValue(self.parms.kerf)}' must be at least '{self.toFormattedValue(MIN_KERF_WIDTH_CNC)}'"
                raise TabSizeError(e)
        
        else: # laser cutting:
            # check minimum kerf width for laser cutting
            if self.parms.kerf < self.get_uunit_value(MIN_KERF_WIDTH_LASER):
                e = f"Laser Kerf width '{self.toFormattedValue(self.parms.kerf)}' must be at least '{self.toFormattedValue(MIN_KERF_WIDTH_LASER)}'"
                raise TabSizeError(e)

        # check each dimension to make sure it is in range 'MIN < sideLength < MAX'
        for name, sideLength in dimensions:
            if sideLength < self.get_uunit_value(MIN_DIMENSION):
                e = f"'{name}' of  '{self.toFormattedValue(sideLength)}' is less than minimum allowed '{self.toFormattedValue(MIN_DIMENSION)}'"
                raise DimensionError(e)
            if sideLength > self.get_uunit_value(MAX_DIMENSION):
                e = f"'{name}' of '{self.toFormattedValue(sideLength)}' is more than maximum allowed '{self.toFormattedValue(MAX_DIMENSION)}'"
                raise DimensionError(e)
            if sideLength < kerf:
                e = f"'{name}' length of '{self.toFormattedValue(sideLength)}' is too small for kerf '{self.toFormattedValue(kerf)}'"
                raise DimensionError(e)
            
            # Validate that all side lengths are at least 3 times the tab size
            if (sideLength / 3) < self.parms.tab:
                e = f"Side '{name}' of {self.toFormattedValue(sideLength)} is too small for tab width {self.toFormattedValue(self.parms.tab)}"
                raise TabSizeError(e)
          
            # Check if material is too thick for dimensions
            if (sideLength / 3) <= self.parms.thickness:
                e = f"Side '{name}' of {self.toFormattedValue(sideLength)} is too small for material thickness of {self.toFormattedValue(self.parms.thickness)}"
                raise MaterialError(e)

        # Tab to thickness ratio validation (tabs can be thinner but become weak)
        min_tab_for_thickness = self.parms.thickness * MIN_TAB_TO_THICKNESS_RATIO
        recommended_min_tab = self.parms.thickness * RECOMMENDED_MIN_TAB_TO_THICKNESS_RATIO
        recommended_max_tab = self.parms.thickness * RECOMMENDED_MAX_TAB_TO_THICKNESS_RATIO
        absolute_max_tab = self.parms.thickness * MAX_TAB_TO_THICKNESS_RATIO

        if self.parms.tab < min_tab_for_thickness:
            e = (
                f"Tab width '{self.toFormattedValue(self.parms.tab)}' is too small"
                f" - minimum is '{self.toFormattedValue(min_tab_for_thickness)}' "
                f"(thickness({self.toFormattedValue(self.parms.thickness)}) × {MIN_TAB_TO_THICKNESS_RATIO}). "
                f"Tabs thinner than this become very weak."
            )
            raise TabSizeError(e)

        # Issue warning for weak tabs (but don't fail)
        if self.parms.tab < recommended_min_tab:
            printWarning(
                f"Warning: Tab width '{self.toFormattedValue(self.parms.tab)})' is less than recommended minimum of"
                f"({self.toFormattedValue(recommended_min_tab)}). Tabs may be weak."
            )

        # fixed bug where height was not checked. And incorrectly used 'min' instead of 'max'

        max_physical_tab = float("+inf")
        for name, sideLength in dimensions:
            max_physical_tab = min(max_physical_tab, sideLength / 3)

        # Only fail for extremely large tabs that exceed physical limits
        if self.parms.tab > absolute_max_tab and self.parms.tab <= max_physical_tab:
            raise TabSizeError(
                f"Tab width ({self.toFormattedValue(self.parms.tab)}) is excessively large "
                f"{(self.parms.tab / self.parms.thickness):.1f} x thickness). "
                f"Consider using smaller tabs for better joint geometry."
            )

        # Issue warning for unusually large tabs (but allow them for big boxes)
        if self.parms.tab > recommended_max_tab and self.parms.tab <= absolute_max_tab:
            printWarning(
                f"Info: Large tab width '{self.toFormattedValue(self.parms.tab)}' is "
                f"{(self.parms.tab / self.parms.thickness):.1f} x material thickness. "
                f"This is fine for large boxes but may be excessive for smaller ones."  
            )
       
        if (self.parms.div_h > 0) and (self.parms.div_l > 0) and (self.parms.div_w > 0):
            raise TabSizeError("Cannot have dividers in all three dimensions")
        return

    def log(self, text: str) -> None:
        """Log text to file if SCHROFF_LOG environment variable is set"""
        if "SCHROFF_LOG" in os.environ:
            with open(os.environ.get("SCHROFF_LOG"), "a") as f:
                f.write(text + "\n")

    def convert_to_universal_units(self):
        """
        Save original length parameters and convert them to numeric values of pixels

        :param core: BoxMakerCore object containing the parameter values from CLI arguments parsing
        :type core: BoxMakerCore
        """
        self.parms_original = copy.deepcopy(self.parms)

        self.parms.length       = self.get_uunit_value(self.parms.length)
        self.parms.width        = self.get_uunit_value(self.parms.width)
        self.parms.height       = self.get_uunit_value(self.parms.height)
        self.parms.thickness    = self.get_uunit_value(self.parms.thickness)
        self.parms.kerf         = self.get_uunit_value(self.parms.kerf)
        self.parms.spacing      = self.get_uunit_value(self.parms.spacing)
        self.parms.tab          = self.get_uunit_value(self.parms.tab)
        self.parms.dimpleheight = self.get_uunit_value(self.parms.dimpleheight)
        self.dimplelength       = self.get_uunit_value(self.parms.dimplelength)
        return

    def restore_original_values(self):
        self.parms = self.parms_original
        return
    
    def check_corners(self):
        self.top.check_integrity_of_corners()
        self.bottom.check_integrity_of_corners()
        self.left.check_integrity_of_corners()
        self.right.check_integrity_of_corners()
        self.front.check_integrity_of_corners()
        self.back.check_integrity_of_corners()
        self.div_top_bottom.check_integrity_of_corners(self.top)
        self.div_front_back.check_integrity_of_corners(self.front)
        self.div_left_right.check_integrity_of_corners(self.left)

    def generate_box_SVG(self) -> str:
        """Main function to generate the box geometry

        Return is string of SVG commands for the box. It does not include the
        SVG header code for the file

        Raises:
            DimensionError: If box dimensions are invalid
            MaterialError:  If material thickness is invalid
            TabSizeError:   If tab size configuration is invalid

        Box geometry includes _svg code for each of the rectangular shaped faces
        of the block
        """

        self.convert_to_universal_units()
 
        self._validate_dimensions()

        try:
            # Setup global variables (converted from original)
            halfkerf = kerf / 2

            # Set line thickness based on bool flag
            adjustLineThickness(self.parms.hairline)

            X = self.parms.length
            Y = self.parms.width
            H = self.parms.height

            if (self.parms.inside):  # if inside dimension selected correct values to outside dimension
                X += self.parms.thickness * 2
                Y += self.parms.thickness * 2
                H += self.parms.thickness * 2  # Note: Validation is now handled by _validate_dimensions()

            # Determine which faces the box has based on the box type
            hasTop = hasBottom = hasFront = hasBack = hasLeft = hasRight = True
            match (self.parms.boxtype):
                case BoxType.FULL_BOX:              pass
                case BoxType.NO_TOP:                hasTop = False
                case BoxType.TWO_SIDES_OPEN:        hasTop = hasFront = False
                case BoxType.THREE_SIDES_OPEN:      hasTop = hasFront = hasRight = False
                case BoxType.OPPOSITE_ENDS_OPEN:    hasTop = hasBottom = False
                case BoxType.TWO_PANELS_ONLY:       hasTop = hasFront = hasBack = hasRight = False

                case _:
                    e = f"Error: Unknown box type '{self.boxtype}'"
                    raise Exception(e)

            has_div_LR = self.parms.div_w > 0 # left-right dividers
            has_div_FB = self.parms.div_l > 0 # front-back dividers
            has_div_TB = self.parms.div_h > 0 # top-bottom dividers   

            #                              ................adjoining faces...............  ..dimensions..
            #                              faceTop,     faceRight,  faceBottom,  faceLeft, length, width, hasFace,  isDivider, numb_of_horiz and vertical dividers

            self.top.setBoxFace(           self.back,  self.right, self.front,  self.left,  X,  Y,     hasTop,     False,  self.parms.div_w, self.parms.div_l)
            self.bottom.setBoxFace(        self.back,  self.left,  self.front,  self.right, X,  Y,     hasBottom,  False,  self.parms.div_w, self.parms.div_l)
            self.div_top_bottom.setBoxFace(self.back,  self.right, self.front,  self.left,  X,  Y,     has_div_TB, True,   self.parms.div_w, self.parms.div_l)

            self.front.setBoxFace(         self.top,   self.right, self.bottom, self.left,  X,  H,     hasFront,   False,  self.parms.div_w, self.parms.div_h)
            self.back.setBoxFace(          self.top,   self.left,  self.bottom, self.right, X,  H,     hasBack,    False,  self.parms.div_w, self.parms.div_h)
            self.div_front_back.setBoxFace(self.top,   self.right, self.bottom, self.left,  X,  H,     has_div_FB, True,   self.parms.div_w, self.parms.div_h)

            self.left.setBoxFace(          self.top,   self.front, self.bottom, self.back,  Y,  H,     hasLeft,    False,  self.parms.div_l, self.parms.div_h)
            self.right.setBoxFace(         self.top,   self.back,  self.bottom, self.front, Y,  H,     hasRight,   False,  self.parms.div_l, self.parms.div_h)
            self.div_left_right.setBoxFace(self.top,   self.front, self.bottom, self.back,  Y,  H,     has_div_LR, True,   self.parms.div_l, self.parms.div_h)

            # Calculate face orientations

            match (self.parms.tabsymmetry):

                case TabSymmetry.XY_SYMMETRIC_BIG:  # x-y symmetric tabs
                
                    self.top.corners.set_corners(           TAB_TAB,   TAB_TAB,   TAB_TAB,   TAB_TAB)
                    self.bottom.corners.set_corners(        TAB_TAB,   TAB_TAB,   TAB_TAB,   TAB_TAB)
                    self.div_top_bottom.corners.set_corners(TAB_TAB,   TAB_TAB,   TAB_TAB,   TAB_TAB)
                    
                    self.left.corners.set_corners(          SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)
                    self.right.corners.set_corners(         SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)
                    self.div_left_right.corners.set_corners(SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)

                    # self.front.corners.set_corners(         TAB_SLOT,  TAB_SLOT,  TAB_SLOT,  TAB_SLOT)
                    # self.back.corners.set_corners(          TAB_SLOT,  TAB_SLOT,  TAB_SLOT,  TAB_SLOT)
                    # self.div_front_back.corners.set_corners(TAB_SLOT,  TAB_SLOT,  TAB_SLOT,  TAB_SLOT)
   
                    self.front.corners.set_corners(         TAB_SLOT,  TAB_SLOT,  TAB_SLOT,  TAB_SLOT)
                    self.back.corners.set_corners(          TAB_SLOT,  TAB_SLOT,  TAB_SLOT,  TAB_SLOT)
                    self.div_front_back.corners.set_corners(TAB_SLOT,  TAB_SLOT,  TAB_SLOT,  TAB_SLOT)
                    
                case TabSymmetry.XY_SYMMETRIC_SMALL:  # x-y symmetric tabs
                
                    self.top.corners.set_corners(           SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)
                    self.bottom.corners.set_corners(        SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)
                    self.div_top_bottom.corners.set_corners(SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)
                    
                    self.left.corners.set_corners(          TAB_TAB,   SLOT_TAB,  TAB_TAB,   SLOT_TAB)
                    self.right.corners.set_corners(         TAB_TAB,   SLOT_TAB,  TAB_TAB,   SLOT_TAB)
                    self.div_left_right.corners.set_corners(TAB_TAB,   SLOT_TAB,  TAB_TAB,   SLOT_TAB)

                    self.front.corners.set_corners(         TAB_TAB,   SLOT_TAB,  TAB_TAB,   SLOT_TAB)
                    self.back.corners.set_corners(          TAB_TAB,   SLOT_TAB,  TAB_TAB,   SLOT_TAB)
                    self.div_front_back.corners.set_corners(TAB_TAB,   SLOT_TAB,  TAB_TAB,   SLOT_TAB)
                    
                case TabSymmetry.ROTATE_SYMMETRIC:  # waffle-block style rotationally symmetric tabs
                    
                    self.top.corners.set_corners(           TAB_TAB,   SLOT_SLOT, TAB_TAB,   SLOT_SLOT)
                    self.bottom.corners.set_corners(        TAB_TAB,   SLOT_SLOT, TAB_TAB,   SLOT_SLOT)
                    self.div_top_bottom.corners.set_corners(TAB_TAB,   SLOT_SLOT, TAB_TAB,   SLOT_SLOT)

                    self.left.corners.set_corners(          SLOT_SLOT, TAB_TAB,   SLOT_SLOT, TAB_TAB)
                    self.right.corners.set_corners(         SLOT_SLOT, TAB_TAB,   SLOT_SLOT, TAB_TAB)
                    self.div_left_right.corners.set_corners(SLOT_SLOT, TAB_TAB,   SLOT_SLOT, TAB_TAB)

                    self.front.corners.set_corners(         TAB_SLOT,  SLOT_TAB,  TAB_SLOT,  SLOT_TAB)
                    self.back.corners.set_corners(          TAB_SLOT,  SLOT_TAB,  TAB_SLOT,  SLOT_TAB)
                    self.div_front_back.corners.set_corners(TAB_SLOT,  SLOT_TAB,  TAB_SLOT,  SLOT_TAB)

                case _:
                    raise ValueError("Invalid tabsymmetry value")

            self.check_corners()

            # Get face widths for layout calculations

            def place_dividers(_svg : SvgString, _yPos: float) -> tuple[float, float]:
                """Function to place all three divider types, if they exist, into the SVG"""

                def place_divider(face, _xPos : float, _yPos : float, _angle : float) -> None:
                    if face._hasface:
                        (_xPos, _yPos) = face.place_face_at(_svg, _xPos, _yPos, _angle)
                        return [_xPos, _yPos]
                    else:
                        [left, top, right, bottom] = face.get_face_bounding_box_after_rotation_and_skew(_angle, 0, 0)
                        width = right - left
                        _xPos += width + face._theBox.get_space_between_faces()
                        return [_xPos, _yPos]

                _xPos = self.get_uunit_value(VIEW_MARGINS)

                if not (self.div_left_right._hasface or self.div_top_bottom._hasface or self.div_front_back._hasface):
                    return [_xPos, _yPos]  # no dividers to place
               
                [_xPos, next_y1] = place_divider(self.div_left_right, _xPos, _yPos, 90)
                if self.div_top_bottom._hasface:
                    [temp, next_y2] = place_divider(self.div_top_bottom, _xPos, _yPos, 0)
                    [_xPos, next_y2] = place_divider(self.div_front_back, _xPos, next_y2, 0)
                    [_xPos, next_y3] = place_divider(self.div_front_back, temp, _yPos, 90)
                    next_y2 = max(next_y2, next_y3)
                else:
                    [_xPos, next_y2] = place_divider(self.div_front_back, _xPos, _yPos, 0)
                next_y = max(next_y1, next_y2)
                return [_xPos, next_y]

            def place_left_top_front(_svg : SvgString, _yPos : float) ->  tuple[float, float]:
                """Function to place left, top, front into the SVG"""
                
                _xPos = toPixels(VIEW_MARGINS, None)
                (_xPos, height1) = self.left.place_face_at(_svg, _xPos, _yPos, 90)
                (_xPos, height2) = self.top.place_face_at(_svg, _xPos, _yPos, 0)
                (_xPos, height3) = self.front.place_face_at(_svg, _xPos, _yPos, 270)  
                next_y = max(height1, height2, height3)
                return [_xPos, next_y]
                
            def place_left_top_right_bottom(_svg : SvgString, _yPos : float) -> tuple[float, float]:
                """Function to place left, top, right into the SVG"""
                    
                _xPos = toPixels(VIEW_MARGINS, None)
                (_xPos, height1) = self.left.place_face_at(_svg, _xPos, _yPos, 90)
                (_xPos, height2) = self.top.place_face_at(_svg, _xPos, _yPos, 0)
                (_xPos, height3) = self.right.place_face_at(_svg, _xPos, _yPos, 270)   
                (_xPos, height4) = self.bottom.place_face_at(_svg, _xPos , _yPos, 180) 
                next_y = max(height1, height2, height3, height4)
                return [_xPos, next_y]

            def place_separate(_svg : SvgString, _yPos : float) -> tuple[float, float]:   

                # First row contains back face in column 2
                _xPos = toPixels(VIEW_MARGINS, None)
                column2 = toPixels(VIEW_MARGINS, None)
                column2 += self.left.get_face_width_after_rotation_and_skew(90, 0, 0) + self.get_space_between_faces()

                (_xPos, _yPos) = self.back.place_face_at(_svg, column2, _yPos, 180)

                # second row contains left, top, right, bottom faces in columns 1,2,3,4                   
                (_xPos, _yPos) = place_left_top_right_bottom(_svg, _yPos)

                # third row contains bottom face in column 2
                (_xPos, _yPos) = self.front.place_face_at(_svg, column2, _yPos, 0)

                # fourth row contains divider faces
                (_xPos, _yPos) = place_dividers(_svg, _yPos)
                return [_xPos, _yPos]
                                
            def place_debug(_svg : SvgString, _yPos : float)  -> tuple[float, float]:
                """Function to place all nine faces into the SVG for debugging"""

                _xPos = toPixels(VIEW_MARGINS, None)
                (_xPos, height1) = self.left.place_face_at(_svg, _xPos, _yPos, 0)
                (_xPos, height2) = self.right.place_face_at(_svg, _xPos, _yPos, 0)
                (_xPos, height3) = self.div_left_right.place_face_at(_svg, _xPos, _yPos, 0)   
                _yPos = max(height1, height2, height3)   
                
                _xPos = toPixels(VIEW_MARGINS, None)
                (_xPos, height1) = self.top.place_face_at(_svg, _xPos, _yPos, 0)
                (_xPos, height2) = self.bottom.place_face_at(_svg, _xPos, _yPos, 0)
                (_xPos, height3) = self.div_top_bottom.place_face_at(_svg, _xPos, _yPos, 0)  
                _yPos = max(height1, height2, height3)   

                _xPos = toPixels(VIEW_MARGINS, None)
                (_xPos, height1) = self.front.place_face_at(_svg, _xPos, _yPos, 0)
                (_xPos, height2) = self.back.place_face_at(_svg, _xPos, _yPos, 0)
                (_xPos, height3) = self.div_front_back.place_face_at(_svg, _xPos, _yPos, 0)  
                _yPos = max(height1, height2, height3)    
                return [_xPos, _yPos]

            def place_3D(_svg : SvgString, _yPos : float) ->  tuple[float, float]:
                
                # create face elements so that they can be skewed
                # 
                # _xPos = 0
                shx = 0.0
                shy = 0.0
                height_top_1 = self.top.get_face_height_after_rotation_and_skew(self, -0.5,  0.0) 
                height_top_2 = self.top.get_face_height_after_rotation_and_skew(self,  0.0,  0.0) 
                height_top_3 = self.top.get_face_height_after_rotation_and_skew(self, +0.5,  0.0) 
                height_top_4 = self.top.get_face_height_after_rotation_and_skew(self,  0.0, -0.5) 
                height_top_5 = self.top.get_face_height_after_rotation_and_skew(self,  0.0,  0.0) 
                height_top_6 = self.top.get_face_height_after_rotation_and_skew(self,  0.0, +0.5) 

                width_top_1 = self.top.get_face_width_after_rotation_and_skew(self, -0.5,  0.0) 
                width_top_2 = self.top.get_face_width_after_rotation_and_skew(self,  0.0,  0.0) 
                width_top_3 = self.top.get_face_width_after_rotation_and_skew(self, +0.5,  0.0) 
                width_top_4 = self.top.get_face_width_after_rotation_and_skew(self,  0.0, -0.5) 
                width_top_5 = self.top.get_face_width_after_rotation_and_skew(self,  0.0,  0.0) 
                width_top_6 = self.top.get_face_width_after_rotation_and_skew(self,  0.0, +0.5) 
               
                temp = SvgString("")

                _yPos = toPixels(VIEW_MARGINS, None)
                
                # first row
                _xPos = toPixels(VIEW_MARGINS, None)
                (_xPos, height2) = self.top.place_face_at(  _svg, _xPos, _yPos,   0, 0.0,  0.0)     
                _xPos += 50    
                (_xPos, height1) = self.top.place_face_at(  _svg, _xPos, _yPos,   0, 0.0, +0.5) 
                _xPos += 50    
                (_xPos, height3) = self.top.place_face_at(  _svg, _xPos, _yPos,   0, 0.0, -0.5)     
                _xPos += 50    
                _yPos = max(height1, height2, height3)                
                _yPos = (height1)                
                
                _yPos += 50

                # new row
                _xPos = toPixels(VIEW_MARGINS, None)
                (_xPos, height1) = self.top.place_face_at(  _svg, _xPos, _yPos,   0, -0.5,  0.0)     
                _xPos += 50    
                (_xPos, height2) = self.top.place_face_at(  _svg, _xPos, _yPos,   0,  0.0,  0.0)     
                _xPos += 50 
                (_xPos, height3) = self.top.place_face_at(  _svg, _xPos, _yPos,   0, +0.5,  0.0)     
                _yPos = max(height1, height2, height3)    

                _yPos += 50

                # # new row
                _xPos = toPixels(VIEW_MARGINS, None)
                (_xPos, height1) = self.top.place_face_at(  _svg, _xPos, _yPos,   0, -0.5, -0.5)     
                _xPos += 50    
                (_xPos, height2) = self.top.place_face_at(  _svg, _xPos, _yPos,   0,  0.0,  0.0)     
                _xPos += 50 
                (_xPos, height3) = self.top.place_face_at(  _svg, _xPos, _yPos,   0, +0.5, +0.6)     
                _yPos = max(height1, height2, height3)    

                _yPos += 50
                
                # new row
                _yPos = max(height1, height2)
                _xPos = toPixels(VIEW_MARGINS, None)
                (_xPos, height1) = self.top.place_face_at(  _svg, _xPos, _yPos,   0, 0.0, -0.5)     
                (_xPos, height2) = self.top.place_face_at(  _svg, _xPos, _yPos,   0, 0.0, +0.5)     
                (_xPos, height3) = self.front.place_face_at(_svg, _xPos, _yPos,   0, 0.0,  0.0)         
                (_xPos, height4) = self.right.place_face_at(_svg, _xPos, _yPos, 270, 0.0,  0.5)  
                _yPos = max(height1, height2, height3, height4)

                return [_xPos, _yPos]
            

            self.initialize_place_face_at()
            
            _svg = SvgString("")
            _yPos = toPixels(VIEW_MARGINS, None)
            match (self.parms.style):

                case LayoutStyle.SEPARATED:  # Diagramatic Layout
                    (_xPos, _yPos) = place_separate(_svg,  _yPos)

                case LayoutStyle.NESTED:  # 3 Piece Layout
                    # single row contains left, top and front faces in columns 1,2,3
                    (_xPos, _yPos) = place_left_top_front(_svg, _yPos)

                case LayoutStyle.COMPACT:  # Inline(compact) Layout
                    # single row contains left, top and front faces in columns 1,2,3, and dividers in columns 4, 5, 6
 
                    (_xPos, _yPos) = place_left_top_front(_svg, _yPos)
                    (_xPos, _yPos) = place_dividers(_svg, _yPos)

                case LayoutStyle.THREE_D:  # Inline(compact) Layout
                    # three dimensional view of box with three faces visible
                    (_xPos, _yPos) = place_3D(_svg, _xPos, _yPos)

                case LayoutStyle.DEBUG:  # Inline(compact) Layout
                    # three dimensional view of box with three faces visible
                    (_xPos, _yPos) = place_separate(_svg, _yPos)
                    (_xPos, _yPos) = place_debug(_svg, _yPos)

                case _:
                    raise ValueError("Invalid layout style of {self.style}")

            return _svg.s

        except Exception as e:
            e = f"Error: Error in generate_box_SVG: {e}"
            print(e)
            raise ValueError(e)
    # finally:
        self.restore_original_values()

    def generate_file_svg(self) -> str:
        """
        Generate SVG file content for tabbed box. Includes SVG for header

        Returns a str of SVG commands
        """

        def generate_svg_header(_svg : SvgString, width: float | int, height: float | int) -> str:

            _svg.s += f'<?xml version="1.0" encoding="UTF-8" standalone="no"?>'
            # svg_content = f'<?xml version="1.0" encoding="cp1252" standalone="no"?>'
            _svg.s += DEFAULT_DOC_TYPE
            svg_start(_svg, width, height)
            title(_svg, "Box Maker SVG Output")
            return

        box_svg = self.generate_box_SVG()
        check_validity_of_SVG_box(box_svg)

        margin = self.get_uunit_value(DEFAULT_SPACE_BETWEEN_Parts)
        width  = (self.max_x - self.min_x) + 2 * margin
        height = (self.max_y - self.min_y) + 2 * margin


        _svg = SvgString("")
        generate_svg_header(_svg, width, height)
        rect(_svg, 0, 0, width, height, fill="white")  # for debugging, fill the window with 'white'

        try:
            if (box_svg is not None) and (len(box_svg) > 0):
                group_start(_svg, "box_parts")
                _svg.s += box_svg
                group_end(_svg, "box_parts")

            else:
                # No SVG generated. This is error
                pass

        except Exception as e:
            print(f"❌ Generate valid SVG failed: {e}")
        
        svg_end(_svg)

        check_validity_of_SVG_file(_svg.s)
        return _svg.s