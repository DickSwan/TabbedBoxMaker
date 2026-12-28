"""
Core BoxMakerEffect functionality - refactored for testability
"""
from __future__ import annotations
# other imports or code come afterwards
# from email import parser
import copy
from pickle import NONE
from typing import Final, List, Any, Tuple
from dataclasses import dataclass
import copy

#! /usr/bin/env python -t

#from doctest import debug
import math
import os
import sys
import argparse
from enum import IntEnum
from ssl import HAS_ALPN
import gettext

from boxmaker_parms import (
    box_parms, get_thickness, get_half_kerf
    )

from boxmaker_parms import (
    box_parms, calculate_material_thickness
    )

#from idlelib.autocomplete import TAB
#from lxml.html.builder import SLOT
from numpy.f2py.f2py2e import show
_ = lambda x: x  # Simple fallback for translation
_ = gettext.gettext

import shlex

global stroke_width
from boxmaker_constants import (
    MIN_KERF_WIDTH_CNC, 
    DEFAULT_DOC_TYPE, DEFAULT_KERF, DEFAULT_TAB_WIDTH, DEFAULT_LENGTH, DEFAULT_HEIGHT, 
    MIN_DIMENSION,
    DEFAULT_WIDTH, DEFAULT_THICKNESS, MAX_DIMENSION,
    DEFAULT_SPACE_BETWEEN_PARTS, DOCUMENT_MARGINS, MIN_THICKNESS, MAX_THICKNESS, MIN_TAB_WIDTH,
    VIEW_MARGINS, 
    RECOMMENDED_MAX_TAB_TO_THICKNESS_RATIO,
    MIN_TAB_TO_THICKNESS_RATIO ,MAX_TAB_TO_THICKNESS_RATIO, RECOMMENDED_MIN_TAB_TO_THICKNESS_RATIO,
    HAS_DEBUG_MESSAGES, MIN_KERF_WIDTH_LASER,
    SideShape, StrokeWidth, TopShape, PathStyles, LayoutStyle, DividerKeys,
    UUnitParm, to_Uunit_Value, get_UUnitParm_from_string, get_UUnitParm_from_UUnitParm, 
    HAS_DEBUG_MESSAGES, get_styles_SVG, to_Uunit_Value, VIEW_MARGINS
)

from boxmaker_exceptions import (
    DimensionError, MaterialError, TabSizeError, SoftwareError, ParameterError, ConversionError,
    printWarning, printError, SoftwareError
)

from SVG_Drawing_Utilities import (
    formatNumeric, rect, group_start, group_end, title, svg_start, svg_end, merge_sub_extent,
    _draw_text_string, SVG_Point, SVG_Point_List, SvgString, PolygonBlock, GroupBlock, Transform, Extents, skew_point, transform_null,
    formatNumeric, Transform, Extents, merge_sub_extent)

def splitCommmandStr(command_str : str) :
    """Split the string safely into a list""" 
    assert (isinstance(command_str, str | None)) , "Bad command string"     
    command_list = shlex.split(command_str)
    return command_list

from typing import Tuple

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
    
    try:
        assert ('<path' in svg_string) or ('<polygon' in svg_string),    "SVG missing <path> element"
        if (needs_group):
            assert ('<g' in svg_string) and ('</g' in svg_string),       "SVG missing <group> element"
            assert ('<svg' in svg_string) and ('</svg>' in svg_string),  "SVG missing <svg> element"
                   
    except AssertionError as e:
        print(f"❌ Error: {e}")
        raise AssertionError(e)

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
            case CornerType.TAB:  return "TAB"
            case CornerType.SLOT: return "SLOT"
            case _:               return "UNKN" 

    def invert(self) -> CornerType:
        match  self:
            case CornerType.TAB:     return CornerType.SLOT
            case CornerType.SLOT:    return CornerType.TAB 
            case CornerType.UNKNOWN: return CornerType.UNKNOWN 
            case _:                  return CornerType.UNKNOWN 

@dataclass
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
        match self.vert:
            case CornerType.TAB:
                match self.horiz:
                    case CornerType.TAB:     return "TAB_TAB"
                    case CornerType.SLOT:    return "TAB_SLOT"
                    case CornerType.UNKNOWN: return "TAB_UNK"
                    
            case CornerType.SLOT:
                match self.horiz:
                    case CornerType.TAB:     return "SLOT_TAB"
                    case CornerType.SLOT:    return "SLOT_SLOT"
                    case CornerType.UNKNOWN: return "SLOT_UNK"
                    
            case CornerType.UNKNOWN:
                match self.horiz:
                    case CornerType.TAB:     return "UNK_TAB"
                    case CornerType.SLOT:    return "UNK_SLOT"
                    case CornerType.UNKNOWN: return "UNK_UNK"

        assert False, "S/W Error. Invalid corner type" 

@dataclass
class Corners():
    def __init__(self, top_left : Corner, top_right : Corner, bottom_right : Corner, bottom_left : Corner):
        self.top_left     = copy.deepcopy(top_left)
        self.top_right    = copy.deepcopy(top_right)
        self.bottom_right = copy.deepcopy(bottom_right)
        self.bottom_left  = copy.deepcopy(bottom_left)
        return

    def set_corners(self, top_left : Corner, top_right : Corner, bottom_right : Corner, bottom_left : Corner):
        self.top_left     = copy.deepcopy(top_left)
        self.top_right    = copy.deepcopy(top_right)
        self.bottom_right = copy.deepcopy(bottom_right)
        self.bottom_left  = copy.deepcopy(bottom_left)
        return

    
    # def set_vertical_tabs(self, corners : HalfCorners) -> None:
    #     self.top_left.vert     = corners.top_left
    #     self.top_right.vert    = corners.top_right
    #     self.bottom_right.vert = corners.bottom_right
    #     self.bottom_left.vert  = corners.bottom_left
    #     return

@dataclass
class HalfCorners():
    def __init__(self, top_left : CornerType, top_right : CornerType, bottom_right : CornerType, bottom_left : CornerType):
        self.top_left     = top_left
        self.top_right    = top_right
        self.bottom_right = bottom_right
        self.bottom_left  = bottom_left
        return

TAB_TAB   = Corner(CornerType.TAB,  CornerType.TAB)
TAB_SLOT  = Corner(CornerType.TAB,  CornerType.SLOT)
SLOT_SLOT = Corner(CornerType.SLOT, CornerType.SLOT)
SLOT_TAB  = Corner(CornerType.SLOT, CornerType.TAB)
UNK_UNK   = Corner(CornerType.UNKNOWN, CornerType.UNKNOWN)

