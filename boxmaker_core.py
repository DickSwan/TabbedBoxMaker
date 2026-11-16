"""
Core BoxMakerEffect functionality - refactored for testability
"""
from __future__ import annotations
# other imports or code come afterwards
# from email import parser
from typing import Final, List, Any, Tuple
from types import NoneType

#! /usr/bin/env python -t

#from doctest import debug
import math
import os
import sys
import argparse
from enum import IntEnum
from ssl import HAS_ALPN
# from numpy import angle
from typing import List, Any


# Try to import Inkscape modules, fallback gracefully for CLI usage

import gettext


_ = lambda x: x  # Simple fallback for translation
_ = gettext.gettext

import shlex

from boxmaker_constants import (
    MIN_KERF_WIDTH_CNC, 
    DEFAULT_DOC_TYPE, DEFAULT_KERF, DEFAULT_TAB_WIDTH, DEFAULT_LENGTH, DEFAULT_HEIGHT, 
    MIN_DIMENSION,
    DEFAULT_WIDTH, DEFAULT_THICKNESS, MAX_DIMENSION,
    DEFAULT_SPACE_BETWEEN_PARTS, DOCUMENT_MARGINS, MIN_THICKNESS, MAX_THICKNESS, MIN_TAB_WIDTH,VIEW_MARGINS, 
    RECOMMENDED_MAX_TAB_TO_THICKNESS_RATIO,
    MIN_TAB_TO_THICKNESS_RATIO ,MAX_TAB_TO_THICKNESS_RATIO, RECOMMENDED_MIN_TAB_TO_THICKNESS_RATIO,
    HAS_DEBUG_MESSAGES, MIN_KERF_WIDTH_LASER,
    PathStyles, TabSymmetry, LayoutStyle, DividerKeys,
    # TAB_TAB, TAB_SLOT, SLOT_SLOT, SLOT_TAB, UNK_UNK,
    UUnitParm, to_Uunit_Value, get_UUnitParm_from_string, get_UUnitParm_from_UUnitParm, 
    HAS_DEBUG_MESSAGES, 
)

from boxmaker_exceptions import (
    DimensionError, MaterialError, TabSizeError, SoftwareError, ParameterError, ConversionError,
    printWarning, printError, SoftwareError
)

from SVG_Drawing_Utilities import (
    formatNumeric, rect, group_start, group_end, title, svg_start, svg_end, merge_sub_extent,
    _draw_text_string,
    SVG_Point, SvgString, PolygonBlock, GroupBlock, TextBlock, Transform, Extents, skew_point
)


from SVG_Drawing_Utilities import (SVG_Point, formatNumeric, Transform, GroupBlock, TextBlock, 
                                   PolygonBlock, Extents, merge_sub_extent)

def splitCommmandStr(command_str : str) :
    """Split the string safely into a list""" 
    assert (isinstance(command_str, str | None)) , "Bad command string"     
    command_list = shlex.split(command_str)
    return command_list

                
def check_validity_of_SVG_stringXXX(svg : str, needs_group :  bool) -> None:
    """
    raises AssertionError if 'svg' is not a string containing valid SVG code
    """
    try:
        assert ('<path' in svg) or ('<polygon' in svg),    "SVG missing <path> element"
        if (needs_group):
            assert ('<g' in svg) and ('</g' in svg),       "SVG missing <group> element"
            assert ('<svg' in svg) and ('</svg>' in svg),  "SVG missing <svg> element"
                   
    except AssertionError as e:
        print(f"❌ Error: {e}")
        raise AssertionError(e)
    return

from typing import Tuple, Optional

def check_validity_of_SVG_string(svg_string: str, needs_group :  bool) -> None:
    """
    Validates a string for proper XML syntax and SVG root node structure.
    
    Returns:
        (True, None) if the string is a valid SVG layout.
        (False, error_message) if it contains structural or formatting syntax errors.
    """
    import xml.etree.ElementTree as ET
    
    if not svg_string or not svg_string.strip():
       e = "The input string is empty or contains only whitespace."
       raise AssertionError(e)    
    
    check_validity_of_SVG_stringXXX(svg_string, needs_group)
        
    try:
        # Step 1: Parse the string (catches basic syntax errors, unclosed tags, etc.)
        root = ET.fromstring(svg_string)
        
        # Step 2: Extract tag name ignoring any XML namespaces
        root_tag = root.tag.split('}')[-1] if '}' in root.tag else root.tag
        
        # Step 3: Enforce that the top-level element is an <svg> wrapper
        if root_tag.lower() != 'svg':
            e = f"Invalid root element '<{root.tag}>'. An SVG must start with an '<svg>' element."
            #raise AssertionError(e) ################# TEMP DEBUG COMMENTED OUT #####################
            
        return
        
    except ET.ParseError as e:
        # Returns the specific line number, column number, and error explanation
        e = f"XML Syntax Error: {e}"
        # Write to file
        with open("BadSyntax.svg", "w") as f:
            f.write(svg_string)
        ###
        root = ET.fromstring(svg_string)
        ###
        raise AssertionError(e)
    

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
    
def getBoxMakerCore(args: object = None) -> BoxMakerCore:
    core = BoxMakerCore(args)
    return core

def convert_to_universal_units_for_CLI(parms):
    """
    convert original length parameters to numeric values of pixels
    """
    try:
        unit = str(parms.unit)
        parms.length       = get_UUnitParm_from_string(parms.length,       unit)
        parms.width        = get_UUnitParm_from_string(parms.width,        unit)
        parms.height       = get_UUnitParm_from_string(parms.height,       unit)
        parms.thickness    = get_UUnitParm_from_string(parms.thickness,    unit)
        parms.kerf         = get_UUnitParm_from_string(parms.kerf,         unit)
        parms.spacing      = get_UUnitParm_from_string(parms.spacing,      unit)
        parms.tab          = get_UUnitParm_from_string(parms.tab,          unit)
        parms.dimpleheight = get_UUnitParm_from_string(parms.dimpleheight, unit)
        parms.dimplelength = get_UUnitParm_from_string(parms.dimplelength, unit)

    except ConversionError as e:
        pass
    return

def normalize_special_CLI_parameters(parms):


    # some parameters are declared differently between CLI syntax and inx syntax
    #
    # for example:
    # 1) inx file has 6 checkboxes for boolean flags indicating for each of the
    #    six faces is visible.
    #
    #    CLI format is six 'argparse.BooleanOptionalAction' parameters.
    #       --front      indicates 'front' face is visible
    #       --no-front   indicates it is invisible
    #
    #2) inx has checkbox for 'dogbone'
    # 
    #   CLI has two parameters '--CNC' and '--laser' boe to set the flag

    # assert hasattr(parms, "front"), "'front' is undefined CLI parameter. S/W error"
    # assert parms.front,   "'front' is not true. S/W error"
    # assert hasattr(parms, "back"),  "'back' is undefined CLI parameter. S/W error"
    if hasattr(parms, "CNC") and parms.CNC:
        parms.dogbone = True
    elif hasattr(parms, "laser") and parms.laser:
        parms.dogbone = False
    elif not hasattr(parms, "dogbone"): 
        parms.dogbone = False # default if neither specified
    return

def normalize_parameters(parms):
    """convert symbolic names to numeric values"""

    match str(parms.keydiv):
        case 'none'  | '0':  parms.keydiv = DividerKeys.NONE
        case 'all'   | '1':  parms.keydiv = DividerKeys.ALL
        case 'walls' | '2':  parms.keydiv = DividerKeys.WALLS
        case 'floor' | '3':  parms.keydiv = DividerKeys.FLOOR   
        case _:  assert False, f"Invalid 'keydiv' parm of {parms.keydiv}"
    
    match str(parms.tabsymmetry):
        case  'symmetric'    | '0':  parms.tabsymmetry = TabSymmetry.XY_SYMMETRIC_BIG
        case  'small'        | '1':  parms.tabsymmetry = TabSymmetry.XY_SYMMETRIC_SMALL
        case  'rotate'       | '2':  parms.tabsymmetry = TabSymmetry.ROTATE_SYMMETRIC
        case  'antisymetric' | '3':  parms.tabsymmetry = TabSymmetry.ANTI_SYMMETRIC
        case _: assert False, f"Invalid 'tabsymmetry' parm of {parms.tabsymmetry}"    

    match str(parms.style):
        case  'seperate' | '1':  parms.style = LayoutStyle.SEPARATED
        case  'nested'   | '2':  parms.style = LayoutStyle.NESTED
        case  'compact'  | '3':  parms.style = LayoutStyle.COMPACT
        case  '3D'       | '4':  parms.style = LayoutStyle.THREE_D
        # case  'debug'    | '5':  parms.style = LayoutStyle.DEBUG
        case _: assert False, f"Invalid 'style' parm of {parms.style}"    
    return

