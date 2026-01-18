from __future__ import annotations
# other imports or code come afterwards

#! /usr/bin/env python -t
"""
Core BoxMaker functionality - refactored for testability
"""


from doctest import debug
import math
import os
import sys
import argparse
import copy

from enum import IntEnum

from pathlib import Path
from copy import deepcopy
from turtle import left
from typing import List, Tuple, Optional, Dict, Any

from boxmaker_conversions import toRawNumber, toPrettyValue, toPrettyValue

from boxmaker_constants import (
    BoxType, TabSymmetry, TabType, LayoutStyle, KeyDividerType, 
    hAIRLINE_STROKE, NORMAL_STROKE,
    DEFAULT_DOC_TYPE,DEFAULT_KERF,DEFAULT_TAB_WIDTH,DEFAULT_LENGTH,DEFAULT_HEIGHT,
    DEFAULT_UNIT,DEFAULT_STROKE_COLOR,DEFAULT_FILL_COLOR,MIN_DIMENSION,
    DEFAULT_WIDTH,DEFAULT_FIXED_SIZE_TABS,DEFAULT_THICKNESS,MAX_DIMENSION,DEFAULT_DOCUMENT_HEIGHT,DEFAULT_DOCUMENT_WIDTH,
    DEFAULT_SPACE_BETWEEN_Parts,MIN_THICKNESS,MAX_THICKNESS,MIN_TAB_WIDTH,VIEW_MARGINS,RECOMMENDED_MAX_TAB_TO_THICKNESS_RATIO,
    MIN_TAB_TO_THICKNESS_RATIO,MAX_TAB_TO_THICKNESS_RATIO,RECOMMENDED_MIN_TAB_TO_THICKNESS_RATIO,
    stroke_width, adjustLineThickness, get_style, has_debug_messages,
    get_style, PathStyles,
    CornerType, get_corner_string,TAB_TAB, TAB_GAP, GAP_GAP, GAP_TAB,
    show_face_outlines, PathStyles

    )

from boxmaker_exceptions import (
    DimensionError, MaterialError, ValueError, TabSizeError,   
    check_validity_of_SVG_file, check_validity_of_SVG_box,
)

from boxmaker_svg import (
    formatNumeric, rect, group_start, group_end, title, 
    svg_start, svg_end, 
    path_start, path_end, polyline_start, polyline_end, 
    SVG_Point, 
)

from boxmaker_face_edge import (
    FaceElements, rotate
)

kerf = toRawNumber(DEFAULT_KERF, None)
#unit = DEFAULT_UNIT


class Corners():

    def __init__(self):
        """corner types for a face""" 
        self.top_left     = TAB_TAB
        self.top_right    = TAB_TAB
        self.bottom_right = TAB_TAB
        self.bottom_left  = TAB_TAB
        return
    
    def set_corners(self, top_left : CornerType, top_right : CornerType, bottom_right : CornerType, bottom_left : CornerType):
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

    # def getRawValue(value) -> float:
    #     return toRawNumber(value, DEFAULT_UNIT)
    def getRawValue(value) -> float:
        return value

    parser.add_argument(cmdPrefix + "unit",         type=str, default=DEFAULT_UNIT, help="Measure Unit (px, mm, cm, in)")

    parser.add_argument(cmdPrefix + "length",       type=str, default=getRawValue(DEFAULT_LENGTH), help="Length of box (px, mm, cm, in)")
    parser.add_argument(cmdPrefix + "width",        type=str, default=getRawValue(DEFAULT_WIDTH), help="Width of box")
    parser.add_argument(cmdPrefix + "height",       type=str, default=getRawValue(DEFAULT_HEIGHT), help="Height of box")
    parser.add_argument(cmdPrefix + "thickness",    type=str, default=getRawValue(DEFAULT_THICKNESS), help="Material thickness")
    parser.add_argument(cmdPrefix + "kerf",         type=str, default=getRawValue(DEFAULT_KERF), help="Kerf width", )
    parser.add_argument(cmdPrefix + "spacing",      type=str, default=DEFAULT_SPACE_BETWEEN_Parts, help="Space Between Parts")
    parser.add_argument(cmdPrefix + "tab",          type=str, default=getRawValue(DEFAULT_TAB_WIDTH), help="Tab width")
    parser.add_argument(cmdPrefix + "dimpleheight", type=str, default=getRawValue(0), help="Dimple Height")
    parser.add_argument(cmdPrefix + "dimplelength", type=str, default=getRawValue(0), help="Dimple Width")

    parser.add_argument(cmdPrefix + "style",        type=int, choices=[
                LayoutStyle.SEPARATED, 
                 LayoutStyle.NESTED, 
                 LayoutStyle.COMPACT
                 ], 
        default=LayoutStyle.SEPARATED, help="Layout style")
    
    parser.add_argument(cmdPrefix + "inside",       type=int, default=0, help="Int or Ext Dimension")
    parser.add_argument(cmdPrefix + "boxtype",      type=int, choices=[
                BoxType.FULL_BOX, BoxType.NO_TOP, 
                 BoxType.TWO_SIDES_OPEN, 
                 BoxType.THREE_SIDES_OPEN, 
                 BoxType.OPPOSITE_ENDS_OPEN,
                 BoxType.TWO_PANELS_ONLY
                 ],
        default=BoxType.FULL_BOX, help="Select which sides of box to create")
    
    parser.add_argument(cmdPrefix + "tabtype",      type=int, choices=[
                TabType.LASER, 
                TabType.CNC], 
        default=TabType.LASER, help="Tab type: regular or dogbone")
    parser.add_argument(cmdPrefix + "div_l",        type=int, default=0, help="Dividers (Length axis)")
    parser.add_argument(cmdPrefix + "div_w",        type=int, default=0, help="Dividers (Width axis)")
    parser.add_argument(cmdPrefix + "div_h",        type=int, default=0, help="Dividers (Height axis)")
    parser.add_argument(cmdPrefix + "keydiv",       type=int, choices=[
                KeyDividerType.WALLS_AND_FLOOR,
                KeyDividerType.FLOOR_ONLY,
                KeyDividerType.WALLS_ONLY,
                KeyDividerType.NONE
                ], 
        default=KeyDividerType.WALLS_AND_FLOOR, help="Key dividers into walls/floor")
    
#     if cmdPrefix == '--':
#         parser.add_argument('--output', '-o', type = str, default='box.svg', help = 'Output SVG file')
#     else:
#         parser.add_argument('-output', '-o', type = str, default='box.svg', help = 'Output SVG file')
    return

def format_coord(valueX: float, valueY: float) -> str:
    """formatted string value for a co-ordinate"""
    return f"{formatNumeric(valueX)},{formatNumeric(valueY)}"