def normalize_parameters(parms):
    """convert symbolic names to numeric values"""

    match str(parms.keydiv).lower():
        case 'none'  | '0':  parms.keydiv = DividerKeys.NONE
        case 'all'   | '1':  parms.keydiv = DividerKeys.ALL
        case 'walls' | '2':  parms.keydiv = DividerKeys.WALLS
        case 'floor' | '3':  parms.keydiv = DividerKeys.FLOOR   
        case _:  assert False, f"Invalid 'keydiv' parm of {parms.keydiv}"

    match str(parms.style).lower():
        case  'diagram'  | '0':  parms.style = LayoutStyle.DIAGRAM
        case  'linear'   | '1':  parms.style = LayoutStyle.LINEAR
        case  '3D' | '3d'| '2':  parms.style = LayoutStyle.THREE_D
        case _: assert False, f"Invalid 'style' parm of '{parms.style}'"    

    match str(parms.top_shape).lower():
        case  'big'   | '0':  parms.top_shape = TopShape.TOP_BIG
        case  'small' | '1':  parms.top_shape = TopShape.TOP_SMALL
        case  'both'  | '2':  parms.top_shape = TopShape.TOP_BOTH
        case _: assert False, f"Invalid 'top_shape' parm of {parms.top_shape}"    

    match str(parms.side_shape).lower():
        case  'symmetric'       | 'symmetric_odd'  | '0':  parms.side_shape = SideShape.SIDE_SYMMETRIC_ODD
        case  'asymmetric'      | 'asymmetric_odd' | '1':  parms.side_shape = SideShape.SIDE_ASYMMETRIC_ODD
        case  'symmetric_even'  | '2':                     parms.side_shape = SideShape.SIDE_SYMMETRIC_EVEN
        case  'asymmetric_even' | '3':                     parms.side_shape = SideShape.SIDE_ASYMMETRIC_EVEN
        case _: assert False, f"Invalid 'side_shape' parm of {parms.side_shape}"    
  
    match str(parms.stroke_width).lower():
        case  'narrow'  | '0':      parms.stroke_width = "0"
        case  'normal'  | '1':      parms.stroke_width = "1"
        case  'wide'    | '2':      parms.stroke_width = "2"
        case  'extra_wide'  | '3':  parms.stroke_width = "3"
        case _: assert False, f"Invalid 'stroke_width' parm of {parms.stroke_width}"    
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
    
    def add_measurement_param_with_units(name : str, default_value : UUnitParm | float | int, help_text : str):
        add_measurement_param(name, default_value, help_text)
        # add_arg((name + "_units"), type = str, default = "px", help = help_text)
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
        add_measurement_param("tab",          DEFAULT_TAB_WIDTH,   "Tab and slot width")
        
        add_measurement_param_with_units("thickness",    DEFAULT_THICKNESS,   "Material thickness")
        add_measurement_param_with_units("kerf",         DEFAULT_KERF,        "Kerf width")

        add_arg("fixedSizeTabs",  action='store_true',  help="Fixed or Proportional Tabs")

        add_arg("inside",         action='store_true',  help="Dimensions are for inside box")
        add_arg("stroke_width",   type = int, default = StrokeWidth.STROKE_NORMAL, help="Display Line Width")
        add_arg("font_size",      type = int, default = 14, help = "Font Size")

        add_measurement_param_with_units("spacing",      DEFAULT_SPACE_BETWEEN_PARTS, "Space Between Parts")
        add_measurement_param_with_units("dimpleheight", 0,                   "Dimple Height")
        add_measurement_param_with_units("dimplelength", 0,                   "Dimple Width")

        add_arg("top_shape",        type = str, choices =\
                [
                    'big',
                    'small',
                    'both', 
                                
                    str(TopShape.TOP_BIG), 
                    str(TopShape.TOP_SMALL), 
                    str(TopShape.TOP_BOTH)
                ], 
                default=str(TopShape.TOP_BOTH),
                help="Shape of top face corners (big, small or both)")
        add_arg("side_shape",        type = str, choices = [
                    'symmetric',   'symmetric_odd',   'symmetric_even', 
                    'asymmetric',  'asymmetric_odd',  'asymmetric_even', 
                                
                    str(SideShape.SIDE_SYMMETRIC_ODD),  str(SideShape.SIDE_SYMMETRIC_EVEN),                                 
                    str(SideShape.SIDE_ASYMMETRIC_ODD), str(SideShape.SIDE_ASYMMETRIC_EVEN)], 
                default=str(SideShape.SIDE_SYMMETRIC_ODD),
                help="Shape of box sides faces (Symmetric or Anti-Symmetric)")
        
        add_arg("style",        type = str, choices = [
                    'diagram', 
                    'linear', 
                    '3D',
                                
                    str(LayoutStyle.DIAGRAM), 
                    str(LayoutStyle.LINEAR), 
                    str(LayoutStyle.THREE_D)], 
            default=str(LayoutStyle.DIAGRAM), 
            help="Layout style of box faces")
        
        add_arg("keydiv",  type = str, choices = [
                    'none', 
                    'all', 
                    'walls', 
                    'floor',

                    str(DividerKeys.NONE),
                    str(DividerKeys.ALL),
                    str(DividerKeys.WALLS), 
                    str(DividerKeys.FLOOR)], 
            default = str(DividerKeys.ALL), 
            help = "Key dividers into faces")
    
        add_arg("div_front",      type = int, default = 0, help = "Divider Count (left-right plane)")
        add_arg("div_side",       type = int, default = 0, help = "Divider Count (front-back plane)")
        add_arg("div_top",        type = int, default = 0, help = "Divider Count (top-bottom plane)")

        # Flags for which faces are visible. Parms are '--front' or '__no-front'
        add_arg("front_visible",  action=argparse.BooleanOptionalAction,  default = True,  help="Visible Face (front)")
        add_arg("back_visible",   action=argparse.BooleanOptionalAction,  default = True,  help="Visible Face (back)")
        add_arg("left_visible",   action=argparse.BooleanOptionalAction,  default = True,  help="Visible Face (left)")
        add_arg("right_visible",  action=argparse.BooleanOptionalAction,  default = True,  help="Visible Face (right)")
        add_arg("top_visible",    action=argparse.BooleanOptionalAction,  default = False, help="Visible Face (top)")
        add_arg("bottom_visible", action=argparse.BooleanOptionalAction,  default = True,  help="Visible Face (bottom)")
        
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
            debug_face_names = True,
            debug_edge_names = True,

            show_kerf = False,
            show_legend = True,
            show_shape_outline = False,
            stroke_width = 3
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

    def convert_to_universal_units_for_CLI(parms):
        """
        convert original length parameters to numeric values of pixels
        """
        try:
            unit = parms.unit
            parms.length       = get_UUnitParm_from_string(parms.length,       unit)
            parms.width        = get_UUnitParm_from_string(parms.width,        unit)
            parms.height       = get_UUnitParm_from_string(parms.height,       unit)
            parms.tab          = get_UUnitParm_from_string(parms.tab,          unit)
                        
            parms.thickness    = get_UUnitParm_from_string(parms.thickness,    unit)
            parms.kerf         = get_UUnitParm_from_string(parms.kerf,         unit)
            parms.spacing      = get_UUnitParm_from_string(parms.spacing,      unit)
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
        # 2) inx has checkbox for 'dogbone'
        # 
        #   CLI has two parameters '--CNC' and '--laser' to set the flag

        if hasattr(parms, "laser") and parms.laser:
            parms.dogbone = False
        elif hasattr(parms, "CNC") and parms.CNC:
            parms.dogbone = True
        else:
            parms.dogbone = False # default if neither specified
        return

    # global get_thickness()
    # global get_half_kerf()

    normalize_special_CLI_parameters(args)
    normalize_parameters(args)
    convert_to_universal_units_for_CLI(args) 

    #print (f"Thickness before: {get_thickness()};    Half_kerf: {get_half_kerf()}")
    calculate_material_thickness(args)
    box_parms.set_parms(args)
    #print (f"Thickness after: {get_thickness()};    Half_kerf: {get_half_kerf()}\n")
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
        e = f"Tab width '{parms.tab}' must be at least '{str(MIN_TAB_WIDTH)}'"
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


class DrawingElement():

    def __init__(self):
        self.layer_drawing = GroupBlock(PathStyles.NULL, "Drawing Layer")
            # 1. Face outline (filled)
            # 2. Divider holes
            # 3. Text names
            # box face outline
                # shape (filled)
                # kerf width
                # cut line
        self.layer_top = GroupBlock(PathStyles.NULL, "Top Layer")

        self.outline_points = PolygonBlock(PathStyles.OUTLINE, "Outline Points")
        
        self.initialize_position_to_origin()
        return

    def initialize_position_to_origin(self):
        self._xPos = 0
        self._yPos = 0

    def transform(self, x : float, y : float, angle : float):  
        _transform = Transform(x, y, angle) 
        self.outline_points.transform(_transform)   # Do the list of SVG_Points that draw a face
        self.layer_drawing.transform(_transform)
        self.layer_top.transform(_transform)
        return
  
    def skew(self, shx : float, shy : float):  
        self.outline_points.skew(shx, shy) 
        self.layer_top.skew(shx, shy)
        return
             
    def get_bounding_box(self) -> Extents:
        """Returns the bounding box for the block as class 'Extent' or [left, top, right, bottom]"""
        extents = Extents()
        for index in range(0, 2):
            match index:
                case 0: sub_block = self.outline_points
                case 1: sub_block = self.layer_top
                case _: assert False, "Logic error"
 
            if sub_block.has_content():
                sub_extents = sub_block.get_bounding_box()
                merge_sub_extent(extents, sub_extents)
        return extents