def add_parser_arguments_CLI(parser : argparse.ArgumentParser, cli_list : list[str]) -> object:
    """Create command line argument parser"""

    cmdPrefix = "--"

    def add_arg(name : str, **kwargs: Any):
        name = cmdPrefix + name
        parser.add_argument(name, **kwargs)
        return

    def add_arg2(name : str, name2 : str | None = None, **kwargs):
        name = cmdPrefix + name
        if isinstance(name2, str):
            name2 = cmdPrefix + name2
            parser.add_argument(name, name2, **kwargs)
        else:
            parser.add_argument(name, **kwargs)
        return

    def add_measurement_param(name : str, default_value : UUnitParm | float | int, help_text : str):
        if isinstance(default_value, int | float):
            defaultVal = str(default_value)
        else:
            defaultVal = str(default_value)
        add_arg(name, type = str, default = defaultVal, help = help_text)
        return

    def addParameters() :

        add_arg("unit",  type = str, choices = [
                    'px',
                    'mm',
                    'cm', 
                    'in', ], 
            default = 'mm', help = "Unit of measurement")

        add_measurement_param("length",       DEFAULT_LENGTH,      "Length of box (px, mm, cm, in)")
        add_measurement_param("width",        DEFAULT_WIDTH,       "Width of box")
        add_measurement_param("height",       DEFAULT_HEIGHT,      "Height of box")
        add_measurement_param("thickness",    DEFAULT_THICKNESS,   "Material thickness")
        add_measurement_param("kerf",         DEFAULT_KERF,        "Kerf width")

        add_measurement_param("tab",          DEFAULT_TAB_WIDTH,   "Tab and slot width")
        add_arg("fixedSizeTabs",  action='store_true',  help="Fixed or Proportional Tabs")

        add_arg("inside",         action='store_true',  help="Dimensions are for inside box")
        add_arg("hairline",       action='store_true',  help="Use hairline for display line width")

        add_measurement_param("spacing",      DEFAULT_SPACE_BETWEEN_PARTS, "Space Between Parts")
        add_measurement_param("dimpleheight", 0,                   "Dimple Height")
        add_measurement_param("dimplelength", 0,                   "Dimple Width")

        add_arg("tabsymmetry",  type = str, choices = [
                    'symmetric',
                    'small',
                    'rotate', 
                    'antisymetric', 
                    
                    str(TabSymmetry.XY_SYMMETRIC_BIG),
                    str(TabSymmetry.XY_SYMMETRIC_SMALL),
                    str(TabSymmetry.ROTATE_SYMMETRIC), 
                    str(TabSymmetry.ANTI_SYMMETRIC), 
                    ], 
            default = str(TabSymmetry.XY_SYMMETRIC_BIG), help = "Tab style")

        add_arg("style",        type = str, choices = [
                    'seperate', 
                    'nested', 
                    'compact',
                    '3D',
                    # 'debug', 
                                
                    str(LayoutStyle.SEPARATED), 
                    str(LayoutStyle.NESTED), 
                    str(LayoutStyle.COMPACT),
                    # str(LayoutStyle.DEBUG),
                    str(LayoutStyle.THREE_D)], 
            default=str(LayoutStyle.SEPARATED), help="Layout style of box faces")
        
        add_arg("keydiv",  type = str, choices = [
                    'none', 
                    'all', 
                    'walls', 
                    'floor',

                    str(DividerKeys.NONE),
                    str(DividerKeys.ALL),
                    str(DividerKeys.WALLS), 
                    str(DividerKeys.FLOOR)], 
            default = str(DividerKeys.ALL), help = "Key dividers into faces")
    
        add_arg("div_front",        type = int, default = 0, help = "Dividers (left-right plane)")
        add_arg("div_side",        type = int, default = 0, help = "Dividers (front-back plane)")
        add_arg("div_top",        type = int, default = 0, help = "Dividers (top-bottom plane)")

        # Flags for which faces are visible. Parms are '--front' or '__no-front'
        add_arg("front",  action=argparse.BooleanOptionalAction,  default = True,  help="Visible Face (front)")
        add_arg("back",   action=argparse.BooleanOptionalAction,  default = True,  help="Visible Face (back)")
        add_arg("left",   action=argparse.BooleanOptionalAction,  default = True,  help="Visible Face (left)")
        add_arg("right",  action=argparse.BooleanOptionalAction,  default = True,  help="Visible Face (right)")
        add_arg("top",    action=argparse.BooleanOptionalAction,  default = False, help="Visible Face (top)")
        add_arg("bottom", action=argparse.BooleanOptionalAction,  default = True,  help="Visible Face (bottom)")
        
        add_arg("divideredges",   action='store_true',  help="Divider holes on edges")
        
        add_arg2("output", "o", type = str, default = "", help = "Output SVG file")
        add_arg2("description", "d", type = str, default = "Tabbed Box", help = "Description of the box")

        group = parser.add_mutually_exclusive_group()
        group.add_argument(cmdPrefix + 'CNC',   action='store_true', help = "Cut with CNC using dogbones")
        group.add_argument(cmdPrefix + 'laser', action='store_true', help = "Cut with laser (no dogbones)")

        add_arg("debug_zero_spacing",   action='store_true',  help="Use zero spacing between faces")
        add_arg("debug_face_fill",      action='store_true',  help="Backgroumd Fill of face")
        add_arg("debug_divider_outline",action='store_true',  help="Draw Divider outlines")
        add_arg("debug_face_names",     action='store_true',  help="Draw face names")
        add_arg("debug_edge_names",     action='store_true',  help="Draw face edge names")

        add_arg("show_shape_outline",   action='store_true',  help="Show shape outline")
        add_arg("show_kerf",            action='store_true',  help="Show kerf")
        add_arg("show_legend",          action='store_true',  help="Show legend")

        # Setup defaults for Debugging
        parser.set_defaults(
            debug_face_names = False,
            debug_edge_names = False
        )
        return
    
    addParameters()

    try:
        args = None
        unknown = None  # Define here so that if next line throws an exception then they ar still defined
        args, unknown = parser.parse_known_args((cli_list))
        if (unknown is not None) and (len(unknown) > 0):
            for index, bad_parm in enumerate(unknown):
                if ((index % 2) == 0) and not (bad_parm.find("boxmaker.py") >= 0):
                    print(f"⚠️ Invalid CLI Parameter '{bad_parm}' ignored")

    except SystemExit as e:
        if e.code == 0:
            pass
            # sys.Exit(0) when '--help' parameter used
            return None
        else:
            print(f"⚠️ 'sysExit({str(e.code)}) during parsing ")

        args = None
        unknown = None
        return e.code  

    finally:
        pass 

    normalize_special_CLI_parameters(args)
    normalize_parameters(args)
    convert_to_universal_units_for_CLI(args)  
    return args

def format_coord(valueX: float, valueY: float) -> str:
    """formatted string value for a co-ordinate"""
    return f"{formatNumeric(valueX)},{formatNumeric(valueY)}"
   
def validate_dimensions(parms) -> None:
    """Validate box dimensions are within acceptable ranges"""
    
    dimensions = [
        ("length", parms.length),
        ("width",  parms.width),
        ("height", parms.height),
    ]

    # Material thickness validation

    minValue = MIN_THICKNESS.px()
    if parms.thickness.px() < MIN_THICKNESS.px():
        e =  MaterialError(f"Material thickness '{parms.thickness}' must be at least '{MIN_THICKNESS}'")
        raise MaterialError(e)

    if parms.thickness.px() > MAX_THICKNESS.px():
        e = f"Material thickness '{parms.thickness}' must be less than '{MAX_THICKNESS}'"
        raise MaterialError(e)

    # check minimum tab size
    if parms.tab.px() < MIN_TAB_WIDTH.px():
        e = f"Tab width '{parms.tab}' must be at least '{MIN_TAB_WIDTH}'"
        raise TabSizeError(e)
                   
    # check kerf is smaller than material thickness
    if parms.kerf.px() >= parms.thickness.px():
        e = f"Kerf '{parms.kerf}' must be smaller than material thickness '{parms.thickness}'"
        raise MaterialError(e)

    # check kerf is smaller than tab
    if parms.kerf.px() >= parms.tab.px():
        e = f"Kerf '{parms.kerf}' must be smaller than tab width '{parms.tab}'"
        raise MaterialError(e)
                                                                   
    # check minimum kerf width for dogbone
    if (parms.dogbone):
        if parms.kerf.px() < MIN_KERF_WIDTH_CNC.px():
            e = f"CNC Kerf width '{parms.kerf}' must be at least '{MIN_KERF_WIDTH_CNC}'"
            raise TabSizeError(e)
    
    else: # laser cutting:
        # check minimum kerf width for laser cutting
        if parms.kerf.px() < MIN_KERF_WIDTH_LASER.px():
            e = f"Laser Kerf width '{parms.kerf}' must be at least '{MIN_KERF_WIDTH_LASER}'"
            raise TabSizeError(e)

    # check each dimension to make sure it is in range 'MIN < sideLength < MAX'
    for name, sideLength in dimensions:
        if sideLength.px() < MIN_DIMENSION.px():
            e = f"'{name}' of  '{sideLength}' is less than minimum allowed '{MIN_DIMENSION}'"
            raise DimensionError(e)
        if sideLength.px() > MAX_DIMENSION.px():
            e = f"'{name}' of '{sideLength}' is more than maximum allowed '{MAX_DIMENSION}'"
            raise DimensionError(e)
        if sideLength.px() < parms.kerf.px():
            e = f"'{name}' length of '{sideLength}' is too small for kerf '{parms.kerf}'"
            raise DimensionError(e)
        
        # Validate that all side lengths are at least 3 times the tab size
        if (sideLength.px() / 3) < parms.tab.px():
            e = f"'{name}' of '{sideLength}' is too small for tab width '{parms.tab}'"
            raise TabSizeError(e)
        
        # Check if material is too thick for dimensions
        if (sideLength.px() / 3) <= parms.thickness.px():
            e = f"'{name}' of '{sideLength}' is too small for material thickness of '{parms.thickness}'"
            raise MaterialError(e)

    def scaled(base: UUnitParm, scale_factor : float) -> UUnitParm:
        scaled_Value = get_UUnitParm_from_UUnitParm(base)
        if (scale_factor != 1.0):
            scaled_Value.px_value = scaled_Value.px_value * scale_factor
        return scaled_Value

    # Tab to thickness ratio validation (tabs can be thinner but become weak)

    tab_thickness_ratio = parms.tab.px() / parms.thickness.px()
    absolute_max_tab = scaled(parms.thickness, MAX_TAB_TO_THICKNESS_RATIO)

    if tab_thickness_ratio < MIN_TAB_TO_THICKNESS_RATIO:
        e = (
            f"Tab width '{parms.tab}' is too small. "
            f"The Tab / Thickness ratio of {tab_thickness_ratio:.2f} must be above {MIN_TAB_TO_THICKNESS_RATIO}). "
            f"Tabs thinner than this become very weak."
        )
        raise TabSizeError(e)

    # Issue warning for weak tabs (but don't fail)
    if tab_thickness_ratio < RECOMMENDED_MIN_TAB_TO_THICKNESS_RATIO:
        printWarning(
            f"Tab width {parms.tab} is too small. "
            f"The Tab / Thickness ratio of {tab_thickness_ratio:.2f} is below recommended value of "
            f"{RECOMMENDED_MIN_TAB_TO_THICKNESS_RATIO}). "
        )

    # fixed bug where height was not checked. And incorrectly used 'min' instead of 'max'

    for name, sideLength in dimensions:
        max_side_tab_size = sideLength.px() / 3

        # Only fail for extremely large tabs that exceed physical limits
        if parms.tab.px() > absolute_max_tab.px() and parms.tab.px() > max_side_tab_size:
            raise TabSizeError(
                f"Tab width ({parms.tab}) for edge {name} is excessively large, "
                f"{(parms.tab.px() / parms.thickness.px()):.1f} x thickness ({parms.thickness}). "
                f"Consider using smaller tabs for better joint geometry."
            )

    # Issue warning for unusually large tabs (but allow them for big boxes)
    if tab_thickness_ratio > RECOMMENDED_MAX_TAB_TO_THICKNESS_RATIO and tab_thickness_ratio <= MAX_TAB_TO_THICKNESS_RATIO:
        printWarning(
            f"Large tab width '{parms.tab}' is "
            f"{(tab_thickness_ratio):.2f} x thickness ({parms.thickness}). "
            f"This is fine for large boxes but may be excessive for smaller ones."  
        )
    
    if (parms.div_top > 0) and (parms.div_front > 0) and (parms.div_side > 0):
        raise TabSizeError("Cannot have dividers in all three planes")
    return

         