class BoxMakerCore:
    """Core logic for generating tabbed box SVG files"""


    def initializeplace_face_at(self) -> None:
        """Initialize min/max box extents for placing faces and calculating bounds of SVG path"""
        self.min_X = float("inf")
        self.min_Y = float("inf")
        self.max_X = float("-inf")
        self.max_Y = float("-inf")
        return

    class Parms:
        def initializeParameterDefaults(self, units: str) -> None:
            """Initialize parameters to default"""

            def toRawValue(value) -> float:
                return toRawNumber(value, units)

            self.unit = units
            self.length = toRawValue(DEFAULT_LENGTH)
            self.width = toRawValue(DEFAULT_WIDTH)
            self.height = toRawValue(DEFAULT_HEIGHT)
            self.tab = toRawValue(DEFAULT_TAB_WIDTH)
            self.thickness = toRawValue(DEFAULT_THICKNESS)
            self.kerf = toRawValue(DEFAULT_KERF)
            self.spacing = DEFAULT_SPACE_BETWEEN_Parts
            self.dimpleheight = toRawValue(0)
            self.dimplelength = toRawValue(0)

            self.fixedSizeTabs = False
            self.hairline = False
            self.inside = False
            self.div_l = 0
            self.div_w = 0
            self.div_h = 0
            self.tabsymmetry = TabSymmetry.XY_SYMMETRIC
            self.tabtype = TabType.LASER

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

        self.initializeplace_face_at()
        self.parms.marginsInPixels = VIEW_MARGINS
        return

    def __init__(self) -> None:
        """Initialize default values using constants"""
        self.initializeParameterDefaults("mm")

        # Create 'BoxFace' for each side and divider

        self.front     = self.getBoxFace("front")
        self.back      = self.getBoxFace("back")
        self.divLength = self.getBoxFace("divL")

        self.left      = self.getBoxFace("left")
        self.right     = self.getBoxFace("right")
        self.divWidth  = self.getBoxFace("divW")

        self.top       = self.getBoxFace("top")
        self.bottom    = self.getBoxFace("bottom")
        self.divHeight = self.getBoxFace("divH")
        return

    def get_space_between_faces(self) -> float:
        """returns the space between faces"""
        return self.parms.spacing + 2 * self.parms.kerf

    def get_uunit_value(self, value) -> float:
        return toRawNumber(value, self.parms.unit)
    
    class Side:
        """Generates the path for one edge of a box face or for the tab holes for a divider"""

        def __init__(
            self,
            group_id: str,
            root,
            startOffset,
            endOffset,
            tabVec,
            prevTab,
            length,
            direction,
            isTab: int,
            isDivider: int,
            numDividers: int,
            dividerSpacing,
        ):
            self.group_id = group_id
            self.root = root
            self.startOffset = startOffset
            self.endOffset = endOffset
            self.tabVec = tabVec
            self.prevTab = prevTab
            self.length = length
            self.direction = direction
            self.isTab = isTab
            self.isDivider = isDivider
            self.numDividers = numDividers
            self.calculateSide()
            return

        def formatFloat(self, value: float) -> str:
            formatted = f"{float:.5}"
            return formatted

        def dimple_str(self, tabVector, vectorX, vectorY, dirX, dirY, dirxN, diryN, ddir, isTab):
            ds = ""
            if not isTab:
                ddir = -ddir
            if self.dimpleheight > 0 and tabVector != 0:
                if tabVector > 0:
                    dimpleStart = (
                        tabVector - self.parms.dimplelength
                    ) / 2 - self.parms.dimpleheight
                    tabSgn = 1
                else:
                    dimpleStart = (
                        tabVector + self.parms.dimpleLength
                    ) / 2 + self.dimpleheight
                    tabSgn = -1
                Vxd = vectorX + dirxN * dimpleStart
                Vyd = vectorY + diryN * dimpleStart
                ds += "L " + str(Vxd) + "," + str(Vyd) + " "
                Vxd = Vxd + (tabSgn * dirxN - ddir * dirX) * self.parms.dimpleheight
                Vyd = Vyd + (tabSgn * diryN - ddir * dirY) * self.parms.dimpleheight
                ds += "L " + str(Vxd) + "," + str(Vyd) + " "
                Vxd = Vxd + tabSgn * dirxN * self.dimplelength
                Vyd = Vyd + tabSgn * diryN * self.dimplelength
                ds += "L " + str(Vxd) + "," + str(Vyd) + " "
                Vxd = Vxd + (tabSgn * dirxN + ddir * dirX) * self.parms.dimpleheight
                Vyd = Vyd + (tabSgn * diryN + ddir * dirY) * self.parms.dimpleheight
                ds += "L " + str(Vxd) + "," + str(Vyd) + " "
            return ds

        def get_line_path(self, XYstring) -> Dict[str, Any]:
            """Return path data for a line"""

            return {"type": "path", "data": XYstring, "style": get_style(PathStyles.EDGE_LINES)}

        def get_circle_path(self, r, c):
            """Return path data for a circle"""
            (cx, cy) = c
            self.log("putting circle at (%d,%d)" % (cx, cy))
            return {"type": "circle", "cx": cx, "cy": cy, "r": r, "style": get_style(PathStyles.EDGE_LINES)}

        def calculateSide(self):
            try:
                rootX, rootY = self.root
                startOffsetX, startOffsetY = self.startOffset
                endOffsetX, endOffsetY = self.endOffset
                dirX, dirY = self.direction
                notTab = 0 if self.isTab else 1

                match (self.parms.tabsymmetry):
                    case TabSymmetry.ROTATE_SYMMETRIC:  # waffle-block style rotationally symmetric tabs
                        divisions = int((self.parms.length - 2 * stroke_width) / self.parms.tab)
                        if divisions % 2:
                            divisions += 1  # make divs even
                        divisions = float(divisions)
                        tabs = divisions / 2  # tabs for side
                        tabWidth = (self.parms.length - 2 * stroke_width) / divisions
                        gapWidth = tabWidth

                    case TabSymmetry.XY_SYMMETRIC:  # x-y symmetric tabs
                        divisions = int(self.parms.length / self.parms.tab)
                        if not divisions % 2:
                            divisions -= 1  # make divs odd
                        divisions = float(divisions)
                        tabs = (divisions - 1) / 2  # tabs for side
                        if self.parms.fixedSizeTabs:
                            tabWidth = self.parms.length / divisions
                            gapWidth = tabWidth
                        else:
                            tabWidth = self.parms.tab
                            gapWidth = (self.parms.length - tabs * self.parms.tab) / (divisions - tabs)
                    case _:
                        raise ValueError("Invalid tabsymmetry value")

                if divisions <= 0:
                    raise DimensionError("The dimensions are too small to support tabs with the given tab size.")

                if self.isTab:  # kerf correction
                    gapWidth -= self.kerf
                    tabWidth += self.kerf
                    first = self.halfkerf
                else:
                    gapWidth += self.kerf
                    tabWidth -= self.kerf
                    first = -self.halfkerf

                firstholelenX = 0
                firstholelenY = 0
                s = []
                h = []
                firstVec = 0
                secondVec = self.tabVec
                dividerEdgeOffsetX = dividerEdgeOffsetY = stroke_width
                notDirX = 0 if dirX else 1  # used to select operation on x or y
                notDirY = 0 if dirY else 1

                match (self.tabsymmetry):
                    case TabSymmetry.ROTATE_SYMMETRIC:
                        dividerEdgeOffsetX = dirX * stroke_width
                        vectorX = rootX + (0 if dirX and self.prevTab else startOffsetX * stroke_width)
                        vectorY = rootY + (0 if dirY and self.prevTab else startOffsetY * stroke_width)
                        s = self.moveTo(vectorX, vectorY)
                        vectorX = (rootX + (startOffsetX if startOffsetX else dirX) * stroke_width)
                        vectorY = (rootY + (startOffsetY if startOffsetY else dirY) * stroke_width)
                        if notDirX and self.tabVec:
                            endOffsetX = 0
                        if notDirY and self.tabVec:
                            endOffsetY = 0

                    case TabSymmetry.XY_SYMMETRIC:
                        (vectorX, vectorY) = (rootX + startOffsetX * stroke_width, rootY + startOffsetY * stroke_width)
                        dividerEdgeOffsetX = dirY * stroke_width
                        dividerEdgeOffsetY = dirX * stroke_width
                        s = self.moveTo(vectorX, vectorY)
                        if notDirX:
                            vectorY = rootY  # set correct line start for tab generation
                        if notDirY:
                            vectorX = rootX

                    case _:
                        raise ValueError("Invalid tabsymmetry value")

                # generate line as tab or hole using various parameters
                for tabDivision in range(1, int(divisions)):
                    try:
                        if (
                            ((tabDivision % 2) ^ (not self.isTab))
                            and self.numDividers > 0
                            and not self.isDivider
                        ):  # draw holes for divider tabs to key into side walls
                            w = gapWidth if self.isTab else tabWidth
                            if (tabDivision == 1) and (
                                self.tabsymmetry == TabSymmetry.XY_SYMMETRIC
                            ):
                                w -= startOffsetX * stroke_width
                            holeLenX = dirX * w + notDirX * firstVec + first * dirX
                            holeLenY = dirY * w + notDirY * firstVec + first * dirY
                            if first:
                                firstholelenX = holeLenX
                                firstholelenY = holeLenY
                            try:
                                for dividerNumber in range(
                                    1, int(self.numDividers) + 1
                                ):
                                    Dx = (
                                        vectorX
                                        + -dirY * self.dividerSpacing * dividerNumber
                                        + notDirX * self.halfkerf
                                        + dirX * self.dogbone * self.halfkerf
                                        - self.dogbone * first * dirX
                                    )
                                    Dy = (
                                        vectorY
                                        + dirX * self.dividerSpacing * dividerNumber
                                        - notDirY * self.halfkerf
                                        + dirY * self.dogbone * self.halfkerf
                                        - self.dogbone * first * dirY
                                    )
                                    if (tabDivision == 1) and (self.tabsymmetry == TabSymmetry.XY_SYMMETRIC):
                                        Dx += startOffsetX * stroke_width
                                    h = self.moveTo(Dx, Dy)
                                    Dx = Dx + holeLenX
                                    Dy = Dy + holeLenY
                                    h += self.lineTo(Dx, Dy)
                                    Dx = Dx + notDirX * (secondVec - kerf)
                                    Dy = Dy + notDirY * (secondVec + kerf)
                                    h += self.lineTo(Dx, Dy)
                                    Dx = Dx - holeLenX
                                    Dy = Dy - holeLenY
                                    h += self.lineTo(Dx, Dy)
                                    Dx = Dx - notDirX * (secondVec - kerf)
                                    Dy = Dy - notDirY * (secondVec + kerf)
                                    h += self.lineTo(Dx, Dy)
                                    self.paths.append(self.get_line_path(h))
                            except Exception as e:
                                print(f"Error 'C' in draw_line: {e}")

                        if tabDivision % 2:
                            if (
                                tabDivision == 1
                                and self.numDividers > 0
                                and self.isDivider
                            ):  # draw slots for dividers to slot into each other
                                for dividerNumber in range(
                                    1, int(self.numDividers) + 1
                                ):
                                    Dx = (
                                        vectorX
                                        + -dirY * self.dividerSpacing * dividerNumber
                                        - self.dividerEdgeOffsetX
                                        + notDirX * self.halfkerf
                                    )
                                    Dy = (
                                        vectorY
                                        + dirX * self.dividerSpacing * dividerNumber
                                        - self.dividerEdgeOffsetY
                                        + notDirY * self.halfkerf
                                    )
                                    h = self.moveTo(Dx, Dy)
                                    Dx = Dx + dirX * (first + self.length / 2)
                                    Dy = Dy + dirY * (first + self.length / 2)
                                    h += self.lineTo(Dx, Dy)
                                    Dx = Dx + notDirX * (stroke_width - kerf)
                                    Dy = Dy + notDirY * (stroke_width - kerf)
                                    h += self.lineTo(Dx, Dy)
                                    Dx = Dx - dirX * (first + self.length / 2)
                                    Dy = Dy - dirY * (first + self.length / 2)
                                    h += self.lineTo(Dx, Dy)
                                    Dx = Dx - notDirX * (stroke_width - self.kerf)
                                    Dy = Dy - notDirY * (stroke_width - self.kerf)
                                    h += self.lineTo(Dx, Dy)
                                    self.paths.append(self.get_line_path(h))

                            # draw the gap
                            vectorX += (
                                dirX
                                * (
                                    gapWidth
                                    + (self.isTab & self.dogbone & 1 ^ 0x1) * first
                                    + self.dogbone * self.kerf * self.isTab
                                )
                                + notDirX * firstVec
                            )
                            vectorY += (
                                dirY
                                * (
                                    gapWidth
                                    + (self.isTab & self.dogbone & 1 ^ 0x1) * first
                                    + self.dogbone *self. kerf * self.isTab
                                )
                                + notDirY * firstVec
                            )
                            s += self.lineTo(vectorX, vectorY)
                            if self.dogbone and self.isTab:
                                vectorX -= dirX * self.halfkerf
                                vectorY -= dirY * self.halfkerf
                                s += self.lineTo(vectorX, vectorY)
                            # draw the starting edge of the tab
                            s += self.dimple_str(
                                secondVec,        vectorX,        vectorY,        dirX,        dirY,        notDirX,        notDirY,        1,        self.isTab,    )
                            vectorX += notDirX * secondVec
                            vectorY += notDirY * secondVec
                            s += self.lineTo(vectorX, vectorY)
                            if self.dogbone and notTab:
                                vectorX -= dirX * self.halfkerf
                                vectorY -= dirY * self.halfkerf
                                s += self.lineTo(vectorX, vectorY)
                        else:
                            # draw the tab
                            vectorX += (
                                dirX * (tabWidth + self.dogbone * self.kerf * notTab)
                                + notDirX * firstVec
                            )
                            vectorY += (
                                dirY * (tabWidth + self.dogbone * self.kerf * notTab)
                                + notDirY * firstVec
                            )
                            s += self.lineTo(vectorX, vectorY)
                            if self.dogbone and notTab:
                                vectorX -= dirX * self.halfkerf
                                vectorY -= dirY * self.halfkerf
                                s += self.lineTo(vectorX, vectorY)
                            # draw the ending edge of the tab
                            s += self.dimple_str(
                                secondVec,        vectorX,        vectorY,        dirX,        dirY,        notDirX,        notDirY,        -1,        self.isTab)
                            vectorX += notDirX * secondVec
                            vectorY += notDirY * secondVec
                            s += self.lineTo(vectorX, vectorY)
                            if self.dogbone and self.isTab:
                                vectorX -= dirX * self.halfkerf
                                vectorY -= dirY * self.halfkerf
                                s += self.lineTo(vectorX, vectorY)
                        (secondVec, firstVec) = (-secondVec, -firstVec)  # swap tab direction
                        first = 0

                    except Exception as e:
                        print(f"Error 'D' in draw_line: {e}")

                # finish the line off
                s += self.lineTo(
                    rootX + endOffsetX * stroke_width + dirX * self.length,      rootY + endOffsetY * stroke_width + dirY * self.length,  )

                if (
                    self.isTab
                    and self.numDividers > 0
                    and self.tabsymmetry == 0
                    and not self.isDivider
                ):  # draw last for divider joints in side walls
                    for dividerNumber in range(1, int(self.numDividers) + 1):
                        Dx = (
                            vectorX
                            + -dirY * self.dividerSpacing * dividerNumber
                            + notDirX * self.halfkerf
                            + dirX * self.dogbone * self.halfkerf
                            - self.dogbone * first * dirX
                        )
                        Dy = (
                            vectorY
                            + dirX * self.dividerSpacing * dividerNumber
                            - dividerEdgeOffsetY
                            + notDirY * self.halfkerf
                        )
                        h = self.moveTo(Dx, Dy)
                        Dx = Dx + firstholelenX
                        Dy = Dy + firstholelenY
                        h += self.lineTo(Dx, Dy)
                        Dx = Dx + notDirX * (stroke_width - kerf)
                        Dy = Dy + notDirY * (stroke_width - kerf)
                        h += self.lineTo(Dx, Dy)
                        Dx = Dx - firstholelenX
                        Dy = Dy - firstholelenY
                        h += self.lineTo(Dx, Dy)
                        Dx = Dx - notDirX * (stroke_width - kerf)
                        Dy = Dy - notDirY * (stroke_width - kerf)
                        h += self.lineTo(Dx, Dy)
                        self.paths.append(self.get_line_path(h))

                self.paths.append(self.get_line_path(s))
                return s

            except Exception as e:
                print(f"Error in draw_line: {e}")

    class BasePath:
        def __init__(self, elementType: str):
            #super().__init()
            self.childPaths = []
            self.style = get_style(PathStyles.EDGE_LINES)
            self._elementType = elementType
            self._SVG = None
            self.points = []
            return

        def addPoint(self, point: SVG_Point):
            if isinstance(point, SVG_Point):
                self.points.append(point)
                return
            if isinstance(point, tuple) and len(point) == 2:
                if isinstance(point[0], int | float) and isinstance(point[1], int | float):
                    self.points.append(SVG_Point(point[0], point[1]))
                    return
            raise Exception(f"Software Error '{point}'' is not a valid 'SVG_Point'")      

        def emitSVG(self, SVGstring: str):
            """Emit SVG code in 'XML' format"""
  
            self._SVG.append(SVGstring)
            return

        def closePath(self):
            closeElement = f"</{self._elementType}>"
            self.emitSVG(closeElement, self._indent)
            return

        def generateSingleSVGPath(self):
            raise ValueError("Software error. Unimplemented 'generateSingleSVGPath' class function")
            return

        def closeOneSVGPath(self):
            raise ValueError("Software error. Unimplemented 'closeOneSVGPath' class function")
            return

        def closeOneSVGPath(self):
            self.closePath(self, "polyline")
            return

        def generateSVG(self):
            self.generateSVGOnePath()
            for index, path in enumerate(self.childPaths):
                path.generateSVG()
            self.closeOneSVGPath()
            return

        def addChildPath(self, child: object):
            self.childPaths.append(child)
            return

    class GroupPath(BasePath):
        """Class to hold SVG 'group' element"""

        def __init__(self):
            super().__init__("group")
            return

    class BoxFace(GroupPath):
        """class to hold definition of one face (sides or dividers) of a box definition"""

        def __init__(self, name: str, theBox: BoxMakerCore) -> None:
            super().__init__()
            self._name = name
            self._theBox = theBox

            # link the four edges of the face to the coresponding 'BoxFace'
            self._faceTop  = None
            self._faceRight = None
            self._faceBottom = None
            self._faceLeft = None

            self._hasface = False
            self._length = 0
            self._width = 0
            self._numbOfDividers = 0
            self._isDivider = False
            self.corners = Corners()
            return
    
        def get_start_corner(self, other) -> CornerType:
            if (self._faceTop == other):     return self.corners.top_left
            if (self._faceLeft == other):    return self.corners.top_right
            if (self._faceBottom == other):  return self.corners.bottom_right
            if (self._faceRight == other):   return self.corners.bottom_left
            return None
        
        def get_end_corner(self, other) -> CornerType:
            if (self._faceTop == other):    return self.corners.top_right
            if (self._faceLeft == other):   return self.corners.bottom_right
            if (self._faceRight == other):  return self.corners.top_left
            if (self._faceBottom == other): return self.corners.bottom_left
            return None
        
        def _check_corner_integrity(self, other):

            # check back linkage

            if (self._faceTop == other):         found = True
            elif (self._faceLeft == other):      found = True
            elif (self._faceRight == other):     found = True
            elif (self._faceBottom == other):    found = True
            else:                                found = False
            if (not found):
                print (f"Face {self._name} and {other._name} has bad linkage 1")
                return
            
            if (other._faceTop == self):         found = True
            elif (other._faceLeft == self):      found = True
            elif (other._faceRight == self):     found = True
            elif (other._faceBottom == self):    found = True
            else:                                found = False
            if (not found):
                print (f"Face {self._name} and {other._name} has bad linkage 2")
                return
            
            # check that matching corner has opposing value
            
            start_this = self.get_start_corner(other)
            end_this = self.get_end_corner(other)
           
            start_other = other.get_end_corner(self)
            end_other = other.get_start_corner(self)
            
            # valid = (start_this.horiz != end_other.horiz) and (end_this.horiz != start_other.horiz)
            valid = (start_this.vert != end_other.vert) and (end_this.vert != start_other.vert)
            if (not valid and False):
                print (f"Face {self._name} and {other._name} has bad start corner integrity")
                print (f"Edge for {self._name} and {other._name} has "
                        + f"'{get_corner_string(start_this)}, {get_corner_string(end_this)}'  "
                        + f"'{get_corner_string(start_other)}, {get_corner_string(end_other)}'")

            return valid 
        
        def check_integrity_of_corners(self):
   
            self._check_corner_integrity(self._faceLeft)
            self._check_corner_integrity(self._faceBottom)
            self._check_corner_integrity(self._faceRight)
            self._check_corner_integrity(self._faceTop)
            return

        def _get_line_style(self) -> str:  return get_style(PathStyles.EDGE_LINES)
            
        def _get_hole_style(self) -> str:  return get_style(PathStyles.HOLES)
            
        def _get_text_style(self) -> str:  return get_style(PathStyles.TEXT)

        def initializePositionToOrigin(self) -> None:
            self._xPos = 0
            self._yPos = 0
            self._rotation = 0
            return
            
        def place_face_at(self, xTop: float , yTop : float, angle : float) -> str:
            """place the face at specified location in the generated SVG"""
            
            _face_elements = FaceElements(self._theBox)
            self.initializePositionToOrigin()

            [xTopLeft, yTopLeft, width, height] = self.get_face_coord_after_rotation(angle)

            print(f"Place face '{self._name}' at {formatNumeric(xTop)}, {formatNumeric(yTop)}, size ({formatNumeric(width)}, {formatNumeric(height)}), angle {formatNumeric(angle)})")
            _face_svg = self.build_at(_face_elements, 0, 0, 0)
            
            # rotate about angle with top-left at (0, 0)
            _face_elements._transform.setup(0, 0, angle)
            offsets = _face_elements._transform_point(width, height)
            (x1, y1) = rotate(width, height, angle)
            assert (offsets.x == x1) and (offsets.y == y1), "Bad Calculation"

            # print(f"Transform  to {formatNumeric(0)}, {formatNumeric(0)}, angle {angle}")
            self._rotation = angle
            _face_elements.transform_all_elements(xTop - xTopLeft, yTop - yTopLeft, angle)
            
            # integrity checks
            assert (width >= 0),  f"Face '{self._name}' width '{toPrettyValue(width, self.parms._theBox.parms.unit)}' must be non-negative"
            assert (height >= 0), f"Face '{self._name}' height '{toPrettyValue(height, self._theBox.parms.unit)}' must be non-negative"

            self._theBox.min_X = min(self._theBox.min_X, xTop)
            self._theBox.min_Y = min(self._theBox.min_Y, yTop)
            self._theBox.max_X = max(self._theBox.max_X, xTop + width)
            self._theBox.max_Y = max(self._theBox.max_Y, yTop + height)
            return self.generate_svg(_face_elements)
    
        def draw_face_edge(self, _path : FaceElements, x : float, y : float, angle_face : float, other : object, 
                        angle_edge : float, side_length : float, start : CornerType, end : CornerType,
                        text_style : str, line_style : str, hole_style : str):
            """
            Draw one edge of one of the six rectangular faces (front | back | left | right | top | bottom) 
            of the box. 
            
            The edge ia  "square wave' of tabs and gaps on the edge of the face.

            :param x:             x position for transform
            :param y:             y position for transform
            :param has_face:      bool indicating both face and "linked" face exist, i.e. tabs are required
            :param side_length:   length of the side
            :param angle:         rotation angle
            :param start:         CornerType of edge start
            :Param end:           CornerType of edge end
            """

            self._other = other

            _path._transform.setup(x, y, angle_edge)
            _path._draw_face_edge_outline(self._name, other._name, side_length, start, end)
            _path._draw_face_edge_name(other._name, side_length, angle_edge, self._theBox.parms.thickness, text_style)
            return
      
        def build_at(self, _face_elements : FaceElements, xTop : float, yTop : float, angle : float) -> None:      

            unit = self._theBox.parms.unit

            def formatUuint(value: float | int) -> str:
                strValue = toPrettyValue(value, unit, unit)
                return str(strValue)

            # draw the four side of the face. 
            _line_style = self._get_line_style()
            _hole_style = self._get_hole_style()
            _text_style = self._get_text_style()

            # Create elements with face located at (0, 0)

            left   = 0 # xTop
            top    = 0 # 
            left   = xTop
            top    = yTop
            right  = left + self._length
            bottom = top + self._width

            _face_elements._draw_face_name(self._name, (left + right) / 2, (top + bottom) / 2, 0, _text_style)            
            _face_elements._draw_face_location(self._name, xTop, yTop, self._length, self._width, angle, _text_style)
         
            def flip(corner : CornerType) -> CornerType: return CornerType(corner.horiz, corner.vert)

            self.draw_face_edge(_face_elements, left,  top,    angle, self._faceTop,      0, self._length, self.corners.top_left,           self.corners.top_right,          _text_style, _line_style, _hole_style)
            self.draw_face_edge(_face_elements, right, top,    angle, self._faceRight,   90, self._width,  flip(self.corners.top_right),    flip(self.corners.bottom_right), _text_style, _line_style, _hole_style)
            self.draw_face_edge(_face_elements, right, bottom, angle, self._faceBottom, 180, self._length, self.corners.bottom_right,       self.corners.bottom_left,        _text_style, _line_style, _hole_style)
            self.draw_face_edge(_face_elements, left,  bottom, angle, self._faceLeft,   270, self._width,  flip(self.corners.bottom_left),  flip(self.corners.top_left),     _text_style, _line_style, _hole_style)
            
            if show_face_outlines:
                # draw a unfilled rectangle around the face
                _face_elements.draw_face_outline(xTop, yTop, angle, self._width, self._length) 
            
            if self._faceRight.parm.num:
                pass
            return
        
        def generate_svg(self, _face_elements : FaceElements) -> str:
            svg = ""
            svg += group_start(self._name)

            _points = _face_elements.edge_points.generate_points_for_polyline()
            svg += polyline_start(_points, get_style(PathStyles.EDGE_LINES))
            svg += polyline_end()

            # draw any text blocks
            for index, text_block in enumerate(_face_elements.text_blocks):
                svg += text_block.generate_SVG()

            if show_face_outlines:
                # draw a unfilled rectangle around the face                      
                _points = _face_elements.outline_points.generate_points_for_polyline()
                style_str = get_style(PathStyles.OUTLINE)
                svg += polyline_start(_points, get_style(PathStyles.OUTLINE))
                svg += polyline_end()  
                 
            svg += group_end()
            return svg 
           
        def getNumberOfDividersForAxis(self) -> int:
            """gets the number of dividers for this box axis (length, width, height)"""
            return self._numbOfDividers

        def getHorizAndVerticalDividers(self) -> tuple[int, int]:
            horizCount = self._faceLeft.getNumberOfDividersForAxis()
            vertCount = self._faceTop.getNumberOfDividersForAxis()
            return [horizCount, vertCount]

        def setBoxFace(self, faceTop: object, faceRight: 
                object, faceBottom: object, faceLeft: object,
                length: float, width: float, hasFace: bool,
                isDivider: bool, numbOfDividers: int) -> None:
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
            self._numbOfDividers = numbOfDividers
            self._isDivider = isDivider  # if (isDivider): a interior divider face else: one of six sides (top, bottom, left, right, front, back)
            self._hasface = hasFace

            self._xPos = 0.0
            self._yPos = 0.0
            self._rotation = 0.0
            self.corners = Corners()
            return

        def get_face_coord_after_rotation(self, rotation) -> tuple[float, float, float, float]:
            #return rotate(self._length + kerf, self._width + kerf, self._rotation)
            # Note: does not include kerf!!!

            match (rotation):
                #                     ................... aftter rotation ...................
                #                     .......... top left ..........  .... length & width ....
                case   0:     return [0,              0,              self._length, self._width]
                case  90:     return [- self._width,  0,              self._width,  self._length]
                case 180:     return [- self._length, - self._width,  self._length, self._width]
                case 270:     return [0,              - self._length, self._width,  self._length]
                case   _:     AssertionError("Bad software")

        def get_face_width_after_rotation(self, rotation : float) -> float:
            return abs(self.get_face_coord_after_rotation(rotation)[2])

        def get_face_height_after_rotation(self, rotation : float) -> float:
            return abs(self.get_face_coord_after_rotation(rotation)[3])
      
        def calculateTabGapWidth(self, sideLength: float) -> tuple[int, float, float]:
            """Calculate Number of tabs on an edge and their spacing

            Used in computing tabs along the face edges and for generating slots in sides for divider tabs
            """

            divisions = int(self.length / self._theBox.parms.tab)
            match (self._theBox.parms.tabsymmetry):
                case TabSymmetry.ROTATE_SYMMETRIC:  # waffle-block style rotationally symmetric tabs
                    if divisions % 2:
                        # divisions += 1    # make divs even. BUG in original code (increment vs decrement). Could make tab too small
                        divisions -= 1  # make divs even

                case TabSymmetry.XY_SYMMETRIC:
                    if not divisions % 2:
                        divisions -= 1  # make divs odd
                case _:
                    raise ValueError("Invalid tabsymmetry value")

            if divisions < 3:
                raise DimensionError(
                    f"Side length '{toPrettyValue(self._length, self.parms.unit, self._theBox.parms.unit)}'"
                    + f" is too small to support tabs with size "
                    + f"'{toPrettyValue(self._theBox.length, self._theBox.parms.unit, self._theBox.parms.unit)}'"
                )

            if self._theBox.parms.fixedSizeTabs:
                # size of first and last gap are adjusted. Other gaps are 'self._theBox.parms.tabWidth'
                gapWidth = self._theBox.parms.tab
                firstLastGapWidth = (self._length - (gapWidth * divisions)) / 2
            else:
                # gaps are adjusted to make them all uniform
                gapWidth = self._length / self._theBox.parms.tab
                firstLastGapWidth = gapWidth

            result = [divisions, gapWidth, firstLastGapWidth]
            return result

        def generateSVG(self):
            return

    class polyLinePath(BasePath):

        def __init__(self, elementType: str):
            super().__init__(elementType)
            self.points = []
            return

        def generateSingleSVGPath(self):
            raise ValueError(
                "Software error. Unimplemented 'generateSingleSVGPath' class function"
            )
            return

        def addPoint(self, point: tuple[float, float]):
            self.points.append(point)
            return

        def createPolygon(self):
            return

    def getBoxFace(self, name: str) -> BoxFace:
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
                temp = f"{toRawNumber(value, self):10.1f}"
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

        def getRawValue(value) -> float:
            # inputValue = getattr(self, key, value)
            number = toRawNumber(value, unit)
            if value == number:
                return value
            else:
                return number

        parser = argparse.ArgumentParser(description = "Generate tabbed box SVG files")
        add_parser_arguments_CLI(parser, "")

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

        self.parms.inside = self.parms.inside

        self.parms.style = self.parms.style
        self.parms.boxtype = self.parms.boxtype
        self.parms.tabtype = self.parms.tabtype
        self.parms.div_l = self.parms.div_l
        self.parms.div_w = self.parms.div_w
        self.parms.keydiv = self.parms.keydiv
        self.parms.inside = True if self.parms.inside else False

        # 0 = output file name

        # self.prettyPrintParms(kwargs)
        return

    def set_parameters(self):
        pass

    def toFormattedValue(self, value) -> str:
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
                    
        # check each dimension to make sure it isis in range 'MIN < sideLength < MAX'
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

    def generate_box_SVG(self) -> str:
        """Main function to generate the box geometry

        Return is string of SVG commands for the box. It does not include the
        SVG header code for the file

        Raises:
            DimensionError: If box dimensions are invalid
            MaterialError:  If material thickness is invalid
            TabSizeError:   If tab size configuration is invalid

        Box geometry includes svg code for each of the rectangular shaped faces
        of the block
        """

        # try:
        self.convert_to_universal_units()
        # Validate input parameters first
        self._validate_dimensions()

        try:
            # Setup global variables (converted from original)
            halfkerf = kerf / 2

            if self.parms.tabtype == TabType.CNC:
                self.dogbone = 1
            else:
                self.dogbone = 0

            self.keydivwalls = (
                0
                if self.parms.keydiv == KeyDividerType.NONE
                or self.parms.keydiv == KeyDividerType.WALLS_ONLY
                else 1
            )
            self.keydivfloor = (
                0
                if self.parms.keydiv == KeyDividerType.NONE
                or self.parms.keydiv == KeyDividerType.FLOOR_ONLY
                else 1
            )

            # Set line thickness based on bool flag
            adjustLineThickness(self.parms.hairline)

            # Get dimensions
            # X = self.parms.length + kerf
            # Y = self.parms.width + kerf
            # Z = self.parms.height + kerf 
            X = self.parms.length
            Y = self.parms.width
            Z = self.parms.height

            if (self.parms.inside):  # if inside dimension selected correct values to outside dimension
                # This is wrong???? material thickness or line_thickness??????
                X += self.parms.thickness * 2
                Y += self.parms.thickness * 2
                Z += (self.parms.thickness * 2)  # Note: Validation is now handled by _validate_dimensions()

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

            #                          ................adjoining faces...............  ..dimensions..
            #                          faceTop,     faceRight,  faceBottom,  faceLeft, length, width, hasFace,  isDivider, numbOfDividers

            self.top.setBoxFace(        self.back,  self.right, self.front,  self.left,  X,  Y,     hasTop,     False,  self.parms.div_h,)
            self.bottom.setBoxFace(     self.front, self.left,  self.back,   self.right, X,  Y,     hasBottom,  False,  self.parms.div_h,)
            self.divHeight.setBoxFace(  self.back,  self.right, self.front,  self.left,  X,  Y,     True,       True,   self.parms.div_h,)

            self.front.setBoxFace(      self.top,   self.right, self.bottom, self.left,  X,  Z,     hasFront,   False,  self.parms.div_l,)
            self.back.setBoxFace(       self.top,   self.left,  self.bottom, self.right, X,  Z,     hasBack,    False,  self.parms.div_l,)
            self.divLength.setBoxFace(  self.top,   self.right, self.bottom, self.left,  X,  Z,     True,       True,   self.parms.div_l,)

            self.left.setBoxFace(       self.top,   self.front, self.bottom, self.back,  Y,  Z,     hasLeft,    False,  self.parms.div_w,)
            self.right.setBoxFace(      self.top,   self.back,  self.bottom, self.front, Y,  Z,     hasRight,   False,  self.parms.div_w,)
            self.divWidth.setBoxFace(   self.top,   self.front, self.bottom, self.back,  Y,  Z,     True,       True,   self.parms.div_w,)

            # Calculate face orientations

            match (self.parms.tabsymmetry):

                case TabSymmetry.XY_SYMMETRIC:  # x-y symmetric tabs
                
                    self.top.corners.set_corners(       TAB_TAB,  TAB_TAB,  TAB_TAB,  TAB_TAB)
                    self.bottom.corners.set_corners(    TAB_TAB,  TAB_TAB,  TAB_TAB,  TAB_TAB)
                    self.divHeight.corners.set_corners( TAB_TAB,  TAB_TAB,  TAB_TAB,  TAB_TAB)
                    
                    self.left.corners.set_corners(      GAP_GAP,  GAP_GAP,  GAP_GAP,  GAP_GAP)
                    self.right.corners.set_corners(     GAP_GAP,  GAP_GAP,  GAP_GAP,  GAP_GAP)
                    self.divLength.corners.set_corners( GAP_GAP,  GAP_GAP,  GAP_GAP,  GAP_GAP)

                    self.front.corners.set_corners(     TAB_GAP,  TAB_GAP,  TAB_GAP,  TAB_GAP)
                    self.back.corners.set_corners(      TAB_GAP,  TAB_GAP,  TAB_GAP,  TAB_GAP)
                    self.divWidth.corners.set_corners(  TAB_GAP,  TAB_GAP,  TAB_GAP,  TAB_GAP)
                    
                case TabSymmetry.ROTATE_SYMMETRIC:  # waffle-block style rotationally symmetric tabs
                    
                    self.top.corners.set_corners(      TAB_TAB,  GAP_GAP,  TAB_TAB, GAP_GAP)
                    self.bottom.corners.set_corners(   TAB_TAB,  GAP_GAP,  TAB_TAB, GAP_GAP)
                    self.divHeight.corners.set_corners(TAB_TAB,  GAP_GAP,  TAB_TAB, GAP_GAP)

                    self.left.corners.set_corners(     GAP_GAP,  TAB_TAB,  GAP_GAP,  TAB_TAB)
                    self.right.corners.set_corners(    GAP_GAP,  TAB_TAB,  GAP_GAP,  TAB_TAB)
                    self.divLength.corners.set_corners(GAP_GAP,  TAB_TAB,  GAP_GAP,  TAB_TAB)

                    self.front.corners.set_corners(    TAB_GAP,  GAP_GAP,  TAB_GAP,  GAP_GAP)
                    self.back.corners.set_corners(     TAB_GAP,  GAP_GAP,  TAB_GAP,  GAP_GAP)
                    self.divWidth.corners.set_corners( TAB_GAP,  GAP_GAP,  TAB_GAP,  GAP_GAP)

                case _:
                    raise ValueError("Invalid tabsymmetry value")

            divisions = int(self.parms.length / self.parms.tab)
            if (divisions % 2) != 0:
                divisions -= 1  # make divs odd
            divisions = float(divisions)
            tabs = (divisions - 1) / 2  # tabs for side
            if self.parms.fixedSizeTabs:
                tabWidth = self.parms.length / divisions
                gapWidth = tabWidth
            else:
                tabWidth = self.parms.tab
                gapWidth = (self.parms.length - tabs * self.parms.tab) / (divisions - tabs)
  
            self.check_corners()

            
            def get_column_start(column1_width: float, column2_width: float, columnIndex: int) -> float:
                """
                Calculate the horizontal position of a face.

                Faces are written onto a matrix of rows and columns where each
                column is a variable size.
                
                :param column1_width: First column width
                :type column1_width:  float
                :param column2_width: Second column width
                :type column2_width:  float
                :param columnIndex:   Column number
                :type columnIndex:    int
                :return:              Horizontal position of the desired column
                :rtype:               float
                """
                _xPos = toRawNumber(VIEW_MARGINS, None)
                if columnIndex <= 0:
                    raise ValueError("Software error. Invalid column index")
                elif columnIndex == 1:
                    pass
                elif columnIndex <= 4:
                    _xPos += column1_width
                    _xPos += self.get_space_between_faces() * (columnIndex - 1)
                    _xPos += column2_width * (columnIndex - 2)
                return _xPos

            # Get face widths for layout calculations

            def pretty(value: float | int) -> str:
                strValue = toPrettyValue(value, self.parms.unit, self.parms.unit)
                return str(strValue)

            def placeDividers(_yPos: float) -> tuple[str, float]:
                """Function to place all three divider types, if they exist, into the SVG"""
                _svg = ""
                height = 0
                _xPos = self.get_uunit_value(VIEW_MARGINS)
                if self.divWidth.getNumberOfDividersForAxis() > 0:
                    _svg += self.divWidth.place_face_at(_xPos, _yPos, 0)
                    _xPos += (self.divWidth.get_face_width_after_rotation(0) + self.get_space_between_faces())
                    height = max(height, self.divWidth.get_face_height_after_rotation(0))

                if self.divLength.getNumberOfDividersForAxis() > 0:
                    _svg += self.divLength.place_face_at(_xPos, _yPos, 0)
                    _xPos += (self.divLength.get_face_width_after_rotation(0) + self.get_space_between_faces())
                    height = max(height, self.divLength.get_face_height_after_rotation(0))

                if self.divHeight.getNumberOfDividersForAxis() > 0:
                    _svg += self.divHeight.place_face_at(_xPos, _yPos, 0)
                    _xPos += (self.divHeight.get_face_width_after_rotation(0) + self.get_space_between_faces())
                    height = max(height, self.divHeight.get_face_height_after_rotation(0))

                return (_svg, height)

            leftFaceWidth = self.left.get_face_width_after_rotation(0)
            topFaceWidth = self.top.get_face_width_after_rotation(0)

            def place_left_top_front(_yPos : float) ->  tuple[str, float]:
                """Function to place left, top, right into the SVG"""
                _svg = ""
                _xPos = toRawNumber(VIEW_MARGINS, None)

                _svg += self.left.place_face_at(_xPos, _yPos, 0)
                _xPos += self.left.get_face_width_after_rotation(0) + self.get_space_between_faces()

                _svg += self.top.place_face_at(_xPos, _yPos, 0)
                _xPos += self.top.get_face_width_after_rotation(0) + self.get_space_between_faces()

                _svg += self.front.place_face_at(_xPos, _yPos, 0)
                _xPos += self.front.get_face_width_after_rotation(0) + self.get_space_between_faces()

                height = max(self.left.get_face_height_after_rotation(0),
                            self.top.get_face_height_after_rotation(0),
                            self.front.get_face_height_after_rotation(0))
                return (_svg, height)

            def place_left_top_right_bottom(_yPos : float) ->  tuple[str, float, float]:
                """Function to place left, top, right into the SVG"""
                    
                _svg = ""
                _xPos = toRawNumber(VIEW_MARGINS, None)

                _svg += self.left.place_face_at(_xPos, _yPos, 90)
                _xPos += self.left.get_face_width_after_rotation(90) + self.get_space_between_faces()
                
                _svg += self.top.place_face_at(_xPos, _yPos, 0)
                _xPos += self.top.get_face_width_after_rotation(0) + self.get_space_between_faces()
               
                _svg += self.right.place_face_at(_xPos, _yPos, 270)   
                _xPos += self.right.get_face_width_after_rotation(270) + self.get_space_between_faces()

                _svg += self.bottom.place_face_at(_xPos , _yPos, 180)
                _xPos += self.bottom.get_face_width_after_rotation(180) + self.get_space_between_faces()

                height = max(self.left.get_face_height_after_rotation(90),
                            self.top.get_face_height_after_rotation(0),
                            self.right.get_face_height_after_rotation(270),
                            self.bottom.get_face_height_after_rotation(180))
                return (_svg, height)

            if has_debug_messages and False:
                print(f"left face width: {pretty(leftFaceWidth)}, top face width: {pretty(topFaceWidth)}")
                print( f"Length: {formatNumeric(self.parms.length)},  Width: {formatNumeric(self.parms.width)},  Height: {formatNumeric(self.parms.height)},   Spacing: {formatNumeric(self.parms.spacing)}, Kerf: {formatNumeric(self.parms.kerf)}, ")
                # print(
                #     f"Column start positions: {formatNumeric(get_column_start(leftFaceWidth, topFaceWidth, 1))}, "
                #     + f"{formatNumeric(get_column_start(leftFaceWidth, topFaceWidth, 2))}, "
                #     + f"{formatNumeric(get_column_start(leftFaceWidth, topFaceWidth, 3))}, "
                #     + f"{formatNumeric(get_column_start(leftFaceWidth, topFaceWidth, 4))} ")

            self.initializeplace_face_at()
            
            svg = ""
            # xPos = toRawNumber(VIEW_MARGINS, None)
            _yPos = toRawNumber(VIEW_MARGINS, None)
            print("")
            match (self.parms.style):

                case LayoutStyle.SEPARATED:  # Diagramatic Layout

                    # First row contains back face in column 2
                    column2 = toRawNumber(VIEW_MARGINS, None)+ self.left.get_face_width_after_rotation(90) + self.get_space_between_faces()
                    _xPos = column2

                    svg += self.back.place_face_at(_xPos, _yPos, 180)
                    _xPos += self.back.get_face_width_after_rotation(180)
                    _yPos += self.back.get_face_height_after_rotation(180) + self.get_space_between_faces()

                    # second row contains left, top, right, bottom faces in columns 1,2,3,4
                    
                    [s, height] = place_left_top_right_bottom(_yPos)
                    svg += s
                    _yPos += height + self.get_space_between_faces()

                    # third row contains bottom face in column 2
                    svg += self.front.place_face_at(column2, _yPos, 0)
                    _yPos += (self.front.get_face_height_after_rotation(0) + self.get_space_between_faces())

                    # fourth row contains divider faces
                    [s, height] = placeDividers(_yPos)
                    svg += s

                case LayoutStyle.NESTED:  # 3 Piece Layout
                    # single row contains left, top and front faces in columns 1,2,3
                    [s, height] = place_left_top_front(_yPos)
                    svg += s
                    _yPos += (height + self.get_space_between_faces())

                case LayoutStyle.COMPACT:  # Inline(compact) Layout
                    # single row contains left, top and front faces in columns 1,2,3, and dividers in columns 4, 5, 6
 
                    [s, height] = place_left_top_front(_yPos)
                    svg += s
                    _yPos += height + self.get_space_between_faces()
                    [s, height] = placeDividers(_yPos)
                    svg += s
                    _yPos += height + self.get_space_between_faces()

                case _:
                    raise ValueError("Invalid layout style of {self.style}")

            return svg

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

        def generate_svg_header(width: float | int, height: float | int) -> str:

            svg_content = f'<?xml version="1.0" encoding="UTF-8" standalone="no"?>'
            # svg_content = f'<?xml version="1.0" encoding="cp1252" standalone="no"?>'
            svg_content += DEFAULT_DOC_TYPE
            svg_content += svg_start(width, height)
            svg_content += title("Box Maker SVG Output")

            return svg_content

        box_svg = self.generate_box_SVG()
        check_validity_of_SVG_box(box_svg)

        margin = self.get_uunit_value(DEFAULT_SPACE_BETWEEN_Parts)
        width = (self.max_X - self.min_X) + 2 * margin
        height = (self.max_Y - self.min_Y) + 2 * margin

        file_SVG = generate_svg_header(width, height)
        file_SVG += rect(0, 0, width, height, fill="white")  # for debugging, fill the window with 'white'
        file_SVG += group_start("box_parts")

        try:
            if (box_svg is not None) and (len(box_svg) > 0):
                path_str = group_start()
                # path_str += path_start(d)
                path_str += box_svg
                path_str += group_end()
                file_SVG += path_str
            else:
                # No SVG generated. This is error
                pass

        except Exception as e:
            print(f"❌ Generate valid SVG failed: {e}")

        file_SVG += group_end("box_parts")
        file_SVG += svg_end()

        check_validity_of_SVG_file(file_SVG)
        return file_SVG