class FaceCode():
    """
    Class for holding the SVG element for a single that contain a list of points

    This includes the <path>, <polygon> and <polygon element
    """
           
    def __init__(self):
        super().__init__()
        self.code = DrawingElement()
        return            
  
    def _draw_face_edge_name(self, text : str, transform : Transform, side_length : float, angle : float):
        """Draws the name of the adjoining face just below the face edge"""

        cx = side_length / 2
        cy = 10 + get_thickness() + the_core.parms.font_size / 2 # position below the face edge slots #### pyright: ignore[reportOptionalMemberAccess]
        text_block = _draw_text_string(text,  PathStyles.TEXT, transform, cx, cy, angle, the_core.parms.font_size)#### pyright: ignore[reportOptionalMemberAccess] 
        self.code.layer_top.append_block(transform, text_block)
        return
        
    def _draw_face_name(self, text : str, cx : float, cy : float, angle : float):
        """Draws the face name in the center of the face"""

        text_block = _draw_text_string(text, PathStyles.TEXT, transform_null, cx, cy, angle, the_core.parms.font_size * 2)#### pyright: ignore[reportOptionalMemberAccess] 
        self.code.layer_top.append_block(transform_null, text_block)
        return
        
    def draw_filled_face_rect_outline(self, side_length : float, side_height : float, style : PathStyles) -> None:
        """draw rectangular outline of face"""
 
        # global get_half_kerf()
        INCLUDE_KERF = False
        if INCLUDE_KERF:
            kerf_adjust = get_half_kerf()
        else:
            kerf_adjust = 0
    
        points = (
                    SVG_Point(0.0 - kerf_adjust,               0.0 - kerf_adjust),
                    SVG_Point(0.0 + side_length + kerf_adjust, 0.0 - kerf_adjust),
                    SVG_Point(0.0 + side_length + kerf_adjust, 0.0 + side_height + kerf_adjust),
                    SVG_Point(0.0 - kerf_adjust,               0.0 + side_height + kerf_adjust),
                    SVG_Point(0.0 - kerf_adjust,               0.0 - kerf_adjust),
        )

        face_rect = PolygonBlock(style, "Face Rectangle")
        for i, point in enumerate(points):
            face_rect.transform_and_append_SVG_Point(transform_null, point)

        self.code.layer_drawing.append_block(transform_null, face_rect)
        return 

    def draw_face_one_edge(self, transform: Transform, face_name : str, adjacent_face : BoxMakerCore.BoxFace,
                           horiz : bool, is_divider : bool, 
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

            if (pt.x < - get_half_kerf()) or (pt.x > side_length + get_half_kerf()):
                print("s/w error adding last point")
            elif (pt.y < - get_half_kerf()):
                print("s/w error adding last point")
            self.code.outline_points.transform_and_append_SVG_Point(transform, pt)

        def add_node(position : float, node_type : NodeType):
            if (position < - get_half_kerf()) or (position > side_length + get_half_kerf()):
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

            has_divider_edge_slots = False

            if (has_divider_edge_slots):
                divider_width = (side_length - 2 * get_thickness()) / (numb_of_dividers + 1)

                for index in range(0, numb_of_dividers):
                    end_x = get_thickness() + (divider_width * (index + 1))
                    div_start = end_x - get_thickness() / 2 + get_half_kerf()
                    div_end =   end_x + get_thickness() / 2 - get_half_kerf()
                    add_node(div_start, NodeType.DIVIDER_START)
                    add_node(div_end, NodeType.DIVIDER_END)

                assert math.isclose(side_length, (get_thickness() * 2) + (divider_width * (numb_of_dividers + 1)), rel_tol = 1e-5),\
                   f"S/W error. Bad divider calculation {side_length} is not {(get_thickness() * 2) + (divider_width * (numb_of_dividers + 1))}"

        def add_nodes_for_tabs_and_gaps(_tab : bool):
            
            for index in range(0, divisions):
                # if (index == divisions - 1):
                #     end_x = end_pt.x
                # else:
                #     end_x = get_thickness() + (index * gap_width)
                end_x = get_thickness() + (index * gap_width)
                if _tab:
                    add_node(end_x - get_half_kerf(), NodeType.TAB_STRT)
                else:
                    add_node(end_x + get_half_kerf(), NodeType.TAB_END)
                _tab = not _tab

        other_name = adjacent_face.name
        if HAS_DEBUG_MESSAGES :
            print(f"\nFace::{face_name} Edge::{other_name}: {"Horiz" if horiz else "Vert"}  {formatNumeric(side_length)}, {formatNumeric(side_width)}, {left_corner.get_corner_string()} {right_corner.get_corner_string()} {next_corner.get_corner_string()}")
        
        # calculate starting positions and spacing for DIVIDER_START and DIVIDER_END

        [start_pt, end_pt, gap_width, divisions] \
            = the_core.calculate_gap_tab_sizes(horiz, side_length, adjacent_face._has_face, left_corner, right_corner)
              
        # calculate the number of 'tabs' and 'slots'

        [dummy, dummy, dummy, slot_cnt] \
            = the_core.calculate_gap_tab_sizes(not horiz, side_width, True, right_corner, next_corner)
        divider_depth = get_thickness() / 3
        
        # print(f"Face edge::{face_name}::{other_name}: {"Horiz" if horiz else "Vert"}  width {side_width}, {slot_cnt}, {formatNumeric(slot_depth)} :::length {formatNumeric(side_length)}, {divisions}, {formatNumeric(gap_width)}")
        pt = start_pt.copy()
        nodes: List[EdgeItem] = []
        save_divider_return = 0

        # build list of line segments nodes

        # add the first point - i.e. start of edge
        add_node(start_pt.x, NodeType.START)

        add_edge_nodes_for_dividers()            # must precede tab-gap list for sort order
        if not adjacent_face._has_face:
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
                        print(f'{index:2} Node Start:  {"TAB_STRT" if (pt.y == - get_half_kerf()) else "TAB_END"}  {formatNumeric(pt.x)} ({formatNumeric(last_pos.x - pt.x)}) ({formatNumeric(last_pos.y - pt.y)})')
                
                case NodeType.END:
                    #  assert((pt.x == end_pt.x) and (pt.y == end_pt.y)), "S/W error"
                    
                    if HAS_DEBUG_MESSAGES and True:
                        print(f'{index:2} Node   End:  {"TAB_STRT" if (pt.y == - get_half_kerf()) else "TAB_END"}  {formatNumeric(pt.x)} ({formatNumeric(last_pos.x - pt.x)}) ({formatNumeric(last_pos.y - pt.y)})')
                    pt = end_pt
                    # pt.x += get_half_kerf()
                    add_point(this_node.node_type, pt)

                    break  # exit the for loop
                
                case NodeType.TAB_STRT | NodeType.TAB_END | NodeType.DIVIDER_START | NodeType.DIVIDER_END:
                    
                    # Calculate vertical line point for this node based on the node type and whether a divider is active

                    n_type = get_node_type_str(this_node.node_type)
                    no_vert_line = False
                    match (this_node.node_type):
                        case NodeType.TAB_STRT:
                            if divider_active:
                                save_divider_return = (0.0 - get_half_kerf())
                                if HAS_DEBUG_MESSAGES:
                                    print(f'Node {index:2}: {n_type}  {formatNumeric(pt.x)}           Save return {formatNumeric(save_divider_return)})')
                                no_vert_line = True
                            else:
                                pt.y = (0.0 - get_half_kerf())
                                    
                        case NodeType.TAB_END:        
                            if divider_active:
                                save_divider_return = (0.0 - get_half_kerf()) + get_thickness() 
                                if HAS_DEBUG_MESSAGES:
                                    print(f'Node {index:2}: {n_type}  {formatNumeric(pt.x)}           Save return {formatNumeric(save_divider_return)})')
                                no_vert_line = True
                            else:
                                pt.y = (0.0 - get_half_kerf()) + get_thickness() 

                        case NodeType.DIVIDER_START:
                            save_divider_return = pt.y              
                            pt.y = (0.0 - get_half_kerf()) + divider_depth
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

                        if the_core.parms.dogbone: #### pyright: ignore[reportOptionalMemberAccess]
                            # optional dogbone and vert line to the horiz position for this node
                            if (pt.y < last_y):
                                add_point(NodeType.DOGBONE, SVG_Point(pt.x, last_y + get_half_kerf()))  # add vertical line
                                add_point(this_node.node_type, pt) # back to original point
                                    
                            elif (pt.y > last_y):
                                add_point(this_node.node_type, pt)  # add vertical line
                                add_point(NodeType.DOGBONE, SVG_Point(pt.x, pt.y + get_half_kerf())) # add right bottom dogbone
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
                    #     case NodeType.TAB_END | NodeType.DIVIDER_END:    pt.x  = end_x + get_half_kerf()     
                    #     case NodeType.TAB_STRT | NodeType.DIVIDER_START: pt.x  = end_x - get_half_kerf()                    
                    #     case NodeType.START:                             assert False, 's/w error'                     
                    #     case NodeType.END:                               pt.x  = end_x + get_half_kerf()

                    add_point(this_node.node_type, pt) # add horiz line
                    last_y = pt.y
        pass
        return

def allocate_FaceCode():
    return FaceCode()
     
class BoxMakerCore():
    """Core logic for generating tabbed box SVG files"""
         
                 
    def __init__(self, args) -> None:
            
        """Initialize parameters to default"""
   
        self.parms = args
        self.faces = BoxMakerCore.Faces(self)
        return
        
    class Faces:

        def __init__(self, core : BoxMakerCore):
            self.front     = core.BoxFace("Front", core)
            self.back      = core.BoxFace("Back", core)
            self.div_front = core.DividerFace("Div Front-Back Plane", core)

            self.left      = core.BoxFace("Left", core)
            self.right     = core.BoxFace("Right", core)
            self.div_side  = core.DividerFace("Div Left-Right Plane", core)

            self.top       = core.BoxFace("Top", core)
            self.bottom    = core.BoxFace("Bottom", core)
            self.div_top   = core.DividerFace("Div Top Plane", core)  
            return

    def set_parms(self, parms) -> None:
        self.parms = parms

    def calculate_gap_tab_sizes(self, horiz : bool, side_length : float, has_adjacent_face : bool, left_corner : Corner, right_corner : Corner) \
                -> tuple[SVG_Point, SVG_Point, float, int]:
        #
        #  Move to the first point where the edge face will begin
    
        tab_width = self.parms.tab.px() 

        if horiz:
            left_pt = left_corner
            right_pt = right_corner
        else:
            left_pt = left_corner.flip()
            right_pt = right_corner.flip()

        start_pt = SVG_Point(0.0 - get_half_kerf() + (0 if (left_pt.vert == CornerType.TAB) else get_thickness()),
                             0.0 - get_half_kerf() + (0 if (left_pt.horiz  == CornerType.TAB) else get_thickness())) 
        
        end_pt   = SVG_Point(side_length + get_half_kerf() - (0 if (right_pt.vert  == CornerType.TAB) else get_thickness()),
                             0.0 - get_half_kerf() + (0 if (right_pt.horiz  == CornerType.TAB) else get_thickness()))          

        inside_length = side_length - 2 * get_thickness()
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

        return (start_pt, end_pt, gap_width, divisions)
    

    def get_space_between_faces(self) -> float:
        """returns the space between faces"""

        if self.parms.debug_zero_spacing:
            return - self.parms.thickness.px()
        else:
            return box_parms.spacing + 2 * self.parms.kerf.px()

    def place_box_description(self, _svg : SvgString, x_pos: float , y_pos : float):
        return
    def build_box_description_at_origin(self) -> None:
        return   
        
    class BoxFace():
        """class to hold definition of one face (sides or dividers) of a box definition"""

        class EdgeFaces():

            def __init__(self) -> None:
                # link the four edges of the face to their coresponding 'BoxFace'
                self.top:     BoxMakerCore.BoxFace = None # pyright: ignore[reportAttributeAccessIssue]
                self.right:   BoxMakerCore.BoxFace = None # pyright: ignore[reportAttributeAccessIssue]
                self.bottom:  BoxMakerCore.BoxFace = None # pyright: ignore[reportAttributeAccessIssue]
                self.left:    BoxMakerCore.BoxFace = None # pyright: ignore[reportAttributeAccessIssue]

                #link other faces associated with this face
                self.paired:  BoxMakerCore.BoxFace | None = None  # e.g. top-bottom. left-right, front-back are paired
                self.divider: BoxMakerCore.DividerFace | None = None  # the divider on the same plane as this face 
                return
        
        def __init__(self, name: str, _the_core: BoxMakerCore) -> None:

            self.name = name
            self.the_core = _the_core

            self.edge = BoxMakerCore.BoxFace.EdgeFaces()

            self._length = 0
            self._width = 0
            self.numb_of_dividers = 0
            self._has_face = False
            self.corners = Corners(UNK_UNK, UNK_UNK, UNK_UNK, UNK_UNK)
            self._face_code = allocate_FaceCode()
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
        
        def check_integrity_of_vert_corners(self, check_vert : bool, check_horiz: bool):

            # check the integrity of the vertical faces that are attached to 'self'
            
            def _check_corner_integrity(face_left: BoxMakerCore.BoxFace, face_right: BoxMakerCore.BoxFace, check_vert : bool, check_horiz: bool):

                def print_connected_face(_face: BoxMakerCore.BoxFace):
                    temp = (f"  Adjacent for '{_face.name}: front:'{_face.edge.bottom.name}', right:'{_face.edge.right.name}', back:'{_face.edge.top.name}', left:'{_face.edge.left.name}', ")
                    print(temp)
                    return
                
                if (self.name == "top") or (self.name == "bottom"):
                    print (f"Bad Face for integrity check:: '{self.name}'")
                    return

                
                # check back linkage

                # if (self.edge.top == other):         found = True
                # elif (self.edge.left == other):      found = True
                # elif (self.edge.right == other):     found = True
                # elif (self.edge.bottom == other):    found = True
                # else:                                found = False
                # if (not found):
                #     print (f"Face '{self.name}' and '{other.name}' has bad linkage")
                #     return
                
                # check that matching corner has opposing value
                
                face_left_top     = face_left.corners.top_right
                face_left_bottom  = face_left.corners.bottom_right
                 
                face_right_top    = face_right.corners.top_left
                face_right_bottom = face_right.corners.bottom_left
                
                if check_vert and \
                    (face_left_top.vert == CornerType.UNKNOWN) or (face_left_bottom.vert == CornerType.UNKNOWN) or (face_right_top.vert == CornerType.UNKNOWN) or (face_right_bottom.vert == CornerType.UNKNOWN):
                    bad = "unknown"
                elif check_horiz and \
                    (face_left_top.horiz == CornerType.UNKNOWN) or (face_left_bottom.horiz == CornerType.UNKNOWN) or (face_right_top.horiz == CornerType.UNKNOWN) or (face_right_bottom.horiz == CornerType.UNKNOWN):
                    bad = "unknown"
                elif (face_left.is_divider() or face_right.is_divider()):
                    bad = "divider"
                elif check_horiz and (face_left_top.horiz == face_right_top.horiz):
                    bad = "horiz"
                elif check_horiz and (face_left_bottom.horiz == face_right_bottom.horiz):
                    bad = "horiz"
                
                elif check_vert and (face_left_top.vert == face_right_top.vert):
                    bad = "vert"
                elif check_vert and (face_left_bottom.vert == face_right_bottom.vert):
                    bad = "vert"
                else:
                    return

                # temp = (f"Mismatched '{bad}' : Faces: '{face_left.name}'--'{face_right.name}'  Corners::  '{face_left_top.get_corner_string()}, {face_right_top.get_corner_string()}'  " \
                #         +f"'{face_left_bottom.get_corner_string()}, {face_right_bottom.get_corner_string()}'")
                # print(temp)
                return  
        
            _check_corner_integrity(self.edge.bottom, self.edge.right,  check_vert, check_horiz)
            _check_corner_integrity(self.edge.right,  self.edge.top,    check_vert, check_horiz)
            _check_corner_integrity(self.edge.top,    self.edge.left,   check_vert, check_horiz)
            _check_corner_integrity(self.edge.left,   self.edge.bottom, check_vert, check_horiz)

            def show_edge():
                return
            return
        
        def initialize_position_to_origin(self) -> None:
            self._face_code.code.initialize_position_to_origin()
            return
        
        def place_face_at(self, _svg : SvgString, x_pos: float , y_pos : float, angle : float, shx : float = 0.0 , shy : float = 0.0) -> tuple[float, float]:
            """place the face at specified location in the generated SVG"""
            
            self.initialize_position_to_origin()

            # print(f"Transform  to {formatNumeric(0)}, {formatNumeric(0)}, angle {angle}")
            self.build_face_at_origin()

            angle = (angle + 360) % 360
            extents = self.get_face_bounding_box_after_rotation_and_skew(angle, shx, shy)
            width  = extents.length()
            height = extents.width()
            # sys.stderr.write(f"Place Face Rect 1: {self.name} width: {width} height: {height} :::: {extents.get_str()}\n")
     
            self._rotation = angle
            self._face_code.code.skew(shx, shy)
            self._face_code.code.transform(x_pos - extents.left, y_pos - extents.top, angle)

            # integrity checks
            assert (width >= 0),  f"Face '{self.name}' width '{to_Uunit_Value(width, self.the_core.parms.unit)}' must be non-negative"
            assert (height >= 0), f"Face '{self.name}' height '{to_Uunit_Value(height, self.the_core.parms.unit)}' must be non-negative"

            sub_extents = self._face_code.code.get_bounding_box()
            # sys.stderr.write(f"Place Face Subs: {self.name} width: {sub_extents.width()} height: {sub_extents.length()} :::: {extents.get_str()}\n")
            # try:
            #     assert(block_right - block_left)  == (max_x - min_x), f"Face '{self.name}' length '{formatNumeric(block_right  - block_left)}' != calculated '{formatNumeric(max_x - min_x)}'"
            #     assert(block_bottom - block_top)  == (max_y - min_y), f"Face '{self.name}' width  '{formatNumeric(block_bottom - block_top)}'  != calculated '{formatNumeric(max_y - min_y)}'"
            # except AssertionError as e:
            #     print(e)
                
            # merge_sub_extent(extents, sub_extents)
            # 
            # sys.stderr.write(f"Place Face Mrge: {self.name} width: {extents.width()} height: {extents.length()} :::: {extents.get_str()}\n")
            
            self.generate_svg_string(_svg, PathStyles.NULL, self.the_core.parms.kerf.px(), "Face")
            spacing = self.the_core.get_space_between_faces()
            return (x_pos + width  + spacing, y_pos + height + spacing)
    
        def draw_face_edge(self, x : float, y : float, horiz : bool, adjacent_face : BoxMakerCore.BoxFace, 
                        angle_edge : float, is_divider : bool,
                        side_length : float, side_width : float,
                        left_corner : Corner, right_corner : Corner, 
                        divider_left_corner : Corner):

            if isinstance(adjacent_face.edge.divider, BoxMakerCore.BoxFace):
                numb_of_dividers : int = adjacent_face.edge.divider.numb_of_dividers
            else:
                numb_of_dividers = 0
            transform = Transform(x, y, angle_edge)
            self._face_code.draw_face_one_edge(transform, self.name, adjacent_face, horiz, is_divider, side_length, side_width, numb_of_dividers, left_corner, right_corner, divider_left_corner)
            if self.the_core.parms.debug_edge_names:
                if adjacent_face._has_face:
                    temp = adjacent_face.name
                else:
                    temp = adjacent_face.name + " (invisible)"
                self._face_code._draw_face_edge_name(temp, transform, side_length, angle_edge)
            return
        
        def draw_divider_holes(self, x : float, y : float, horiz : bool, angle_edge : float, 
                        side_length : float, side_width : float, numb_of_dividers : int,  left_corner : Corner, right_corner : Corner):
            #
            # Dividers are slotted into the face sides of the box. This function draws the "holes" in the
            # side of face for tabs on divider edges to fit into
            #                         
            def build_hole_point(cx : float, y_pos : float) -> SVG_Point_List: 

                # Draw a single hole for a "tab" to fit into
                hole_length = gap_width
                _x = cx - get_thickness() / 2 # 'cx' is the mid=point on _x-axis

                if (y_pos < 2 * gap_width) and False:
                    print(f"***draw Hole depth {formatNumeric(y_pos - get_half_kerf() + hole_length)}, length {formatNumeric(side_width)}, gap {formatNumeric(gap_width)} ")
            
                _y = y_pos
                if (self.the_core.parms.dogbone):
                    if True:
                        # vertical dogbones
                        hole_points : SVG_Point_List  = [
                            SVG_Point(_x + get_half_kerf(),                        _y),                           # dogbone - top left
                            SVG_Point(_x + get_half_kerf(),                        _y + get_half_kerf()),               # top left
                            SVG_Point(_x + get_thickness() - get_half_kerf(),   _y + get_half_kerf()),               # top right
                            SVG_Point(_x + get_thickness() - get_half_kerf(),   _y),                           # dogbone - top right
                            SVG_Point(_x + get_thickness() - get_half_kerf(),   _y + get_half_kerf()),               # top right
                            SVG_Point(_x + get_thickness() - get_half_kerf(),   _y + hole_length - get_half_kerf()), # bottom right
                            SVG_Point(_x + get_thickness() - get_half_kerf(),   _y + hole_length),             # dogbone bottom right
                            SVG_Point(_x + get_thickness() - get_half_kerf(),   _y + hole_length - get_half_kerf()), # bottom right
                            SVG_Point(_x + get_half_kerf(),                        _y + hole_length - get_half_kerf()), # bottom left
                            SVG_Point(_x + get_half_kerf(),                        _y + hole_length),             # dogbone bottom left
                            SVG_Point(_x + get_half_kerf(),                        _y + hole_length - get_half_kerf()), # bottom left
                            SVG_Point(_x + get_half_kerf(),                        _y + get_half_kerf())                # top left
                            ] 
                        
                    else: 
                        # horizontal dogbones
                        hole_points : SVG_Point_List  = [
                            SVG_Point(_x,                                    _y + get_half_kerf()),               # dogbone - top left
                            SVG_Point(_x + get_half_kerf(),                        _y + get_half_kerf()),               # top left
                            SVG_Point(_x + get_thickness(),               _y + get_half_kerf()),               # dogbone - top right
                            SVG_Point(_x + get_thickness() - get_half_kerf(),   _y + get_half_kerf()),               # top right
                            SVG_Point(_x + get_thickness() - get_half_kerf(),   _y + hole_length - get_half_kerf()), # bottom right
                            SVG_Point(_x + get_thickness(),               _y + hole_length - get_half_kerf()), # dogbone bottom right
                            SVG_Point(_x + get_thickness() - get_half_kerf(),   _y + hole_length - get_half_kerf()), # bottom right
                            SVG_Point(_x + get_half_kerf(),                        _y + hole_length - get_half_kerf()), # bottom left
                            SVG_Point(_x,                                    _y + hole_length - get_half_kerf()), # dogbone bottom left
                            SVG_Point(_x + get_half_kerf(),                        _y + hole_length - get_half_kerf()), # bottom left
                            SVG_Point(_x + get_half_kerf(),                        _y + get_half_kerf())   # top left
                            ] 
                else: # No dogbone

                    hole_points: SVG_Point_List  = [
                            SVG_Point(_x + get_half_kerf(),                        _y + get_half_kerf()),               # top left
                            SVG_Point(_x + get_thickness() - get_half_kerf(),   _y + get_half_kerf()),               # top right
                            SVG_Point(_x + get_thickness() - get_half_kerf(),   _y + hole_length - get_half_kerf()), # bottom right
                            SVG_Point(_x + get_half_kerf(),                        _y + hole_length - get_half_kerf()), # bottom left
                            SVG_Point(_x + get_half_kerf(),                        _y + get_half_kerf()) # top left
                            ]
                return hole_points
            
            def build_divider_outline(x : float) -> SVG_Point_List: 
                # for debugging -- draw a rectangle around the line of divider holes       
                line_points: Final[SVG_Point_List] = [
                        SVG_Point(x - get_thickness() / 2 + get_half_kerf(),  0 - get_half_kerf()), 
                        SVG_Point(x + get_thickness() / 2 - get_half_kerf(),  0 - get_half_kerf()),
                        SVG_Point(x + get_thickness() / 2 - get_half_kerf(),  0 + side_width + get_half_kerf()), 
                        SVG_Point(x - get_thickness() / 2 + get_half_kerf(),  0 + side_width + get_half_kerf()), 
                        SVG_Point(x - get_thickness() / 2 + get_half_kerf(),  0 - get_half_kerf())  
                        ] 
                return line_points

            def draw_hole(hole_points: SVG_Point_List, transform : Transform, cx : float, y_pos : float, style : PathStyles) -> None: 
                polygon = PolygonBlock(style, "Hole")
                for index, point in enumerate(hole_points):
                    polygon.transform_and_append_SVG_Point(transform, point)
                group_block_holes.append_block(transform_null, polygon)

            if (self.is_divider()):
                # Divider faces don't have holes!
                return

            if (numb_of_dividers <= 0):
                return
                        
            [dummy, dummy, gap_width, numb_of_holes_and_gaps] = \
                self.the_core.calculate_gap_tab_sizes(horiz, side_width, True, left_corner, right_corner)

            temp = ((get_thickness() * 2) + (gap_width * numb_of_holes_and_gaps))
            if (not math.isclose(temp, side_width, rel_tol = 1e-5)):
                assert math.isclose(temp, side_width, rel_tol = 1e-5), "S/W error in 'gap_width' calculation"

            transform_edge = Transform(0, 0, angle_edge)
            transform_divider_edge = Transform(x, y, 0)

            divider_spacing = (side_length - (2 * get_thickness())) / (numb_of_dividers + 1)
            dividers = GroupBlock(PathStyles.NO_FACE, "Dividers")
            for i in range(0, numb_of_dividers):
                name = f"Divider holes {i+1} of {numb_of_dividers}. Angle edge ({angle_edge})"
                group_block_holes = GroupBlock(PathStyles.HOLES, name)

                x_pos = get_thickness() + divider_spacing * (i + 1)
                
                if self.the_core.parms.debug_divider_outline:
                    # For debugging -- draw a rectangle around this line of holes
                    divider_outline_points = build_divider_outline(x_pos)
                    style_index = PathStyles.OUTLINE_DIVIDERS
                    polygon = PolygonBlock(style_index, "Divider outline")
                    for index, point in enumerate(divider_outline_points):
                        polygon.transform_and_append_SVG_Point(transform_edge, point)
                    group_block_holes.append_block(transform_null, polygon)
                
                y_pos = get_thickness()
                numb_holes = 0
                numb_gaps = 0
                _tab = left_corner.vert == CornerType.SLOT
                            
                for index in range(0, numb_of_holes_and_gaps):     
                    y_pos = get_thickness() + (index * gap_width)

                    if (_tab): 
                        numb_gaps += 1 
                    else:      
                        numb_holes += 1
                        hole_points = build_hole_point(x_pos, y_pos)
                        if self.the_core.parms.show_kerf:
                            draw_hole(hole_points, transform_edge, x_pos, y_pos, PathStyles.KERF)
                        draw_hole(hole_points, transform_edge, x_pos, y_pos, PathStyles.HOLES)
                        
                    _tab = not _tab
                
                dividers.append_block(transform_null, group_block_holes)
                temp = numb_holes + numb_gaps
                if (numb_of_holes_and_gaps != temp): 
                    print(f"Divider '{self.name}' hole count mismatch. Expected {numb_of_holes_and_gaps} vs {temp}")
                    raise SoftwareError(f"Divider '{self.name}' hole count mismatch {numb_of_holes_and_gaps} vs {temp}")
                else:
                    # print(f"Divider '{self.name}' hole count match {numb_of_holes_and_gaps}")
                    pass
            self._face_code.code.layer_drawing.append_block(transform_divider_edge, dividers)
            return

        def build_face_at_origin(self) -> None:      

            # Create element with face located at (0, 0)

            left   = 0
            top    = 0
            right  = left + self._length
            bottom = top + self._width

            if (not self._has_face):
                # The face is invisible
                # Draw outline of face with the text words "Invisible" in center
                self._face_code.draw_filled_face_rect_outline(self._length, self._width, PathStyles.OUTLINE_FACE)  
                self._face_code._draw_face_name(self.name + " (invisible)", (left + right) / 2, (top + bottom) / 2, 0)   
                return 

            if self.the_core.parms.show_shape_outline:
                # Draw outline of face.
                # Used for debugging. First item drawn so it can be over-written by actual shape
                self._face_code.draw_filled_face_rect_outline(self._length, self._width, PathStyles.OUTLINE_FACE)   

            if (self.the_core.parms.debug_face_names):
                self._face_code._draw_face_name(self.name, (left + right) / 2, (top + bottom) / 2, 0)            

            # draw the four side of the face. 
                
            self.draw_face_edge(left,  top,    True,  self.edge.top,      0, self.is_divider(), self._length, self._width,  self.corners.top_left,     self.corners.top_right,    self.corners.bottom_right)
            self.draw_face_edge(right, top,    False, self.edge.right,   90, self.is_divider(), self._width,  self._length, self.corners.top_right,    self.corners.bottom_right, self.corners.bottom_left)
            self.draw_face_edge(right, bottom, True,  self.edge.bottom, 180, self.is_divider(), self._length, self._width,  self.corners.bottom_right, self.corners.bottom_left,  self.corners.top_left)
            self.draw_face_edge(left,  bottom, False, self.edge.left,   270, self.is_divider(), self._width,  self._length, self.corners.bottom_left,  self.corners.top_left,     self.corners.top_right)
                          
            divider = self.edge.left.edge.divider
            if (divider is not None):
                if (divider.numb_of_dividers > 0):
                    self.draw_divider_holes(left,  top, True,   0, self._length, self._width,  divider.numb_of_dividers, divider.corners.top_left,         divider.corners.top_right)
            
            divider = self.edge.top.edge.divider
            if (divider is not None):
                if (divider.numb_of_dividers > 0):
                    self.draw_divider_holes(right, top, False, 90, self._width,  self._length, divider.numb_of_dividers,  divider.corners.top_right.flip(), divider.corners.bottom_right.flip())            
            
            return
        
        def generate_svg_string(self, _svg : SvgString, style: PathStyles, kerf : float, extra : str) -> None:
            
            group_start(_svg, self.name, style)
                     
            group_start(_svg, "Kerf and Cut Lines", style)
            if self.the_core.parms.show_kerf:
                # draw the kerf by using a wide stroke_size so that it will be underneath the "cut line"
                # Note: this is for debugging or pretty visual purposes. The kerf is not used for cutting.
                # The "cut line" is the actual cut line.   
                self._face_code.code.outline_points.generate_svg_string(_svg, PathStyles.KERF)
            
            # draw the narrow "cut line" which will be at the mid-point of kerf (if it is drawn). 
            # This is the actual cut line for the laser cutter.
            self._face_code.code.outline_points.generate_svg_string(_svg, PathStyles.EDGE_LINES)
            group_end(_svg, self.name)

            self._face_code.code.layer_drawing.generate_svg_string(_svg, PathStyles.OUTLINE)
                            
            # draw any other blocks (i.e. either 'text' | 'polygon' | 'group' )
            # Thesa "other blocks"can contain:
            #    1. Text fields like the face name or face edge name
            #    2. Group blocks for each divider notched into the face
            #    3. Each divider group block has a list of polygons, one for each hole in the divider

            self._face_code.code.layer_top.generate_svg_string(_svg, style)
                 
            group_end(_svg, self.name)
            return 

        def is_divider(self) -> bool:
            return False
        
        def setBoxFace(self, faceTop: BoxMakerCore.BoxFace, 
                faceRight: BoxMakerCore.BoxFace, 
                faceBottom: BoxMakerCore.BoxFace, 
                faceLeft: BoxMakerCore.BoxFace,
                face_paired: BoxMakerCore.BoxFace | None, 
                face_divider: BoxMakerCore.DividerFace | None,
                length: float, width: float,
                has_face: bool) -> None:
            """initialize parameters for a face. It links the 'edges' to other faces in the box

            The four edges of a face are linked to the other edges of the box.
            If a face is not used then there are no tabs on the edges of the four connecting 'sides' (faces) for this side
            """

            self.edge.top = faceTop
            self.edge.right = faceRight
            self.edge.bottom = faceBottom
            self.edge.left = faceLeft
            self.edge.paired = face_paired
            self.edge.divider = face_divider
            self._length = length
            self._width = width
            #self.numb_of__dividers = 0
            self._has_face = has_face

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
                
            angle = (angle + 360) % 360
            # match (angle):
            #     #                               ................... aftter rotation ...................
            #     #                           ....left             top             right         bottom ....
            #     case   0:     
            #         [left, top, right, bottom] = [0,              0,              self._length, self._width]
            #     case  90:     
            #         [left, top, right, bottom] = [- self._width,  0,              0,            self._length]
            #     case 180:     
            #         [left, top, right, bottom] = [- self._length, - self._width,  0,            0]
            #     case 270:     
            #         [left, top, right, bottom] = [0,              - self._length, self._width,  0]
            #     case   _:     
            #         raise AssertionError("Bad software")
            #         pass

            check = rotate(self._length, self._width, angle)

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

    class DividerFace(BoxFace):
        
        def __init__(self, name: str, _the_core: BoxMakerCore) -> None:
            super().__init__(name, _the_core)
            self.rank = 0
            self.numb_of_dividers = 0
            return

        def is_divider(self) -> bool:
            return True
        
    def allocate_BoxFace(self, name: str) -> BoxMakerCore.BoxFace:
        """get a new 'face' object for one face (top, bottom, left, right, front, back, divider faces)"""
        theFace = self.BoxFace(name, self)
        return theFace

    def log(self, text: str) -> None:
        """Log text to file if SCHROFF_LOG environment variable is set"""
        if "SCHROFF_LOG" in os.environ:
           schroff_filename = str(os.environ.get("SCHROFF_LOG"))
           with open(schroff_filename, "a") as f:
                f.write(text + "\n")
 
    def check_sides_vert_corners(self, check_vert : bool, check_horiz: bool):
        # self.faces.top.check_integrity_of_vert_corners(check_vert, check_horiz)
        # self.faces.bottom.check_integrity_of_vert_corners(check_vert, check_horiz)
        
        self.faces.left.check_integrity_of_vert_corners(check_vert, check_horiz)
        self.faces.right.check_integrity_of_vert_corners(check_vert, check_horiz)
        
        self.faces.front.check_integrity_of_vert_corners(check_vert, check_horiz)
        self.faces.back.check_integrity_of_vert_corners(check_vert, check_horiz)

        # Dividers do not have corner integrity. Dividers always have "SLOT_SLOT" at corners
        # self.faces.div_top.check_integrity_of_vert_corners(self.faces.top)
        # self.faces.div_front.check_integrity_of_vert_corners(self.faces.front)
        # self.faces.div_side.check_integrity_of_vert_corners(self.faces.left)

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

        @dataclass
        class RotatedFace:
            def __init__(self, face :BoxMakerCore.BoxFace | None, rotation: float):
                self.face = face
                self.rotation = rotation
                return

        def place_faces_on_one_line(_svg : SvgString, _yPos : float, face_list: List[RotatedFace]) -> tuple[float, float]:
                
            _xPos = VIEW_MARGINS.px()
            next_y = float("-inf")
            for i, one_face in enumerate(face_list):
                if one_face.face is None:
                    continue
                old_x = _xPos
                (_xPos, height) = one_face.face.place_face_at(_svg, _xPos, _yPos, one_face.rotation)
                width_face = _xPos - old_x - self.get_space_between_faces()
                # temp = f"{one_face.face.name}::{one_face.rotation}:{int(width_face)}  "
                # print(temp)
                next_y = max(next_y, height)
            return (_xPos, next_y)        
                    
        def place_diagram(_svg : SvgString, _yPos : float, 
                          face : BoxMakerCore.BoxFace,                   
                          angle_top : int, 
                          angle_bottom : int, 
                          angle_horiz : int) -> tuple[float, float]:   
 
            # def get_column1_width(_divider: BoxMakerCore.DividerFace | None, the_face: BoxMakerCore.BoxFace) -> float:
            #     """Get the width of column 1 which contains optional divider and left face face"""
            #     width_divider = 0
            #     width_space = 0
            #     if isinstance(_divider, BoxMakerCore.DividerFace) and _divider.is_divider():
            #         assert _divider.is_divider()
            #         if _divider._has_face:
            #             width_divider = _divider.get_face_length_after_rotation_and_skew(angle_horiz, 0, 0)
            #             assert width_divider > 0, "Bad divider face width"
            #             divider_width = f"{_divider.name}::{angle_horiz}:{int(width_divider)} "
            #             width_space += self.get_space_between_faces()
            #         else:
            #             divider_width = "No Divider"                        
            #         assert _divider.is_divider() == isinstance(_divider, BoxMakerCore.DividerFace), "Bad divider definition"
            #     else:
            #         divider_width = "No Divider"

            #     width_face = the_face.get_face_length_after_rotation_and_skew(angle_horiz, 0, 0)
            #     width = VIEW_MARGINS.px() + width_divider + width_space + width_face + self.get_space_between_faces()
            #     face_width = f"{the_face.name}::{angle_top}:{int(width_face)}  "
            #     print(f"Left Column:  {divider_width} :: {face_width} :: {int(width)}")
            #     return width
        
            # Calculate optional divider placed at left of second row
            if isinstance(face.edge.left.edge.divider, BoxMakerCore.DividerFace) and face.edge.left.edge.divider._has_face:
                divider = face.edge.left.edge.divider
                divider_face = RotatedFace(divider, angle_horiz)
            elif isinstance(face.edge.divider, BoxMakerCore.DividerFace) and face.edge.divider._has_face:
                divider = face.edge.divider
                divider_face = RotatedFace(divider, 0)
            else:
                divider = None
                divider_face = None

            # second row contains optional divider, face.left, face, face.right, bottom faces in one line
            _faces: list[RotatedFace] = [
                    RotatedFace(face.edge.left,   angle_horiz),
                    RotatedFace(face,             0),
                    RotatedFace(face.edge.right,  - angle_horiz),
                    RotatedFace(face.edge.paired, 0),
                ] 
         
            if divider_face is not None:
                _faces.insert(0, divider_face)
                numb_of_faces_to_column_start = 2
            else:
                numb_of_faces_to_column_start = 1

            column_start = VIEW_MARGINS.px()
            space_between_space =  self.get_space_between_faces()
            for idx, one_face in enumerate(_faces):
                if idx == numb_of_faces_to_column_start:
                    break
                if one_face.face is None:
                    continue
                face_width = one_face.face.get_face_length_after_rotation_and_skew(one_face.rotation, 0, 0)
                column_start += face_width + space_between_space   

            # top row
            (xPos1, _yPos) = face.edge.top.place_face_at(_svg, column_start, _yPos, angle_top)

            # second_row
            (xPos2, _yPos) = place_faces_on_one_line(_svg, _yPos, _faces)                       

            # third row contains front face in column 2, followed by optional legend 
            (xPos3, _yPos1) = face.edge.bottom.place_face_at(_svg, column_start, _yPos, angle_bottom)
            (xPos3, _yPos2) = optionally_place_legend(_svg, xPos3, _yPos)
            _yPos = max(_yPos1, _yPos2)

            # fourth row contains (optonal) divider face in column 2.

            if isinstance(face.edge.top.edge.divider, BoxMakerCore.BoxFace)and face.edge.top.edge.divider._has_face:
                (xPos4, _yPos) = face.edge.top.edge.divider.place_face_at(_svg, column_start, _yPos, (angle_top + 180) % 360)
            else:
                xPos4 = 0
            next_x = max(xPos1, xPos2, xPos3, xPos4)
            return (next_x, _yPos)
                            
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
            #LEGEND_HEIGHT = 400
            (legend, height) = self.draw_legend() 
            transform = Transform(_xPos + LEGEND_LENGTH / 2, _yPos, 0)  # All text about center point 
            legend.transform(transform)
            legend.generate_svg_string(_svg, PathStyles.TEXT)
            extents = legend.get_bounding_box() # Doesn't work. No easy way to get text span without
                                                # access to 'inkex' to calculate text span
            
            return (extents.left + LEGEND_LENGTH,
                     _yPos + height)
                         
        _svg = SvgString("")
        _yPos = VIEW_MARGINS.px()

        _svg.s += get_styles_SVG(self.parms.stroke_width)

        match (self.parms.style):

            case LayoutStyle.DIAGRAM:  # Diagramatic Layout

                # Find the first missing face so its paired face is "middle" face of drawing

                if not self.faces.top._has_face:      (_xPos, _yPos) = place_diagram(_svg,  _yPos, self.faces.bottom,    0,  180,  -90) 
                elif not self.faces.bottom._has_face: (_xPos, _yPos) = place_diagram(_svg,  _yPos, self.faces.top,     180,    0,   90)

                elif not self.faces.right._has_face:  (_xPos, _yPos) = place_diagram(_svg,  _yPos, self.faces.left,    270,  270,   0)
                elif not self.faces.left._has_face:   (_xPos, _yPos) = place_diagram(_svg,  _yPos, self.faces.right,    90,   90,   0)

                elif not self.faces.back._has_face:   (_xPos, _yPos) = place_diagram(_svg,  _yPos, self.faces.front,     0,  180,   0)
                elif not self.faces.front._has_face:  (_xPos, _yPos) = place_diagram(_svg,  _yPos, self.faces.back,    180,    0,   0)

                else: (_xPos, _yPos) = place_diagram(_svg,  _yPos, self.faces.bottom, 0, 180, -90) 

            case LayoutStyle.LINEAR:  # Linear Layout
                # single row contains left, top and front faces in columns 1,2,3. Followed by legend
        
                _xPos = VIEW_MARGINS.px()
                if self.faces.left._has_face or not self.faces.right._has_face:
                    (_xPos, height1) = self.faces.left.place_face_at(_svg, _xPos, _yPos, 0)
                else:
                    (_xPos, height1) = self.faces.right.place_face_at(_svg, _xPos, _yPos, 0)

                if self.faces.top._has_face or not self.faces.bottom._has_face:
                    (_xPos, height2) = self.faces.top.place_face_at(_svg, _xPos, _yPos, 0)
                else:
                    (_xPos, height2) = self.faces.bottom.place_face_at(_svg, _xPos, _yPos, 0)

                if self.faces.front._has_face or not self.faces.back._has_face:
                    (_xPos, height3) = self.faces.front.place_face_at(_svg, _xPos, _yPos, 0) 
                else:
                    (_xPos, height3) = self.faces.back.place_face_at(_svg, _xPos, _yPos, 0)

                _xPos += VIEW_MARGINS.px()
                height4 = 0
                height5 = 0
                height6 = 0
                if self.faces.div_side._has_face:
                    (_xPos, height4) = self.faces.div_side.place_face_at(_svg, _xPos, _yPos, 0)
                if self.faces.div_top._has_face:
                    (_xPos, height5) = self.faces.div_top.place_face_at(_svg, _xPos, _yPos, 0)
                if self.faces.div_front._has_face:
                    (_xPos, height6) = self.faces.div_front.place_face_at(_svg, _xPos, _yPos, 0) 
                (_xPos, height7) = optionally_place_legend(_svg, _xPos, _yPos) 
                _yPos = max(height1, height2, height3, height4, height5, height6, height7)

            case LayoutStyle.THREE_D:  # Inline(compact) Layout
                # three dimensional view of box with three faces visible
                (_xPos, _yPos1) = place_3D(_svg, _yPos)
                (_xPos, _yPos2) = optionally_place_legend(_svg, 0, _yPos1)
                _yPos = max(_yPos1, _yPos2)

            case _:
                raise SoftwareError("Invalid layout style of {self.style}")

        self.extents = Extents()
        self.extents.update(SVG_Point(0, 0))
        self.extents.update(SVG_Point(_xPos, _yPos))
        return _svg.s


    def draw_legend(self) -> Tuple[GroupBlock, float]:
        
        cx = 0
        cy: float = self.parms.font_size

        def draw_text(text: str, _cy : float, font_size : float, alignment : str = "middle") -> float:
            angle = 0
            _cy += font_size * 0.5 # Center of line
            text_block = _draw_text_string(text, PathStyles.TEXT, transform_null, cx, cy, angle, font_size, alignment) 
            legend.append_block(transform_null, text_block)
            return _cy + font_size * 0.75 # leave 0.25 space below line
            
        def draw_parm(name: str, value: str) -> None:
            nonlocal cy
            save = cy
            temp1 = draw_text(name, cy, self.parms.font_size, "end") # Left aligned
            temp2 = draw_text(":  " + value, cy, self.parms.font_size, "start")  # right aligned
            temp = max(temp1, temp2)
            cy = temp
            return

        legend = GroupBlock(PathStyles.TEXT, "Legend")
        cy = draw_text("Legend", 0, self.parms.font_size * 2, "middle")
        if hasattr(self.parms, "description") and len(self.parms.description) > 0:
            draw_parm("Description", f"{self.parms.description}")

        draw_parm(f"L x W x H ({self.parms.unit})", f"{self.parms.length} x {self.parms.width} x {self.parms.height}")
        if (self.parms.unit != "px"):
            draw_parm("L x W x H (px)", f"{int(self.parms.length.px())} x {int(self.parms.width.px())} x {int(self.parms.height.px())}")
        draw_parm("Dividers [L, W, H]", f"{self.parms.div_front} x {self.parms.div_side} x {self.parms.div_top}")
        draw_parm("Material thickness", f"{self.parms.thickness}")
        draw_parm("Kerf", f"{self.parms.kerf}")
        draw_parm("Tab", f"{self.parms.tab}")
        if (self.parms.inside):  
            draw_parm("Inside", f"True")
        if (self.parms.dogbone):  
            draw_parm("Dogbone", f"True")

        return (legend, cy)

    def generate_box(self): 

        try:
            # Setup global variables (converted from original)

            parms = self.parms
            X =parms.length.px()
            Y =parms.width.px()
            H =parms.height.px()
            # sys.stderr.write(f"generate_box 1 L x W x H    {str(self.parms.length.px())} x {str(self.parms.width.px())} x {str(self.parms.height.px())}\n")
 
            if (self.parms.inside):  # if inside dimension selected correct values to outside dimension
                X +=parms.thickness.px() * 2
                Y +=parms.thickness.px() * 2
                H +=parms.thickness.px() * 2 

            # sys.stderr.write(f"generate_box 2 L x W x H    {X} x {Y} x {H}\n")
 
            # Determine which faces the box has based on the box type
            has_top    = parms.top_visible
            has_bottom = parms.bottom_visible
            has_front  = parms.front_visible
            has_back   = parms.back_visible
            has_left   = parms.left_visible
            has_right  = parms.right_visible

            has_div_side  = parms.div_side > 0 # left-right dividers
            has_div_front = parms.div_front > 0 # front-back dividers
            has_div_top   = parms.div_top > 0 # top-bottom dividers   

            faces = self.faces
            
            faces.div_top.numb_of_dividers = parms.div_top
            faces.div_front.numb_of_dividers = parms.div_front
            faces.div_side.numb_of_dividers = parms.div_side
            

            #                          .................................adjoining faces...............................  ..dimensions..
            #                          faceTop,     faceRight,  faceBottom,    faceLeft,    face_paired,  face_divider, length, width, has_face

            faces.top.setBoxFace(      faces.back,  faces.right, faces.front,  faces.left,  faces.bottom, faces.div_top,   X,  Y,   has_top)
            faces.bottom.setBoxFace(   faces.back,  faces.left,  faces.front,  faces.right, faces.top,    faces.div_top,   X,  Y,   has_bottom)
            faces.div_top.setBoxFace(  faces.back,  faces.right, faces.front,  faces.left,  None,         None,            X,  Y,   has_div_top)

            faces.front.setBoxFace(    faces.top,   faces.right, faces.bottom, faces.left,  faces.back,   faces.div_front, X,  H,   has_front)
            faces.back.setBoxFace(     faces.top,   faces.left,  faces.bottom, faces.right, faces.front,  faces.div_front, X,  H,   has_back)
            faces.div_front.setBoxFace(faces.top,   faces.right, faces.bottom, faces.left,  None,         None,            X,  H,   has_div_front)

            faces.left.setBoxFace(     faces.top,   faces.front, faces.bottom, faces.back,  faces.right,  faces.div_side,  Y,  H,   has_left)
            faces.right.setBoxFace(    faces.top,   faces.back,  faces.bottom, faces.front, faces.left,   faces.div_side,  Y,  H,   has_right)
            faces.div_side.setBoxFace( faces.top,   faces.front, faces.bottom, faces.back,  None,         None,            Y,  H,   has_div_side)

            # Calculate face orientations

            faces.div_top.corners.set_corners(       SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)
            faces.div_side.corners.set_corners(      SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)
            faces.div_front.corners.set_corners(     SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)

            def set_horizontal_tabs_for_sides(faces: BoxMakerCore.Faces, corners: HalfCorners) -> None:
                
                def set_horizontal_tabs(_face: BoxMakerCore.BoxFace, corners : HalfCorners, mirror: bool) -> None:
                    if mirror:
                        _face.corners.top_left     = Corner(_face.corners.top_left.vert,     corners.top_right)
                        _face.corners.top_right    = Corner(_face.corners.top_right.vert,    corners.top_left)
                    else:
                        _face.corners.top_left     = Corner(_face.corners.top_left.vert,     corners.top_left)
                        _face.corners.top_right    = Corner(_face.corners.top_right.vert,    corners.top_right)

                    _face.corners.bottom_right = Corner(_face.corners.bottom_right.vert, corners.bottom_right)
                    _face.corners.bottom_left  = Corner(_face.corners.bottom_left.vert,  corners.bottom_left)
                    if mirror:
                        even = "mirror"
                    else:
                        even = "      "
                    print(f"Horiz Tabs for {_face.name}::{even}:: top_left::{_face.corners.bottom_left.horiz.get_corner_name()}:: bottom_left::{_face.corners.bottom_left.horiz.get_corner_name()}  ")
                    return
    
                set_horizontal_tabs(faces.front, corners, True)
                set_horizontal_tabs(faces.right, corners, False)  
                set_horizontal_tabs(faces.back,  corners, True)
                set_horizontal_tabs(faces.left,  corners, False)
                return
            
            match parms.top_shape:
                case TopShape.TOP_BIG:
                    faces.top.corners.set_corners(           TAB_TAB,   TAB_TAB,   TAB_TAB,   TAB_TAB)
                    faces.bottom.corners.set_corners(        TAB_TAB,   TAB_TAB,   TAB_TAB,   TAB_TAB)                    
                    set_horizontal_tabs_for_sides(faces, HalfCorners(CornerType.SLOT, CornerType.SLOT, CornerType.SLOT, CornerType.SLOT))
                    # assert False, "Debug: Top Shape 'Big'"

                case TopShape.TOP_SMALL:
                    faces.top.corners.set_corners(           SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)
                    faces.bottom.corners.set_corners(        SLOT_SLOT, SLOT_SLOT, SLOT_SLOT, SLOT_SLOT)
                    # assert False, "Debug: Top Shape 'Small'"
                    set_horizontal_tabs_for_sides(faces, HalfCorners(CornerType.TAB, CornerType.TAB, CornerType.TAB, CornerType.TAB))
                
                case TopShape.TOP_BOTH:
                    faces.top.corners.set_corners(           SLOT_SLOT, TAB_TAB,   SLOT_SLOT, TAB_TAB)
                    faces.bottom.corners.set_corners(        SLOT_SLOT, TAB_TAB,   SLOT_SLOT, TAB_TAB)
                    set_horizontal_tabs_for_sides(faces, HalfCorners(CornerType.TAB, CornerType.SLOT, CornerType.TAB, CornerType.SLOT))
                    # assert False, "Debug: Top Shape 'Both'"

                case _: 
                    assert False, "Logic error: Unknown top shape"

            def set_vertical_tabs_for_edge(face: BoxMakerCore.BoxFace, top : CornerType, bottom : CornerType, even_horiz_cnt : bool):

                face.corners.top_left    = Corner(top,    face.corners.top_left.horiz)
                face.corners.bottom_left = Corner(bottom, face.corners.bottom_left.horiz)

                if even_horiz_cnt:
                    top    = top.invert()
                    bottom = bottom.invert()

                face.corners.top_right    = Corner(top, face.corners.top_right.horiz)
                face.corners.bottom_right = Corner(bottom, face.corners.bottom_right.horiz)

                if even_horiz_cnt:
                    even = "even"
                else:
                    even = "odd"
                print(f"Vertical Tabs for {self.faces.top.name}::{face.name}::{even}:: top_left::{face.corners.bottom_left.vert.get_corner_name()}:: bottom_left::{face.corners.bottom_left.vert.get_corner_name()}  ")
                
                # return value is the (top, bottom) settings for the next face
                return (top.invert(), bottom.invert())
            
            def set_vertical_tabs_for_sides(top : CornerType, bottom : CornerType)-> None:  
                flip =  (faces.top.corners.top_left.horiz != faces.top.corners.top_right.horiz)
                (top, bottom) = set_vertical_tabs_for_edge(faces.front, top, bottom, False)
                (top, bottom) = set_vertical_tabs_for_edge(faces.right, top, bottom, flip)
                (top, bottom) = set_vertical_tabs_for_edge(faces.back,  top, bottom, False)
                (top, bottom) = set_vertical_tabs_for_edge(faces.left,  top, bottom, flip)
                return
        
            match parms.side_shape:
                case SideShape.SIDE_SYMMETRIC_ODD:    set_vertical_tabs_for_sides(CornerType.TAB,  CornerType.TAB)
                case SideShape.SIDE_SYMMETRIC_EVEN:   set_vertical_tabs_for_sides(CornerType.TAB,  CornerType.SLOT)
                case SideShape.SIDE_ASYMMETRIC_ODD:   set_vertical_tabs_for_sides(CornerType.SLOT, CornerType.TAB)
                case SideShape.SIDE_ASYMMETRIC_EVEN:  set_vertical_tabs_for_sides(CornerType.SLOT, CornerType.SLOT)

                case _: 
                    assert False, "Logic error: Unknown side shape"   

            self.faces.top.check_integrity_of_vert_corners(False, True)
            self.faces.bottom.check_integrity_of_vert_corners(False, True)

            # self.faces.top.check_integrity_of_vert_corners(True, False)
            # self.faces.bottom.check_integrity_of_vert_corners(True, False)
                                                
            self.check_sides_vert_corners(True, False)
            # self.check_sides_vert_corners(False, True)
            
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
            _svg.s += DEFAULT_DOC_TYPE
            svg_start(_svg, width, height)
            title(_svg, "Box Maker SVG Output")
            return
        
        box_svg = self.generate_SVG_SnippetForBox()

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
                group_start(_svg, "box_parts", PathStyles.NULL)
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

global the_core
the_core = BoxMakerCore(None)
    
def createTabbedBoxFrom_CLI_List(cli : list[str]) -> str:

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

    args = None
           
    try: 
        parser = argparse.ArgumentParser()
        args = add_parser_arguments_CLI(parser, cli)
        if args is None:
            sys.exit(0)
        the_core.set_parms(args)

        # Generate SVG string
        return the_core.generate_file_svg(True)
    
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

def allocate_BoxFace(self, name: str) -> BoxMakerCore.BoxFace:
    theFace = self.BoxFace(name)
    return theFace

def allocate_DividerFace(self, name: str) -> BoxMakerCore.DividerFace:
    theFace = self.DividerFace(name, self)
    return theFace
    