class BoxMakerCore:
    """Core logic for generating tabbed box SVG files"""

             
    class Faces:

        def __init__(self, the_core : BoxMakerCore):
            self.front     = the_core.allocate_BoxFace("Front")
            self.back      = the_core.allocate_BoxFace("Back")
            self.div_front = the_core.allocate_BoxFace("Div Front Plane")

            self.left      = the_core.allocate_BoxFace("Left")
            self.right     = the_core.allocate_BoxFace("Right")
            self.div_side  = the_core.allocate_BoxFace("Div Side Plane")

            self.top       = the_core.allocate_BoxFace("Top")
            self.bottom    = the_core.allocate_BoxFace("Bottom")
            self.div_top = the_core.allocate_BoxFace("Div Top Plane")  
            return

                 
    def __init__(self, args) -> None:
            
        """Initialize parameters to default"""

        self.parms = args

        # Internal state variables, not user modifiable

        # self.extents = Extents()
        # Create 'BoxFace' for each side and divider     
        self.faces = BoxMakerCore.Faces(self)
        return

    def calculate_gap_tab_sizes(self, horiz : bool, side_length : float, has_adjacent_face : bool, left_corner : Corner, right_corner : Corner) \
                -> tuple[SVG_Point, SVG_Point, float, int, float, float]:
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
    
        tab_width = self.parms.tab.px() 
        material_thickness : float = self.parms.thickness.px()
        half_kerf : float = self.parms.kerf.px()  / 2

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

        inside_length = side_length - 2 * material_thickness
        if not has_adjacent_face:
            divisions = 1  # adjacent face not present. No tabs/slots. But still may have divider "half-slots"
            start_pt.y = 0
            end_pt.y = 0
        else:
            # determine whether even or odd number of tab - gap = tab =... requiured
            # 
            even_numb_of_gaps = (left_pt.horiz != right_pt.horiz)
            divisions = int(inside_length / tab_width)
            if even_numb_of_gaps:
                if ((divisions % 2) == 1):
                    divisions -= 1
            else:
                if ((divisions % 2) == 0):
                    divisions -= 1 
            if (divisions == 1):
                divisions = 3   
    
        gap_width = (inside_length / divisions)

        return (start_pt, end_pt, gap_width, divisions, material_thickness, half_kerf)
    

    def get_space_between_faces(self) -> float:
        """returns the space between faces"""

        if self.parms.debug_zero_spacing:
            return - self.parms.thickness.px()
        else:
            return self.parms.spacing.px() + 2 * self.parms.kerf.px()

    def place_box_description(self, _svg : SvgString, x_pos: float , y_pos : float):
        return
    def build_box_description_at_origin(self) -> None:
        return   
        
    class Edges():

        def __init__(self) -> None:
            # link the four edges of the face to their coresponding 'BoxFace'
            self.top: BoxMakerCore.BoxFace   = None # pyright: ignore[reportAttributeAccessIssue]
            self.right: BoxMakerCore.BoxFace  = None # pyright: ignore[reportAttributeAccessIssue]
            self.bottom: BoxMakerCore.BoxFace = None # pyright: ignore[reportAttributeAccessIssue]
            self.left: BoxMakerCore.BoxFace   = None # pyright: ignore[reportAttributeAccessIssue]
            self.pair: BoxMakerCore.BoxFace   = None # pyright: ignore[reportAttributeAccessIssue]
            return

    class BoxFace():
        """class to hold definition of one face (sides or dividers) of a box definition"""

        def __init__(self, name: str, _the_core: BoxMakerCore) -> None:
            """
            Initialize a BoxFace instance.
            Args:
                name (str): The name identifier for this face.
                _the_core (BoxMakerCore): Reference to the parent BoxMakerCore object.
            Attributes:
                _name (str): The name identifier for this face.
                _the_core (BoxMakerCore): Reference to the parent BoxMakerCore object.
                edge.top (BoxFace | None): Reference to the top edge's corresponding BoxFace.
                face.right (BoxFace | None): Reference to the right edge's corresponding BoxFace.
                face.bottom (BoxFace | None): Reference to the bottom edge's corresponding BoxFace.
                face.left (BoxFace | None): Reference to the left edge's corresponding BoxFace.
                _hasface (bool): Flag indicating whether this face has been defined.
                _length (float): The length dimension of the face.
                _width (float): The width dimension of the face.
                _is_divider (bool): Flag indicating whether this face is a divider.
                corners (Corners): Object managing the corner properties of this face.
                _face_element (FaceElement): Object managing the element contained within this face.
            """

            self.name = name
            self.the_core = _the_core

            self.edge =  BoxMakerCore.Edges()


            self._hasface = False
            self._length = 0
            self._width = 0
            self._is_divider = False
            self.corners = Corners()
            self._face_element = FaceElement(self.the_core)
            return
    
        def get_start_corner(self, other: BoxMakerCore.BoxFace) -> Corner:
            if (self.edge.top == other):     return self.corners.top_left
            if (self.edge.left == other):    return self.corners.top_right
            if (self.edge.bottom == other):  return self.corners.bottom_right
            if (self.edge.right == other):   return self.corners.bottom_left
            assert False, "Invalid face name found"
        
        def get_end_corner(self, other: BoxMakerCore.BoxFace) -> Corner:
            if (self.edge.top == other):    return self.corners.top_right
            if (self.edge.left == other):   return self.corners.bottom_right
            if (self.edge.right == other):  return self.corners.top_left
            if (self.edge.bottom == other): return self.corners.bottom_left
            assert False, "Invalid face name found"
        
        def check_integrity_of_corners(self, alias: BoxMakerCore.BoxFace | None = None):
            
            def _check_corner_integrity(alias, other: BoxMakerCore.BoxFace):

                # check back linkage

                if (self.edge.top == other):         found = True
                elif (self.edge.left == other):      found = True
                elif (self.edge.right == other):     found = True
                elif (self.edge.bottom == other):    found = True
                else:                                found = False
                if (not found):
                    print (f"Face '{self.name}' and '{other.name}' has bad linkage 1")
                    return
                
                if (alias is None):
                    alias = self
                
                elif (other.edge.top == alias):      found = True
                elif (other.edge.left == alias):     found = True
                elif (other.edge.right == alias):    found = True
                elif (other.edge.bottom == alias):   found = True
                else:                                found = False
                if (not found):
                    print (f"Face '{self.name}' and '{other.name}' has bad linkage 2")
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
                    print (f"Face {self.name} and {other.name} has bad left_corner corner integrity")
                    print (f"Edge for {self.name} and {other.name} has "
                            + f"'{start_this.get_corner_string()}, {end_this.get_corner_string()}'  "
                            + f"'{start_other.get_corner_string()}, {end_other.get_corner_string()}'")
                return valid 
        
            _check_corner_integrity(alias, self.edge.left)
            _check_corner_integrity(alias, self.edge.bottom)
            _check_corner_integrity(alias, self.edge.right)
            _check_corner_integrity(alias, self.edge.top)
            return
        
        def initialize_position_to_origin(self) -> None:
            self._face_element.code.initialize_position_to_origin()
            return
        
        def place_face_at(self, _svg : SvgString, x_pos: float , y_pos : float, angle : float, shx : float = 0.0 , shy : float = 0.0) -> tuple[float, float]:
            """place the face at specified location in the generated SVG"""
            
            # self._face_element = FaceElement(self.the_core)
            self.initialize_position_to_origin()

            # print(f"Transform  to {formatNumeric(0)}, {formatNumeric(0)}, angle {angle}")
            self.build_face_at_origin()

            angle = (angle + 360) % 360
            extents = self.get_face_bounding_box_after_rotation_and_skew(angle, shx, shy)
            width  = extents.length()
            height = extents.width()
            # sys.stderr.write(f"Place Face Rect 1: {self.name} width: {width} height: {height} :::: {extents.get_str()}\n")
     
            self._rotation = angle
            self._face_element.code.skew(shx, shy)
            self._face_element.code.transform(x_pos - extents.left, y_pos - extents.top, angle)

            # integrity checks
            assert (width >= 0),  f"Face '{self.name}' width '{to_Uunit_Value(width, self.the_core.parms.unit)}' must be non-negative"
            assert (height >= 0), f"Face '{self.name}' height '{to_Uunit_Value(height, self.the_core.parms.unit)}' must be non-negative"

            sub_extents = self._face_element.code.get_bounding_box()
            # sys.stderr.write(f"Place Face Subs: {self.name} width: {sub_extents.width()} height: {sub_extents.length()} :::: {extents.get_str()}\n")
            # try:
            #     assert(block_right - block_left)  == (max_x - min_x), f"Face '{self.name}' length '{formatNumeric(block_right  - block_left)}' != calculated '{formatNumeric(max_x - min_x)}'"
            #     assert(block_bottom - block_top)  == (max_y - min_y), f"Face '{self.name}' width  '{formatNumeric(block_bottom - block_top)}'  != calculated '{formatNumeric(max_y - min_y)}'"
            # except AssertionError as e:
            #     print(e)
                
            # merge_sub_extent(extents, sub_extents)
            # 
            # sys.stderr.write(f"Place Face Mrge: {self.name} width: {extents.width()} height: {extents.length()} :::: {extents.get_str()}\n")
            
            self.generate_svg_string(_svg)
            spacing = self.the_core.get_space_between_faces()
            return (x_pos + width  + spacing, y_pos + height + spacing)
    
        def draw_face_edge(self, x : float, y : float, horiz : bool, adjacent_face : BoxMakerCore.BoxFace, 
                        angle_edge : float, is_divider : bool,
                        side_length : float, side_width : float, numb_of_dividers : int,
                        left_corner : Corner, right_corner : Corner, 
                        divider_left_corner : Corner):

            transform = Transform(x, y, angle_edge)
            self._face_element.draw_face_one_edge(transform, self.name, adjacent_face, horiz, is_divider, side_length, side_width, numb_of_dividers, left_corner, right_corner, divider_left_corner)
            if self.the_core.parms.debug_edge_names:
                if adjacent_face.has_face:
                    temp = adjacent_face.name
                else:
                    temp = adjacent_face.name + " (invisible)"
                self._face_element._draw_face_edge_name(temp, transform, side_length, angle_edge, self.the_core.parms.thickness.px())
            return
        
        def draw_divider_holes(self, x : float, y : float, horiz : bool, angle_edge : float, 
                        side_length : float, side_width : float, numb_of_dividers : int,  left_corner : Corner, right_corner : Corner):
                        
            def draw_hole(transform : Transform, cx : float, y_pos : float) -> PolygonBlock: 

                hole_length = gap_width
                _x = cx - material_thickness / 2 # 'cx' is the mid=point on _x-axis

                if (y_pos < 2 * gap_width) and False:
                    print(f"***draw Hole depth {formatNumeric(y_pos - half_kerf + hole_length)}, length {formatNumeric(side_width)}, gap {formatNumeric(gap_width)} ")
            
                _y = y_pos 
                if (self.the_core.parms.dogbone):
                    if False:
                        # vertical dogbones
                        hole_points: List[SVG_Point] = [
                            # SVG_Point(_x + half_kerf,                        _y + half_kerf),  # top left
                            SVG_Point(_x + half_kerf,                        _y),              # dogbone - top left
                            SVG_Point(_x + half_kerf,                        _y + half_kerf),  # top left
                            
                            SVG_Point(_x - half_kerf + material_thickness,   _y + half_kerf),  # top right
                            SVG_Point(_x - half_kerf + material_thickness,   _y),              # dogbone - top left
                            SVG_Point(_x - half_kerf + material_thickness,   _y + half_kerf),  # top right
                                                        
                            SVG_Point(_x - half_kerf + material_thickness,   _y + hole_length - half_kerf), # bottom right
                            SVG_Point(_x - half_kerf + material_thickness,   _y),                           # dogbone - bottom right
                            SVG_Point(_x - half_kerf + material_thickness,   _y + hole_length - half_kerf), # bottom right
 
                            SVG_Point(_x + half_kerf,                        _y + hole_length - half_kerf), # bottom left
                            SVG_Point(_x + half_kerf,                        _y + hole_length),             # dogbone bottom left
                            SVG_Point(_x + half_kerf,                        _y + hole_length - half_kerf), # bottom left
                            
                            SVG_Point(_x + half_kerf,                        _y + half_kerf),  # top left
                             ]
                    else: 
                        # horizontal dogbones
                        hole_points: List[SVG_Point] = [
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
                    # hole_points: List[Tuple[float,  float]] = [
                    hole_points: List[SVG_Point] = [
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
            
            def draw_divider_outline(transform : Transform, _x : float) -> PolygonBlock: 
                # for debugging -- draw a rectangle around the line of divider holes       
                line_points: Final[List[SVG_Point]] = [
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

            has_adjacent_face = True
            [dummy, dummy, gap_width, numb_of_holes_and_gaps,
                material_thickness, half_kerf] = self.the_core.calculate_gap_tab_sizes(horiz, side_width, has_adjacent_face, left_corner, right_corner)
           
            if (numb_of_dividers > 0):
                transform_edge = Transform(0, 0, angle_edge)
                transform_face = Transform(x, y, 0)
                transform_null = Transform(0, 0, 0)
 
                divider_spacing = (side_length - (2 * material_thickness)) / (numb_of_dividers + 1)
                dividers = GroupBlock(PathStyles.NO_FACE, "Dividers")
                for i in range(0, numb_of_dividers):
                    name = f"Divider holes {i+1} of {numb_of_dividers}. Angle edge ({angle_edge})"
                    # print(name)
                    group_block_holes = GroupBlock(PathStyles.HOLES, name)

                    x_pos = material_thickness + divider_spacing * (i + 1)
                    
                    if self.the_core.parms.debug_divider_outline:
                        # For debugging -- draw a rectangle around this line of holes
                        polygon_block = draw_divider_outline(transform_edge, x_pos)
                        group_block_holes.append_block(transform_null, polygon_block)
                    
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
                                group_block_holes.append_block(transform_null, hole_polygon)
                        else:
                            numb_gaps += 1
                        _tab = not _tab
                    
                    dividers.append_block(transform_null, group_block_holes)
                    temp = numb_holes + numb_gaps
                    if (numb_of_holes_and_gaps != temp):
                        print(f"Divider '{self.name}' hole count mismatch. Expected {numb_of_holes_and_gaps} vs {temp}")
                        pass
                    # raise SoftwareError(f"Divider '{self.name}' hole count mismatch {numb_of_holes_and_gaps} vs {temp}")
                    else:
                        # print(f"Divider '{self.name}' hole count match {numb_of_holes_and_gaps}")
                        pass
                self._face_element.code.layer_top.append_block(transform_face, dividers)
                return

        def build_face_at_origin(self) -> None:      

            unit = self.the_core.parms.unit

            # Create element with face located at (0, 0)

            left   = 0
            top    = 0
            right  = left + self._length
            bottom = top + self._width

            if not self.has_face:
                # The face is invisible
                # Draw outline of face with the text words "Invisible" in center
                self._face_element.draw_filled_face_rect_outline(self._length, self._width)  
                temp = self.name + "(invisible)"
                self._face_element._draw_face_name(temp, PathStyles.INVISIBLE, Transform(0, 0, 0), (left + right) / 2, (top + bottom) / 2, 0)   
                return 
            
            if self.the_core.parms.show_shape_outline or True:
                # Draw outline of face.
                # Used for debugging. First item drawn so it can be over-written by actual shape
                # draw a unfilled rectangle around the face
                self._face_element.draw_filled_face_rect_outline(self._length, self._width)   

            if (self.the_core.parms.debug_face_names):
                if self.has_face:
                    style = PathStyles.TEXT
                else:
                    style = PathStyles.INVISIBLE
                self._face_element._draw_face_name(self.name, style, Transform(0, 0, 0), (left + right) / 2, (top + bottom) / 2, 0)            

            # draw the four side of the face. 

            match (self.the_core.parms.tabsymmetry):
                # NOTE:  four 'flip' calls are required in each case (FOR THE FIRST TWO CORNERS)!!
                case TabSymmetry.XY_SYMMETRIC_BIG | TabSymmetry.ROTATE_SYMMETRIC:
                    self.draw_face_edge(left,  top,    True,  self.edge.top,      0, self._is_divider, self._length, self._width,  self.numb_of_horiz_dividers, self.corners.top_left,     self.corners.top_right,    self.corners.bottom_right)
                    self.draw_face_edge(right, top,    False, self.edge.right,   90, self._is_divider, self._width,  self._length, self.numb_of_vert_dividers,  self.corners.top_right,    self.corners.bottom_right, self.corners.bottom_left)
                    self.draw_face_edge(right, bottom, True,  self.edge.bottom, 180, self._is_divider, self._length, self._width,  self.numb_of_horiz_dividers, self.corners.bottom_right, self.corners.bottom_left,  self.corners.top_left)
                    self.draw_face_edge(left,  bottom, False, self.edge.left,   270, self._is_divider, self._width,  self._length, self.numb_of_vert_dividers,  self.corners.bottom_left,  self.corners.top_left,     self.corners.top_right)
                  
                case TabSymmetry.XY_SYMMETRIC_SMALL:
                    # this appears to be same as previous case!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!  Remove??????????????!!!!!!!!!!!!!!!!!!!!!!!!!!
                    self.draw_face_edge(left,  top,    True,  self.edge.top,      0, self._is_divider, self._length, self._width,  self.numb_of_horiz_dividers, self.corners.top_left,     self.corners.top_right,    self.corners.bottom_right)
                    self.draw_face_edge(right, top,    False, self.edge.right,   90, self._is_divider, self._width,  self._length, self.numb_of_vert_dividers,  self.corners.top_right,    self.corners.bottom_right, self.corners.bottom_left)
                    self.draw_face_edge(right, bottom, True,  self.edge.bottom, 180, self._is_divider, self._length, self._width,  self.numb_of_horiz_dividers, self.corners.bottom_right, self.corners.bottom_left,  self.corners.top_left)
                    self.draw_face_edge(left,  bottom, False, self.edge.left,   270, self._is_divider, self._width,  self._length, self.numb_of_vert_dividers,  self.corners.bottom_left,  self.corners.top_left,     self.corners.top_right)
                
                case _:
                    assert False, "S/W error. Unknown 'tabsymmetry' value"                    
                    #  Note: match 'flip' calls
            
            if (self.numb_of_horiz_dividers > 0):
                self.draw_divider_holes(left,  top, True,   0, self._length, self._width,  self.numb_of_horiz_dividers, self.corners.top_left,        self.corners.top_right)
            if (self.numb_of_vert_dividers > 0):
                self.draw_divider_holes(right, top, False, 90, self._width,  self._length, self.numb_of_vert_dividers,  self.corners.top_right.flip(), self.corners.bottom_right.flip())            

            return
        
        def generate_svg_string(self, _svg : SvgString, optionalStyleStr: str | None = None) -> None:
            
            group_start(_svg, self.name, optionalStyleStr)

            if (not self.has_face) or self.the_core.parms.show_shape_outline:
                # draw a unfilled rectangle around the face                      
                self._face_element.code.layer_lower.generate_svg_string(_svg)
                
            if self.the_core.parms.show_kerf:
                # draw the kerf so that it will be underneath the line   
                self._face_element.code.edge_points.generate_svg_string(_svg, "'stroke-width'='1px'")
            
            # draw the narrow "cut line" which is mid-point of kerf
            self._face_element.code.edge_points.generate_svg_string(_svg)

            # draw any other blocks (i.e. either 'text' | 'polygon' | 'group' )
            self._face_element.code.layer_top.generate_svg_string(_svg)
                 
            group_end(_svg, self.name)
            return 

        def setBoxFace(self, faceTop: BoxMakerCore.BoxFace, faceRight: BoxMakerCore.BoxFace, 
                faceBottom: BoxMakerCore.BoxFace, faceLeft: BoxMakerCore.BoxFace,
                length: float, width: float, has_face: bool,
                is_divider: bool, numb_of_horiz_dividers: int, numb_of_vert_dividers: int) -> None:
            """initialize parameters for a face. It links the 'edges' to other faces in the box

            The four edges of a face are linked to the other edges of the box.
            If a face is not used then there are no tabs on the edges of the four connecting 'sides' (faces) for this side
            """

            self.edge.top = faceTop
            self.edge.right = faceRight
            self.edge.bottom = faceBottom
            self.edge.left = faceLeft
            self._length = length
            self._width = width
            self.numb_of_horiz_dividers = numb_of_horiz_dividers
            self.numb_of_vert_dividers = numb_of_vert_dividers
            self._is_divider = is_divider  # if (isDivider): a interior divider face else: one of six sides (top, bottom, left, right, front, back)
            self.has_face = has_face

            self.corners = Corners()
            return

        def get_face_bounding_box_after_rotation_and_skew(self, angle : float, shx : float, shy : float) -> Extents:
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

            extents = Extents()
 
            for index, rect_pt in enumerate(rect_pts):
                pt1 = skew_point(rect_pt.x, rect_pt.y, shx, shy)  
                pt = rotate(pt1.x, pt1.y, angle)
                extents.update(pt)
      
            length_after_skew = extents.length()
            width_after_skew  = extents.width()
            # length_after_skew = bottom_right.x - top_left.x
            # width_after_skew  = bottom_right.y - top_left.y 
            # x = min(top_left.x, bottom_right.x)
            # y = min(top_left.y, bottom_right.y) 
            return extents 

        def get_face_length_after_rotation_and_skew(self, rotation : float, shx : float, shy : float) -> float:
            extents = self.get_face_bounding_box_after_rotation_and_skew(rotation, shx, shy)
            return (extents.length())

        def get_face_height_after_rotation_and_skew(self, rotation : float, shx : float, shy : float) -> float:
            extents = self.get_face_bounding_box_after_rotation_and_skew(rotation, shx, shy)
            return (extents.width())

    def allocate_BoxFace(self, name: str) -> BoxFace:
        """get a new 'face' object for one face (top, bottom, left, right, front, back, divider faces)"""
        theFace = self.BoxFace(name, self)
        return theFace

    def log(self, text: str) -> None:
        """Log text to file if SCHROFF_LOG environment variable is set"""
        if "SCHROFF_LOG" in os.environ:
           schroff_filename = str(os.environ.get("SCHROFF_LOG"))
           with open(schroff_filename, "a") as f:
                f.write(text + "\n")
 
    def check_corners(self):
        self.faces.top.check_integrity_of_corners()
        self.faces.bottom.check_integrity_of_corners()
        self.faces.left.check_integrity_of_corners()
        self.faces.right.check_integrity_of_corners()
        self.faces.front.check_integrity_of_corners()
        self.faces.back.check_integrity_of_corners()
        self.faces.div_top.check_integrity_of_corners(self.faces.top)
        self.faces.div_front.check_integrity_of_corners(self.faces.front)
        self.faces.div_side.check_integrity_of_corners(self.faces.left)

    def generate_SVG_SnippetForBox(self) -> str:
        """Main function to generate the tabbed box geometry

        Return is string of SVG commands for the box. It does not include the
        SVG header code for the file

        Raises:
            DimensionError: If box dimensions are invalid
            MaterialError:  If material thickness is invalid
            TabSizeError:   If tab size configuration is invalid

        Box geometry includes _svg code for each of the rectangular faces
        of the block
        """
        
        validate_dimensions(self.parms)
        svg_string_content = self.generate_box()

        # sys.stderr.write(f"After Box Gen: L x W x H    {str(self.parms.length.px())} x {str(self.parms.width.px())} x {str(self.parms.height.px())}\n")
                   
        # Write to file
        if (isinstance(self.parms.output, str) and (len(self.parms.output) > 0)):
            with open(self.parms.output, "w") as f:
                f.write(svg_string_content)
    
        return svg_string_content

    def place_box(self) -> str:

        # Get face widths for layout calculations

        def place_dividers(_svg : SvgString, _yPos: float) -> tuple[float, float]:
            """Function to place all three divider types, if they exist, into the SVG"""

            def place_divider(face, _xPos : float, _yPos : float, _angle : float) -> tuple[float, float]:
                if face._hasface:
                    (_xPos, _yPos) = face.place_face_at(_svg, _xPos, _yPos, _angle)
                    return (_xPos, _yPos)
                else:
                    extents = face.get_face_bounding_box_after_rotation_and_skew(_angle, 0, 0)
                    _xPos += extents.length() + face.the_core.get_space_between_faces()
                    return (_xPos, _yPos)

            _xPos = VIEW_MARGINS.px()

            if not (self.faces.div_side._hasface or self.faces.div_top._hasface or self.faces.div_front._hasface):
                return (_xPos, _yPos)  # no dividers to place
            
            [_xPos, next_y1] = place_divider(self.faces.div_side, _xPos, _yPos, 90)
            if self.faces.div_top._hasface:
                [temp, next_y2] = place_divider(self.faces.div_top, _xPos, _yPos, 0)
                [_xPos, next_y2] = place_divider(self.faces.div_front, _xPos, next_y2, 0)
                [_xPos, next_y3] = place_divider(self.faces.div_front, temp, _yPos, 90)
                next_y2 = max(next_y2, next_y3)
            else:
                [_xPos, next_y2] = place_divider(self.faces.div_front, _xPos, _yPos, 0)
            next_y = max(next_y1, next_y2)
            return (_xPos, next_y)

        def place_left_top_front(_svg : SvgString, _yPos : float) ->  tuple[float, float]:
            """Function to place left, top, front into the SVG"""
            
            _xPos = VIEW_MARGINS.px()
            (_xPos, height1) = self.faces.left.place_face_at(_svg, _xPos, _yPos, 90)
            (_xPos, height2) = self.faces.top.place_face_at(_svg, _xPos, _yPos, 0)
            (_xPos, height3) = self.faces.front.place_face_at(_svg, _xPos, _yPos, 270)  
            next_y = max(height1, height2, height3)
            return (_xPos, next_y)

        class Pair:
            def __init__(self, face :BoxMakerCore.BoxFace, angle: float):
                self.face = face
                self.angle = angle
                return

        def place_faces_on_one_line(_svg : SvgString, _yPos : float, face_list: List[Pair]) -> tuple[float, float]:
                
            _xPos = VIEW_MARGINS.px()
            next_y = float("-inf")
            for i, one_face in enumerate(face_list):
                (_xPos, height) = one_face.face.place_face_at(_svg, _xPos, _yPos, one_face.angle)
                next_y = max(next_y, height)
            return (_xPos, next_y)        
            
        def place_left_top_right_bottom(_svg : SvgString, _yPos : float) -> tuple[float, float]:
            """Function to place left, top, right into the SVG"""

            faces = [
                Pair(self.faces.left,   90),
                Pair(self.faces.top,     0),
                Pair(self.faces.right, 270),
                Pair(self.faces.bottom,  0),
            ]
            return place_faces_on_one_line(_svg, _yPos, faces)      

        def place_left_bottom_right_top(_svg : SvgString, _yPos : float) -> tuple[float, float]:
            """Function to place left, top, right into the SVG"""

            faces = [
                Pair(self.faces.left,   270),
                Pair(self.faces.bottom,   0),
                Pair(self.faces.right,   90),
                Pair(self.faces.top,      0),
            ]
            return place_faces_on_one_line(_svg, _yPos, faces)                  


        def place_separate_single_invisible(_svg : SvgString, _yPos : float) -> tuple[float, float]:   
            placements = (
                (("bottom", 0), ("left",  270), ("right", 270), ("front", 270),  ("back",  270),  ("front", 180)),
                (("top",    0), ("right", 270), ("left", 270),  ("bottom",270),  ("front", 270),  ("bottom", 180)),

                (("left",   0), ("front", 270), ("back", 270),  ("right", 270),  ("left", 270),   ("right", 180)),
                (("right",  0), ("back",  270), ("left", 270),  ("left",  270),  ("right", 270),  ("left", 180)),

                (("front",  0), ("right", 270), ("left", 270),  ("top", 270),    ("bottom", 270), ("back", 180)),
                (("back",   0), ("right", 270), ("left", 270),  ("bottom", 270), ("top", 270),    ("front", 180)),
            )      
            invisible = (
                self.faces.top.has_face,
                self.faces.bottom.has_face,
                self.faces.right.has_face,
                self.faces.left.has_face,
                self.faces.back.has_face,
                self.faces.front.has_face,
            )      
            next_y = 0
            return (_xPos, next_y)

        def place_separate(_svg : SvgString, _yPos : float) -> tuple[float, float]:   

            # First row contains back face in column 2
            _xPos = VIEW_MARGINS.px()
            column2 = VIEW_MARGINS.px()
            column2 += self.faces.left.get_face_length_after_rotation_and_skew(90, 0, 0) + self.get_space_between_faces()

            (xPos1, _yPos) = self.faces.back.place_face_at(_svg, column2, _yPos, 0)

            # second row contains left, top, right, bottom faces in columns 1,2,3,4                   
            (xPos2, _yPos) = place_left_bottom_right_top(_svg, _yPos)

            # third row contains front face in column 2, followed by optional legend 
            (xPos3, _yPos1) = self.faces.front.place_face_at(_svg, column2, _yPos, 180)
            (xPos3, _yPos2) = optionally_place_legend(_svg, xPos3, _yPos)
            _yPos = max(_yPos1, _yPos2)

            # fourth row contains divider faces
            (xPos4, _yPos) = place_dividers(_svg, _yPos)
            next_x = max(xPos1, xPos2, xPos3, xPos4)
            return (next_x, _yPos)
                            
        def place_diagram(_svg : SvgString, _yPos : float, 
                          face : BoxMakerCore.BoxFace, 
                          pair_face : BoxMakerCore.BoxFace, 
                          angle_top : int, 
                          angle_bottom : int, 
                          angle_horiz : int) -> tuple[float, float]:   

            # First row contains back face in column 2. Calculate X position
            _xPos = VIEW_MARGINS.px()
            column2 = VIEW_MARGINS.px()
            column2 += face.edge.left.get_face_length_after_rotation_and_skew(angle_horiz, 0, 0) + self.get_space_between_faces()

            (xPos1, _yPos) = face.edge.top.place_face_at(_svg, column2, _yPos, angle_top)

            # second row contains face.left, face, face.right, bottom faces in columns 1,2,3,4 
            _faces = [
                Pair(face.edge.left,   angle_horiz),
                Pair(face,             0),
                Pair(face.edge.right,  - angle_horiz),
                Pair(pair_face,        0),
            ]
            (xPos2, _yPos) = place_faces_on_one_line(_svg, _yPos, _faces)                       

            # third row contains front face in column 2, followed by optional legend 
            (xPos3, _yPos1) = face.edge.bottom.place_face_at(_svg, column2, _yPos, angle_bottom)
            (xPos3, _yPos2) = optionally_place_legend(_svg, xPos3, _yPos)
            _yPos = max(_yPos1, _yPos2)

            # fourth row contains divider faces
            (xPos4, _yPos) = place_dividers(_svg, _yPos)
            next_x = max(xPos1, xPos2, xPos3, xPos4)
            return (next_x, _yPos)
                            
        def place_debug(_svg : SvgString, _yPos : float)  -> tuple[float, float]:
            """Function to place all nine faces into the SVG for debugging"""

            _xPos = VIEW_MARGINS.px()
            (_xPos, height1) = self.faces.left.place_face_at(_svg, _xPos, _yPos, 0)
            (_xPos, height2) = self.faces.right.place_face_at(_svg, _xPos, _yPos, 0)
            (_xPos, height3) = self.faces.div_side.place_face_at(_svg, _xPos, _yPos, 0)   
            _yPos = max(height1, height2, height3)   
            
            _xPos = VIEW_MARGINS.px()
            (_xPos, height1) = self.faces.top.place_face_at(_svg, _xPos, _yPos, 0)
            (_xPos, height2) = self.faces.bottom.place_face_at(_svg, _xPos, _yPos, 0)
            (_xPos, height3) = self.faces.div_top.place_face_at(_svg, _xPos, _yPos, 0)  
            _yPos = max(height1, height2, height3)   

            _xPos = VIEW_MARGINS.px()
            (_xPos, height1) = self.faces.front.place_face_at(_svg, _xPos, _yPos, 0)
            (_xPos, height2) = self.faces.back.place_face_at(_svg, _xPos, _yPos, 0)
            (_xPos, height3) = self.faces.div_front.place_face_at(_svg, _xPos, _yPos, 0)  
            _yPos = max(height1, height2, height3)    
            return (_xPos, _yPos)

        def place_3D(_svg : SvgString,  _yPos : float) -> tuple[float, float]:
            
            # create face element so that they can be skewed
            # 
            shx = 0.0
            shy = 0.0
            height_top_1 = self.faces.top.get_face_height_after_rotation_and_skew(0.0, -0.5,  0.0) 
            height_top_2 = self.faces.top.get_face_height_after_rotation_and_skew( 0.0,  0.0,  0.0) 
            height_top_3 = self.faces.top.get_face_height_after_rotation_and_skew( 0.0, +0.5,  0.0) 
            height_top_4 = self.faces.top.get_face_height_after_rotation_and_skew( 0.0,  0.0, -0.5) 
            height_top_5 = self.faces.top.get_face_height_after_rotation_and_skew( 0.0,  0.0,  0.0) 
            height_top_6 = self.faces.top.get_face_height_after_rotation_and_skew( 0.0,  0.0, +0.5) 

            width_top_1 = self.faces.top.get_face_length_after_rotation_and_skew( 0.0, -0.5,  0.0) 
            width_top_2 = self.faces.top.get_face_length_after_rotation_and_skew( 0.0,  0.0,  0.0) 
            width_top_3 = self.faces.top.get_face_length_after_rotation_and_skew( 0.0, +0.5,  0.0) 
            width_top_4 = self.faces.top.get_face_length_after_rotation_and_skew( 0.0,  0.0, -0.5) 
            width_top_5 = self.faces.top.get_face_length_after_rotation_and_skew( 0.0,  0.0,  0.0) 
            width_top_6 = self.faces.top.get_face_length_after_rotation_and_skew( 0.0,  0.0, +0.5) 

            _yPos = VIEW_MARGINS.px()
            
            # first row
            _xPos = VIEW_MARGINS.px()
            (_xPos, height2) = self.faces.top.place_face_at(  _svg, _xPos, _yPos,   0, 0.0,  0.0)     
            _xPos += 50    
            (_xPos, height1) = self.faces.top.place_face_at(  _svg, _xPos, _yPos,   0, 0.0, +0.5) 
            _xPos += 50    
            (_xPos, height3) = self.faces.top.place_face_at(  _svg, _xPos, _yPos,   0, 0.0, -0.5)     
            _xPos += 50    
            _yPos = max(height1, height2, height3)                
            _yPos = (height1)                
            
            _yPos += 50

            # new row
            _xPos = VIEW_MARGINS.px()
            (_xPos, height1) = self.faces.top.place_face_at(  _svg, _xPos, _yPos,   0, -0.5,  0.0)     
            _xPos += 50    
            (_xPos, height2) = self.faces.top.place_face_at(  _svg, _xPos, _yPos,   0,  0.0,  0.0)     
            _xPos += 50 
            (_xPos, height3) = self.faces.top.place_face_at(  _svg, _xPos, _yPos,   0, +0.5,  0.0)     
            _yPos = max(height1, height2, height3)    

            _yPos += 50

            # # new row
            _xPos = VIEW_MARGINS.px()
            (_xPos, height1) = self.faces.top.place_face_at(  _svg, _xPos, _yPos,   0, -0.5, -0.5)     
            _xPos += 50    
            (_xPos, height2) = self.faces.top.place_face_at(  _svg, _xPos, _yPos,   0,  0.0,  0.0)     
            _xPos += 50 
            (_xPos, height3) = self.faces.top.place_face_at(  _svg, _xPos, _yPos,   0, +0.5, +0.6)     
            _yPos = max(height1, height2, height3)    

            _yPos += 50
            
            # new row
            _yPos = max(height1, height2)
            _xPos = VIEW_MARGINS.px()
            (_xPos, height1) = self.faces.top.place_face_at(  _svg, _xPos, _yPos,   0, 0.0, -0.5)     
            (_xPos, height2) = self.faces.top.place_face_at(  _svg, _xPos, _yPos,   0, 0.0, +0.5)     
            (_xPos, height3) = self.faces.front.place_face_at(_svg, _xPos, _yPos,   0, 0.0,  0.0)         
            (_xPos, height4) = self.faces.right.place_face_at(_svg, _xPos, _yPos, 270, 0.0,  0.5)  
            _yPos = max(height1, height2, height3, height4)

            return (_xPos, _yPos)

        def optionally_place_legend(_svg: SvgString, _xPos : float, _yPos : float) -> tuple[float, float]:

            if (not self.parms.show_legend):
                # Don't display legend
                return (_xPos, _yPos)

            LEGEND_LENGTH = 400
            LEGEND_HEIGHT = 400
            (legend, height) = self.draw_legend() 
            transform = Transform(_xPos + LEGEND_LENGTH / 2, _yPos, 0)  # All text about center point 
            legend.transform(transform)
            legend.generate_svg_string(_svg)
            extents = legend.get_bounding_box() # Doesn't work. No easy way to get text span without
                                                # access to 'inkex' to calculate text span

            
            return (extents.left + LEGEND_LENGTH,
                     _yPos + height)
                         
        _svg = SvgString("")
        _yPos = VIEW_MARGINS.px()
        match (self.parms.style):

            case LayoutStyle.SEPARATED:  # Diagramatic Layout

                # Find the first missing face so its paired face is "middle" face of drawing

                if not self.faces.top.has_face:      (_xPos, _yPos) = place_diagram(_svg,  _yPos, self.faces.bottom, self.faces.top,   0, 180,  -90) 
                elif not self.faces.bottom.has_face: (_xPos, _yPos) = place_diagram(_svg,  _yPos, self.faces.top, self.faces.bottom, 180,   0,   90)

                elif not self.faces.right.has_face:  (_xPos, _yPos) = place_diagram(_svg,  _yPos, self.faces.left, self.faces.right, 270,  270,   0)
                elif not self.faces.left.has_face:   (_xPos, _yPos) = place_diagram(_svg,  _yPos, self.faces.right, self.faces.left,  90,   90,   0)

                elif not self.faces.back.has_face:   (_xPos, _yPos) = place_diagram(_svg,  _yPos, self.faces.front, self.faces.back,   0,  180,   0)
                elif not self.faces.front.has_face:  (_xPos, _yPos) = place_diagram(_svg,  _yPos, self.faces.back, self.faces.front, 180,    0,   0)

                else: (_xPos, _yPos) = place_diagram(_svg,  _yPos, self.faces.bottom, self.faces.top, 0, 180, -90) 

            case LayoutStyle.NESTED:  # 3 Piece Layout
                # single row contains left, top and front faces in columns 1,2,3. Followed by legend
                (_xPos, _yPos1) = place_left_top_front(_svg, _yPos)
                (_xPos, _yPos2) = optionally_place_legend(_svg, _xPos, _yPos)
                _yPos = max(_yPos1, _yPos2)

            case LayoutStyle.COMPACT:  # Inline(compact) Layout
                # single row contains left, top and front faces in columns 1,2,3, and dividers in columns 4, 5, 6

                (_xPos, _yPos1) = place_left_top_front(_svg, _yPos)
                (_xPos, _yPos2) = place_dividers(_svg, _yPos)
                (_xPos, _yPos3) = optionally_place_legend(_svg, _xPos, _yPos)
                _yPos = max(_yPos1, _yPos2, _yPos3)

            case LayoutStyle.THREE_D:  # Inline(compact) Layout
                # three dimensional view of box with three faces visible
                (_xPos, _yPos1) = place_3D(_svg, _yPos)
                (_xPos, _yPos2) = optionally_place_legend(_svg, 0, _yPos1)
                _yPos = max(_yPos1, _yPos2)

            # case LayoutStyle.DEBUG:  # Inline(compact) Layout
            #     # three dimensional view of box with three faces visible
            #     (_xPos, _yPos1) = place_diagram(_svg, _yPos, self.faces.bottom, self.faces.top, 0, 180, -90)
            #     (_xPos, _yPos2) = place_debug(_svg, _yPos1)
            #     (_xPos, _yPos3) = optionally_place_legend(_svg, 0, _yPos2)
            #     _yPos = max(_yPos1, _yPos2, _yPos3)

            case _:
                raise SoftwareError("Invalid layout style of {self.style}")

        self.extents = Extents()
        self.extents.update(SVG_Point(0, 0))
        self.extents.update(SVG_Point(_xPos, _yPos))
        return _svg.s

    def draw_legend(self) -> Tuple[GroupBlock, float]:
        
        font_size = 14
        cx = 0
        cy:float = font_size / 2
        transform = Transform(0, 0, 0)

        def draw_text(text: str, _cy : float, font_size : float, alignment : str = "middle") -> float:
            angle = 0
            _cy += font_size * 0.5 # Center of line
            text_block = _draw_text_string(text, PathStyles.TEXT, transform, cx, cy, angle, font_size, alignment) 
            legend.append_block(transform, text_block)
            return _cy + font_size * 0.75 # leave 0.25 space below line
            
        def draw_parm(name: str, value: str, font_size : float) -> None:
            nonlocal cy
            save = cy
            temp1 = draw_text(name, cy, font_size, "end") # Left aligned
            temp2 = draw_text(":  " + value, cy, font_size, "start")  # right aligned
            temp = max(temp1, temp2)
            cy = temp

        legend = GroupBlock(PathStyles.TEXT, "Legend")
        if hasattr(self.parms, "description") and len(self.parms.description) > 0:
            title = self.parms.description
        else:
            title = "Legend"
        cy = draw_text(title, 0, 18, "middle")

        draw_parm(f"L x W x H ({self.parms.unit})", f"{self.parms.length} x {self.parms.width} x {self.parms.height}", font_size)
        if (self.parms.unit != "px"):
            draw_parm("L x W x H (px)", f"{int(self.parms.length.px())} x {int(self.parms.width.px())} x {int(self.parms.height.px())}", font_size)
        draw_parm("Dividers [L, W, H]", f"{self.parms.div_front} x {self.parms.div_side} x {self.parms.div_top}", font_size)
        draw_parm("Material thickness", f"{self.parms.thickness}", font_size)
        draw_parm("Kerf", f"{self.parms.kerf}", font_size)
        draw_parm("Tab", f"{self.parms.tab}", font_size)
        if (self.parms.inside):  
            draw_parm("Inside", f"True", font_size)
        if (self.parms.dogbone):  
            draw_parm("Dogbone", f"True", font_size)

        return (legend, cy)
    
    def generate_box(self): 

        try:
            # Setup global variables (converted from original)

            # Set line thickness based on bool flag

            def adjustLineThickness(hairline : bool):
                return
            
            adjustLineThickness(self.parms.hairline)

            X = self.parms.length.px()
            Y = self.parms.width.px()
            H = self.parms.height.px()
            # sys.stderr.write(f"generate_box 1 L x W x H    {str(self.parms.length.px())} x {str(self.parms.width.px())} x {str(self.parms.height.px())}\n")
 
            if (self.parms.inside):  # if inside dimension selected correct values to outside dimension
                X += self.parms.thickness.px() * 2
                Y += self.parms.thickness.px() * 2
                H += self.parms.thickness.px() * 2 

            # sys.stderr.write(f"generate_box 2 L x W x H    {X} x {Y} x {H}\n")
 
            # Determine which faces the box has based on the box type
            hasTop    = self.parms.top
            hasBottom = self.parms.bottom
            hasFront  = self.parms.front
            hasBack   = self.parms.back
            hasLeft   = self.parms.left
            hasRight  = self.parms.right

            has_div_side = self.parms.div_side > 0 # left-right dividers
            has_div_front = self.parms.div_front > 0 # front-back dividers
            has_div_back = self.parms.div_top > 0 # top-bottom dividers   

            #                                ...........................adjoining faces.......................... ..dimensions..
            #                                faceTop,          faceRight,       faceBottom,         faceLeft,     length, width, has_face,  isDivider, numb_of_horiz and vertical dividers

            self.faces.top.setBoxFace(       self.faces.back,  self.faces.right, self.faces.front,  self.faces.left,  X,  Y,     hasTop,     False,  self.parms.div_side, self.parms.div_front)
            self.faces.bottom.setBoxFace(    self.faces.back,  self.faces.left,  self.faces.front,  self.faces.right, X,  Y,     hasBottom,  False,  self.parms.div_side, self.parms.div_front)
            self.faces.div_top.setBoxFace(   self.faces.back,  self.faces.right, self.faces.front,  self.faces.left,  X,  Y,     has_div_back, True,   self.parms.div_side, self.parms.div_front)

            self.faces.front.setBoxFace(     self.faces.top,   self.faces.right, self.faces.bottom, self.faces.left,  X,  H,     hasFront,   False,  self.parms.div_side, self.parms.div_top)
            self.faces.back.setBoxFace(      self.faces.top,   self.faces.left,  self.faces.bottom, self.faces.right, X,  H,     hasBack,    False,  self.parms.div_side, self.parms.div_top)
            self.faces.div_front.setBoxFace( self.faces.top,   self.faces.right, self.faces.bottom, self.faces.left,  X,  H,     has_div_front, True,   self.parms.div_side, self.parms.div_top)

            self.faces.left.setBoxFace(      self.faces.top,   self.faces.front, self.faces.bottom, self.faces.back,  Y,  H,     hasLeft,    False,  self.parms.div_front, self.parms.div_top)
            self.faces.right.setBoxFace(     self.faces.top,   self.faces.back,  self.faces.bottom, self.faces.front, Y,  H,     hasRight,   False,  self.parms.div_front, self.parms.div_top)
            self.faces.div_side.setBoxFace(  self.faces.top,   self.faces.front, self.faces.bottom, self.faces.back,  Y,  H,     has_div_side, True,   self.parms.div_front, self.parms.div_top)

            # Calculate face orientations

            match (self.parms.tabsymmetry):

                case TabSymmetry.XY_SYMMETRIC_BIG:  # x-y symmetric tabs
                
                    self.faces.top.corners.set_corners(           TAB_TAB,   TAB_TAB,   TAB_TAB,   TAB_TAB)
                    self.faces.bottom.corners.set_corners(        TAB_TAB,   TAB_TAB,   TAB_TAB,   TAB_TAB)
                    self.faces.div_top.corners.set_corners(TAB_TAB,   TAB_TAB,   TAB_TAB,   TAB_TAB)
                    
                    self.faces.left.corners.set_corners(          SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)
                    self.faces.right.corners.set_corners(         SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)
                    self.faces.div_side.corners.set_corners(SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)

                    # self.faces.front.corners.set_corners(         TAB_SLOT,  TAB_SLOT,  TAB_SLOT,  TAB_SLOT)
                    # self.faces.back.corners.set_corners(          TAB_SLOT,  TAB_SLOT,  TAB_SLOT,  TAB_SLOT)
                    # self.faces.div_front.corners.set_corners(TAB_SLOT,  TAB_SLOT,  TAB_SLOT,  TAB_SLOT)
   
                    self.faces.front.corners.set_corners(         TAB_SLOT,  TAB_SLOT,  TAB_SLOT,  TAB_SLOT)
                    self.faces.back.corners.set_corners(          TAB_SLOT,  TAB_SLOT,  TAB_SLOT,  TAB_SLOT)
                    self.faces.div_front.corners.set_corners(TAB_SLOT,  TAB_SLOT,  TAB_SLOT,  TAB_SLOT)
                    
                case TabSymmetry.XY_SYMMETRIC_SMALL:  # x-y symmetric tabs
                
                    self.faces.top.corners.set_corners(           SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)
                    self.faces.bottom.corners.set_corners(        SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)
                    self.faces.div_top.corners.set_corners(SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)
                    
                    self.faces.left.corners.set_corners(          TAB_TAB,   SLOT_TAB,  TAB_TAB,   SLOT_TAB)
                    self.faces.right.corners.set_corners(         TAB_TAB,   SLOT_TAB,  TAB_TAB,   SLOT_TAB)
                    self.faces.div_side.corners.set_corners(TAB_TAB,   SLOT_TAB,  TAB_TAB,   SLOT_TAB)

                    self.faces.front.corners.set_corners(         TAB_TAB,   SLOT_TAB,  TAB_TAB,   SLOT_TAB)
                    self.faces.back.corners.set_corners(          TAB_TAB,   SLOT_TAB,  TAB_TAB,   SLOT_TAB)
                    self.faces.div_front.corners.set_corners(TAB_TAB,   SLOT_TAB,  TAB_TAB,   SLOT_TAB)
                    
                case TabSymmetry.ROTATE_SYMMETRIC:  # waffle-block style rotationally symmetric tabs
                    
                    self.faces.top.corners.set_corners(           TAB_TAB,   SLOT_SLOT, TAB_TAB,   SLOT_SLOT)
                    self.faces.bottom.corners.set_corners(        TAB_TAB,   SLOT_SLOT, TAB_TAB,   SLOT_SLOT)
                    self.faces.div_top.corners.set_corners(TAB_TAB,   SLOT_SLOT, TAB_TAB,   SLOT_SLOT)

                    self.faces.left.corners.set_corners(          SLOT_SLOT, TAB_TAB,   SLOT_SLOT, TAB_TAB)
                    self.faces.right.corners.set_corners(         SLOT_SLOT, TAB_TAB,   SLOT_SLOT, TAB_TAB)
                    self.faces.div_side.corners.set_corners(SLOT_SLOT, TAB_TAB,   SLOT_SLOT, TAB_TAB)

                    self.faces.front.corners.set_corners(         TAB_SLOT,  SLOT_TAB,  TAB_SLOT,  SLOT_TAB)
                    self.faces.back.corners.set_corners(          TAB_SLOT,  SLOT_TAB,  TAB_SLOT,  SLOT_TAB)
                    self.faces.div_front.corners.set_corners(TAB_SLOT,  SLOT_TAB,  TAB_SLOT,  SLOT_TAB)

                case _:
                    raise SoftwareError(f"Invalid tabsymmetry value ({self.parms.tabsymmetry})")

            self.check_corners()

            s = self.place_box()
           
            return s

        except Exception as e:
            e = f"Error: Error in generate_SVG_SnippetForBox: {e}"
            print(e)
            raise

        return

    def generate_file_svg(self, write_file : bool) -> str:
        """
        Generate SVG file content for tabbed box. Includes SVG for header

        Returns a str of SVG commands
        """

        def generate_svg_header(_svg : SvgString, width: float | int, height: float | int) -> None:

            _svg.s += f'<?xml version="1.0" encoding="UTF-8" standalone="no"?>'
            # svg_content = f'<?xml version="1.0" encoding="cp1252" standalone="no"?>'
            _svg.s += DEFAULT_DOC_TYPE
            svg_start(_svg, width, height)
            title(_svg, "Box Maker SVG Output")
            return

        box_svg = self.generate_SVG_SnippetForBox()
        # try:
        #     check_validity_of_SVG_string(box_svg, False)
        # except Exception as e:
        #     print(f"❌ Generate valid SVG failed: {e}")

        margin = DOCUMENT_MARGINS.px()
        length  = self.extents.length()
        height = self.extents.width()

        # can't generate the header until we have calculated the box
        # so that extent of drawing is none
        _svg = SvgString("")
        generate_svg_header(_svg, length, height)
        rect(_svg, 0, 0, length, height, fill="white")  # for debugging, fill the window with 'white'

        try:
            if (box_svg is not None) and (len(box_svg) > 0):
                group_start(_svg, "box_parts", None)
                _svg.s += box_svg
                group_end(_svg, "box_parts")

            else:
                # No SVG generated. This is error
                pass

        except Exception as e:
            print(f"❌ Generate valid SVG failed: {e}")
        
        svg_end(_svg)

        check_validity_of_SVG_string(_svg.s, True)

        # Write to file
        if (write_file and isinstance(self.parms.output, str) and (len(self.parms.output) > 0)):
            with open(self.parms.output, "w") as f:
                f.write(_svg.s)

        return _svg.s


    
def createTabbedBoxFrom_CLI_List(cli : list[str], expectParameterRrror : bool) -> str:
    # CLI mode. Inkscape is not available/running

    def getShortFilename(longName : str) -> str:
        """Strip directories from filename"""
        split = longName.split('/')
        return split[-1]
    
    def printExceptionError(args: Any, exceptionType : str, e : str):
        if (args is None):
            printError(f"    ❌ Unexpected :: {exceptionType} Error: {e}  :: ")
        else:
            printError(f"    ❌ {getShortFilename(args.output)} :: {exceptionType} Error: {e}  :: {args.description}")
        return    
    
    def handleParameterError(args: Any, exceptionType : str, e : str, tip : str = ""):
        raise ParameterError(e) from None

    core = None
    args = None
           
    try: 
        parser = argparse.ArgumentParser()
        args = add_parser_arguments_CLI(parser, cli)
        if args is None:
            sys.exit(0)

        core = getBoxMakerCore(args)

        # Generate SVG string
        return core.generate_file_svg(True)
    
    except DimensionError as e:
        handleParameterError(args, 'Dimension', str(e))

    except TabSizeError as e:
        handleParameterError(args, 'Tab', str(e.args), "Use tab values between material thickness and dimension")

    except MaterialError as e:
        handleParameterError(args, 'Material', str(e.args), "Material thickness should be much smaller than box dimensions")
    
    except ConversionError as e:
        handleParameterError(args, 'Conversion', str(e.args), "UUnit value only partially entered")

    # except ValueError as e:
    #     printExceptionError(args, 'Value', str(e.args)
    #     sys.exit(1)
        
    except AssertionError as e:
        printExceptionError(args, 'Assertion', str(e.args))
        sys.exit(1)

    except SoftwareError as e:
        printExceptionError(args, 'Software', str(e.args))
        sys.exit(1)

    except Exception as e:
        printExceptionError(args, 'Exception', str(e.args))
        sys.exit(1)

    sys.exit(1)



class Element():

    def __init__(self):
        self.layer_lower = GroupBlock(PathStyles.NULL, "Lower Layer")
        self.layer_drawing = GroupBlock(PathStyles.NULL, "Drawing Layer")
        self.layer_top = GroupBlock(PathStyles.NULL, "Top Layer")

        self.edge_points = PolygonBlock(PathStyles.EDGE_LINES)

        self.initialize_position_to_origin()
        return

    def initialize_position_to_origin(self):
        self._xPos = 0
        self._yPos = 0

    def transform(self, x : float, y : float, angle : float):  
        _transform = Transform(x, y, angle) 
        self.edge_points.transform(_transform)      # Do the points that draw a face
        self.layer_lower.transform(_transform) # Do the points that outline a rectangular face
        self.layer_top.transform(_transform)
        return
  
    def skew(self, shx : float, shy : float):  
        self.edge_points.skew(shx, shy) 
        self.layer_lower.skew(shx, shy) 
        self.layer_top.skew(shx, shy)
        return
             
    def get_bounding_box(self) -> Extents:
        """Returns the bounding box for the block as class 'Extent' or [left, top, right, bottom]"""
        extents = Extents()
        for index in range(0, 3):
            match index:
                case 0: sub_block = self.edge_points
                case 1: sub_block = self.layer_lower
                case 2: sub_block = self.layer_top
                case _: assert False, "Logic error"
 
            if sub_block.has_content():
                sub_extents = sub_block.get_bounding_box()
                merge_sub_extent(extents, sub_extents)
        return extents

class FaceElement:
    """
    Class for holding the SVG element for a single that contain a list of points

    This includes the <path>, <polygon> and <polygon element

    :var d: Description
    :vartype d: Any
    """
           
    def __init__(self, theCore):
        super().__init__()
        self.code = Element()
        self.theCore = theCore
        return            
  
    def _draw_face_edge_name(self, text : str, transform : Transform, side_length : float, angle : float, material_thickness : float):
        """Draws the name of the adjoining face just below the face edge"""

        cx = side_length / 2
        font_size = 14
        cy = 10 + material_thickness + font_size / 2 # position below the face edge slots
        text_block = _draw_text_string(text,  PathStyles.TEXT, transform , cx, cy, angle, font_size) 
        self.code.layer_top.append_block(transform, text_block)
        return
        
    def _draw_face_name(self, text : str, style: PathStyles, transform : Transform, cx : float, cy : float, angle : float):
        """Draws the face name in the center of the face"""

        text_block = _draw_text_string(text, style, transform, cx, cy, angle, 30) 
        self.code.layer_top.append_block(transform, text_block)
        return
        
    def draw_filled_face_rect_outline(self, side_length : float, side_height : float) -> None:
        """draw rectangular outline of face"""

        half_kerf = self.theCore.parms.kerf.px() / 2 
        points = (
                    SVG_Point(0.0 - half_kerf,               0.0 - half_kerf),
                    SVG_Point(0.0 + side_length + half_kerf, 0.0 - half_kerf),
                    SVG_Point(0.0 + side_length + half_kerf, 0.0 + side_height + half_kerf),
                    SVG_Point(0.0 - half_kerf,               0.0 + side_height + half_kerf),
                    SVG_Point(0.0 - half_kerf,               0.0 - half_kerf),
        )
        transform = Transform(0, 0, 0)
        face_rect_points = PolygonBlock(PathStyles.OUTLINE)
        for i, point in enumerate(points):
            face_rect_points.transform_and_append_SVG_Point(transform, point)
        self.code.layer_lower.append_block(transform, face_rect_points)
        return 

    def draw_face_one_edge(self, transform: Transform, face_name : str, adjacent_face : BoxMakerCore.BoxFace, horiz : bool, is_divider : bool, 
                           side_length : float, side_width : float, numb_of_dividers : int, 
                           left_corner : Corner, right_corner : Corner, next_corner : Corner):

        class NodeType(IntEnum):
            TAB_STRT = 0
            TAB_END = 1
            DIVIDER_START = 2
            DIVIDER_END = 3
            START = 4
            END = 5
            DOGBONE = 6

        def get_node_type_str(node_type : NodeType):
            match  node_type:
                case NodeType.TAB_STRT:      return "TbStrt"
                case NodeType.TAB_END:       return "TbEnd "
                case NodeType.DIVIDER_START: return "DvStrt"
                case NodeType.DIVIDER_END:   return "DvEnd "
                case NodeType.START:         return "STRT  "
                case NodeType.END:           return "END   "
                case NodeType.DOGBONE:       return "DogBn "
                case _:                      return "BAD   "
    
        class EdgeItem():
            def __init__(self, position : float, node_type : NodeType):
                self.node_type = node_type
                self.position = position

        def add_point(node_type : NodeType, pt : SVG_Point):

            last_pts.append(pt.copy())

            if (pt.x < - half_kerf) or (pt.x > side_length + half_kerf):
                print("s/w error adding last point")
            elif (pt.y < - half_kerf):
                print("s/w error adding last point")
            self.code.edge_points.transform_and_append_SVG_Point(transform, pt)

        def add_node(position : float, node_type : NodeType):
            if (position < - half_kerf) or (position > side_length + half_kerf):
                raise SoftwareError("Invalid x-position value for 'add_node'")
            if HAS_DEBUG_MESSAGES:
                print(f"Add node: {len(nodes)} {get_node_type_str(node_type)} at {formatNumeric(position)}")
            nodes.append(EdgeItem(position, node_type))

        def add_edge_nodes_for_dividers():
            # add nodes for divider slots first so that they come first in sort order
            # when a TAB_END or TAB node starts at the same 'x' position

            if is_divider:
                has_divider_edge_slots = False
            elif (numb_of_dividers == 0):
                has_divider_edge_slots = False
            elif (left_corner.vert == CornerType.TAB):   # corner is not slotted. No slots are required!!
                has_divider_edge_slots = False
            else:
                has_divider_edge_slots = True
            
            if (has_divider_edge_slots):
                divider_width = (side_length - 2 * material_thickness) / (numb_of_dividers + 1)

                for index in range(0, numb_of_dividers):
                    end_x = material_thickness + (divider_width * (index + 1))
                    div_start = end_x - material_thickness / 2 + half_kerf
                    div_end =   end_x + material_thickness / 2 - half_kerf
                    add_node(div_start, NodeType.DIVIDER_START)
                    add_node(div_end, NodeType.DIVIDER_END)

                assert math.isclose(side_length, (material_thickness * 2) + (divider_width * (numb_of_dividers + 1)), rel_tol = 1e-5),\
                   f"S/W error. Bad divider calculation {side_length} is not {(material_thickness * 2) + (divider_width * (numb_of_dividers + 1))}"

        def add_nodes_for_tabs_and_gaps(_tab : bool):
            
            for index in range(0, divisions):
                # if (index == divisions - 1):
                #     end_x = end_pt.x
                # else:
                #     end_x = material_thickness + (index * gap_width)
                end_x = material_thickness + (index * gap_width)
                if _tab:
                    add_node(end_x - half_kerf, NodeType.TAB_STRT)
                else:
                    add_node(end_x + half_kerf, NodeType.TAB_END)
                _tab = not _tab

        other_name = adjacent_face.name
        if HAS_DEBUG_MESSAGES:
            print(f"\nFace::{face_name} Edge::{other_name}: {"Horiz" if horiz else "Vert"}  {formatNumeric(side_length)}, {formatNumeric(side_width)}, {left_corner.get_corner_string()} {right_corner.get_corner_string()} {next_corner.get_corner_string()}")
        
        # calculate starting positions and spacing for TAB_STRT and TAB_END

        [start_pt, end_pt, gap_width, divisions,
          dummy, half_kerf] = self.theCore.calculate_gap_tab_sizes(horiz, side_length, adjacent_face.has_face, left_corner, right_corner)
              
        # calculate the depth of corner cutouts for dividers
        has_adjacent_face = True # Always true for dividers????
        [dummy, dummy, slot_depth, slot_cnt,
          material_thickness, dummy] = self.theCore.calculate_gap_tab_sizes(not horiz, side_width, has_adjacent_face, right_corner, next_corner)
        divider_depth = material_thickness + slot_depth
        
        #end_pt.x -= half_kerf
        
        # print(f"Face edge::{face_name}::{other_name}: {"Horiz" if horiz else "Vert"}  width {side_width}, {slot_cnt}, {formatNumeric(slot_depth)} :::length {formatNumeric(side_length)}, {divisions}, {formatNumeric(gap_width)}")
        pt = start_pt.copy()
        nodes: List[EdgeItem] = []
        last_pts: List[SVG_Point] = []
        save_divider_return = 0

        # build list of line segments nodes

        # add the first point - i.e. start of edge
        add_node(start_pt.x, NodeType.START)

        add_edge_nodes_for_dividers()            # must precede tab-gap list for sort order
        if not adjacent_face.has_face:
            _tab = True
        elif (horiz):
            _tab = left_corner.horiz == CornerType.TAB
        else:   
            _tab = left_corner.vert == CornerType.TAB
        add_nodes_for_tabs_and_gaps(_tab)

        add_node(end_pt.x, NodeType.END)            
        # sort the nodes by x-position
        
        def sort_key(item : EdgeItem) -> float: 
            return item.position
        
        old = nodes.copy()
        nodes = sorted(old, key = sort_key)
        
        # process each node with a single vertical and horizontal line based
        last_pos = SVG_Point(0, 0)
        pt = start_pt
        divider_active = False

        last_y = start_pt.y
        for index, this_node in enumerate(nodes):
            
            match (this_node.node_type):
                case NodeType.START:
                    pt = start_pt
                    add_point(this_node.node_type, pt)
                    if HAS_DEBUG_MESSAGES and True:
                        print(f'{index:2} Node Start:  {"TAB_STRT" if (pt.y == - half_kerf) else "TAB_END"}  {formatNumeric(pt.x)} ({formatNumeric(last_pos.x - pt.x)}) ({formatNumeric(last_pos.y - pt.y)})')
                
                case NodeType.END:
                    #  assert((pt.x == end_pt.x) and (pt.y == end_pt.y)), "S/W error"
                    
                    if HAS_DEBUG_MESSAGES and True:
                        print(f'{index:2} Node   End:  {"TAB_STRT" if (pt.y == - half_kerf) else "TAB_END"}  {formatNumeric(pt.x)} ({formatNumeric(last_pos.x - pt.x)}) ({formatNumeric(last_pos.y - pt.y)})')
                    pt = end_pt
                    # pt.x += half_kerf
                    add_point(this_node.node_type, pt)

                    break  # exit the for loop
                
                case NodeType.TAB_STRT | NodeType.TAB_END | NodeType.DIVIDER_START | NodeType.DIVIDER_END:
                    
                    # Calculate vertical line point for this node based on the node type and whether a divider is active

                    n_type = get_node_type_str(this_node.node_type)
                    no_vert_line = False
                    match (this_node.node_type):
                        case NodeType.TAB_STRT:
                            if divider_active:
                                save_divider_return = (0.0 - half_kerf)
                                if HAS_DEBUG_MESSAGES:
                                    print(f'Node {index:2}: {n_type}  {formatNumeric(pt.x)}           Save return {formatNumeric(save_divider_return)})')
                                no_vert_line = True
                            else:
                                pt.y = (0.0 - half_kerf)
                                    
                        case NodeType.TAB_END:        
                            if divider_active:
                                save_divider_return = (0.0 - half_kerf) + material_thickness 
                                if HAS_DEBUG_MESSAGES:
                                    print(f'Node {index:2}: {n_type}  {formatNumeric(pt.x)}           Save return {formatNumeric(save_divider_return)})')
                                no_vert_line = True
                            else:
                                pt.y = (0.0 - half_kerf) + material_thickness 

                        case NodeType.DIVIDER_START:
                            save_divider_return = pt.y              
                            pt.y = (0.0 - half_kerf) + divider_depth
                            assert not divider_active, "S/W error"
                            if HAS_DEBUG_MESSAGES:
                                print(f'Node {index:2}: {n_type}  {formatNumeric(pt.x)}            Save return {formatNumeric(save_divider_return)})')
                            divider_active = True

                        case NodeType.DIVIDER_END:
                            pt.y = save_divider_return
                            divider_active = False
                            if HAS_DEBUG_MESSAGES:
                                print(f'Node {index:5}: {n_type}  {formatNumeric(pt.x)} Restore     {formatNumeric(save_divider_return)})')
                            
                        case _:                     
                            assert False, "S/W error"
                    

                    def add_point_with_optional_dogbone():

                        if self.theCore.parms.dogbone:
                            # optional dogbone and vert line to the horiz position for this node
                            if (pt.y < last_y):
                                add_point(NodeType.DOGBONE, SVG_Point(pt.x, last_y + half_kerf))  # add vertical line
                                add_point(this_node.node_type, pt) # back to original point
                                    
                            elif (pt.y > last_y):
                                add_point(this_node.node_type, pt)  # add vertical line
                                add_point(NodeType.DOGBONE, SVG_Point(pt.x, pt.y + half_kerf)) # add right bottom dogbone
                                add_point(this_node.node_type, pt) # back to original point
                        else:
                            add_point(this_node.node_type, pt)  # add vertical line
                                                        
                        return
                    
                    if HAS_DEBUG_MESSAGES and False:
                        n_type = get_node_type_str(this_node.node_type)
                        print(f'Node {index:5}: {n_type}  {formatNumeric(pt.x)} ({formatNumeric(pt.x - last_pos.x)}, {formatNumeric(pt.y - last_pos.y)}) Div-ret: {formatNumeric(save_divider_return)}')   

                    #if (pt.y != last_y):
                    if (not no_vert_line):
                        add_point_with_optional_dogbone()

                    if (this_node.node_type == NodeType.END):
                        pt = end_pt
                    else:
                        next_node = nodes[index + 1]
                        #end_x = next_node.position
                        pt.x = next_node.position
                    # match (this_node.node_type):
                    #     case NodeType.TAB_END | NodeType.DIVIDER_END:    pt.x  = end_x + half_kerf     
                    #     case NodeType.TAB_STRT | NodeType.DIVIDER_START: pt.x  = end_x - half_kerf                    
                    #     case NodeType.START:                             assert False, 's/w error'                     
                    #     case NodeType.END:                               pt.x  = end_x + half_kerf

                    add_point(this_node.node_type, pt) # add horiz line
                    last_y = pt.y
        pass
        return

