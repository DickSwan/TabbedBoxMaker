"""utility functions to generate SVG objects"""

from pickle import FALSE

from boxmaker_constants import HAS_DEBUG_MESSAGES, get_style

from abc import ABC, abstractmethod

from typing import (List)

import math

def formatNumeric( value: float | int) -> str:
    """Format a numeric for display without excessive decimal places"""

    # if isinstance(value, int):
    #     return f"{value}"

    # if isinstance(value, float):
    #     if value > 1000:
    #         return f"{value:.1f}"
    #     elif value > 100:
    #         return f"{value:.1f}"
    #     elif value > 10:
    #         return f"{value:.2f}"
    #     else:
    #         return f"{value:.5}"
    return str(value)

class SvgString():
    """ Contains a string of SVG code. Used to build up SVG code in a single string """

    def __init__(self, s : str):
        self.s = s
        return

    
def rect(_svg : SvgString, X: float, Y: float, length: float, height: float, fill: str | None = None) -> None:
    """generate SVG element for SVG <rect>"""
    # <rect x="nnn" y="nnn" width="nnn" height="nnn" fill="white"/>

    if (fill is None) or (len(fill) == 0):
        style = ""
    else:
        style = f' fill="{fill}"'
    _svg.s += f'<rect x="{X}" y="{X}" length="{formatNumeric(length)}" height="{formatNumeric(height)}"{style}></rect>'
    return


def group_start(_svg : SvgString, group_id : str | None = None, style : str | None = None) -> None:
    """
    generate SVG code for 'group
    
    :param  id:     optional id.    '<group  id='xxxxx'>'
    """

    s = "<g"
    if isinstance(group_id, str) and (len(group_id) > 0):
        s += f' id="{group_id}"'

    if isinstance(style, str) and (len(style) > 0):
        s += f' style="{style}"'
    s += '>'
    _svg.s += s 
    return


def group_end(_svg : SvgString, id: str = "") -> None:
    """generate SVG code for </group>"""
    if (len(id) > 0) and False:
        _svg.s += f'</g id="{id}"> '
    else:
        _svg.s += '</g> '
    return


def svg_start(_svg : SvgString, width: float, height: float) -> None:
    """generate SVG code for <svg>"""
    viewBox = f"0 0 {formatNumeric(width)} {formatNumeric(height)}"
    _svg.s += f"""<svg xmlns="http://www.w3.org/2000/svg" width="{formatNumeric(width)}" height="{formatNumeric(height)}" viewBox= "{viewBox}">"""
    return


def svg_end(_svg : SvgString, id: str = "") -> None:
    """generate SVG code for </svg>"""
    _svg.s += "</svg>"
    return


def title(_svg : SvgString, title_name: str) -> None:
    """generate SVG code for <title>"""
    # <title> title_name </title>
    _svg.s += f"<title>{title_name}</title>"
    return

def text_start(_svg : SvgString, cx: float, cy: float, angle : float, font_size : float, text_anchor : str, 
               dominant_baseline : str, font_family : str | None, style : str | None) -> None:
    """
    generate SVG code for <text>

    :param   cx:             Text is displayed centered at this point
    :param   cy:             Text is displayed centered at this point
    :param   text:           Text string to display. It can be multiple lines
    :param   style:          Style to use
    :param   font_size:      Font size to use
    :param   font_family:    Font family to use
    """

    match text_anchor:
        case  "middle" | "start" | "end": pass 
        case _: text_anchor = "middle"
    match dominant_baseline:
        case  "middle" | "start" | "end": pass 
        case _: dominant_baseline = "middle"

    if (font_family is None) or (font_family == ""):
        font_family = "san-serif"   
    
    _svg.s += f'<text x="{formatNumeric(cx)}" y="{formatNumeric(cy)}" transform="rotate({formatNumeric(angle)}, {formatNumeric(cx)}, {formatNumeric(cy)})" style="{style}" text-anchor = "{text_anchor}"'\
                + f' dominant-baseline="{dominant_baseline}" font-family="{font_family}" font-size="{font_size}">'
    return

def text_end(_svg : SvgString):
    """generate SVG code for </text>"""
    _svg.s += "</text>"
    return
    
def path_start(_svg : SvgString, d: str, style_str: str = "") -> None:
    """
    Generate SVG code for <path>

    
    :param d:           list of path cmds ("M" | "L" | "A" | ...) and points converted to str
    :param style_str:   SVG style string for the path
    """

    if (style_str is not None) and (len(style_str) > 0):
        _svg.s += f"<path style='{style_str}' d='{d}'>"
    else:
        _svg.s += f"<path d='{d}'>"
    return


def path_end(_svg : SvgString) -> None:
    """Generate SVG code for </path>"""

    _svg.s += f"</path>"
    return 

class SVG_Point():
    """
    Represents a point in 2D space for SVG graphics.
    """

    def __init__(self, x: float, y: float) -> None:
        """
        Initialize an SVG point.

        :param x:    X-coordinate (float or int)
        :param y:    Y-coordinate (float or int)
        """
        
        # Validate coordinates
        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            raise TypeError("Coordinates must be int or float values.")
        
        try:
            assert x != float("inf"), "svg_point.x is 'inf'"
            assert x != float("inf"), "svg_point.x is '-inf'"
            assert y != float("inf"), "svg_point.y is 'inf'"
            assert y != float("inf"), "svg_point.y is '-inf'"
        except AssertionError as e:
            pass

        self.x = float(x)
        self.y = float(y)

    def is_same_point(self, other) -> bool:
        """
        Compare self with other. Return True if the same.

        Allows for a small difference due to comparisons are
        using two different calculation paths to get what
        should be same point
        
        :param other:    SVG_Point for comparison
        """

        try:
            if (not isinstance(other, SVG_Point)):
                assert(False), "Software integrity error"

            if (math.isclose(self.x, other.x, rel_tol=1e-6) and math.isclose(self.y, other.y, rel_tol=1e-6)):
                return True
            return False

            
        except Exception as e:
            raise Exception(e)
        
        return True
        
    def to_polygon_point(self) -> str:
        """
        Return the point as an SVG polygon 'point': i.e. 'x,y'
        """
        return f"{formatNumeric(self.x)},{formatNumeric(self.y)}"

    # def to_path_point(self) -> str:
    #     """
    #     Return the point as an SVG coordinate string: i.e. 'M x,y' or 'L x,y'
    #     """
    #     return f"{formatNumeric(self.x)},{formatNumeric(self.y)}"

    def __str__(self) -> str:
        """
        Convert the point to a formatted 'str'
        """
        return f"[{formatNumeric(self.x)},{formatNumeric(self.y)}]"

    def __repr__(self) -> str:
        """
        Developer-friendly representation.
        """
        return f"SVG_Point(x={self.x}, y={self.y})"

    # def __eq__(self, other) -> bool:
    #     """
    #     Compare two points for equality.
    #     """
    #     if isinstance(other, SVG_Point):
    #         return self.x == other.x and self.y == other.y and self.name == other.name
    #     return NotImplemented


    # def __add__(self, other) -> SVG_Point:
    #     """
    #     implement '+' operator
    #     """
    #     if isinstance(other, SVG_Point):
    #         return SVG_Point(self.x + other.x, self.y + other.y)
    #     return NotImplemented

    # def __sub__(self, other) -> bool:
    #     """
    #     implement '+' operator
    #     """
    #     if isinstance(other, SVG_Point):
    #         return SVG_Point(self.x - other.x, self.y - other.y)

    #     return NotImplemented

    # def __iadd__(self, other) -> SVG_Point:
    #     """
    #     implement "+=" operator
    #     """
    #     if isinstance(other, SVG_Point):
    #         self.x += other.x
    #         self.y += other.y
    #         return self
    #     return NotImplemented

    # def __isub__(self, other) -> SVG_Point:
    #     """
    #     implement '-='' operator
    #     """
    #     if isinstance(other, SVG_Point):
    #         self.x -= other.x
    #         self.y -= other.y
    #         return self
    #     return NotImplemented

    def copy(self):
        """
        Return a new copy of the point.
        """
        return SVG_Point(self.x, self.y)


class Extents:
    """Bounding box container [left, top, right, bottom] or [left, top, right, bottom]"""
    def __init__(self) -> None:
        
        """Initialize min/max box extents for placing faces and calculating bounds of SVG path"""
        self.left   = float("inf")
        self.top    = float("inf")
        self.right  = float("-inf")
        self.bottom = float("-inf")  
        return

    def initialize(self, left: float, top: float, right: float, bottom: float) -> None:
        self.left = left
        self.top = top
        self.right = right
        self.bottom = bottom
 
        try:
            assert right != float("-inf"), "svg_point.x is 'inf'"
            assert bottom != float("-inf"), "svg_point.x is '-inf'"
            assert left != float("inf"), "svg_point.y is 'inf'"
            assert self.top != float("inf"), "svg_point.y is '-inf'"
        except AssertionError as e:
            pass

    
    def update(self, pt: SVG_Point):
        self.right = max(self.right, pt.x)
        self.bottom = max(self.bottom, pt.y)
        self.left = min(self.left, pt.x)
        self.top = min(self.top, pt.y) 
        try:
            assert self.right != float("-inf"), "svg_point.x is 'inf'"
            assert self.bottom != float("-inf"), "svg_point.x is '-inf'"
            assert self.left != float("inf"), "svg_point.y is 'inf'"
            assert self.top != float("inf"), "svg_point.y is '-inf'"
        except AssertionError as e:
            pass
        
    def length(self) -> float:
        return self.right - self.left 

    def width(self) -> float:
        return self.bottom - self.top

    def get_str(self) -> str:
        return  f"{self.left}, {self.top},    {self.right}, {self.bottom}"
    
def merge_sub_extent(original: Extents, sub: Extents):

    try:
        assert sub.right != float("-inf"), "svg_point.x is 'inf'"
        assert sub.bottom != float("-inf"), "svg_point.x is '-inf'"
        assert sub.left != float("inf"), "svg_point.y is 'inf'"
        assert sub.top != float("inf"), "svg_point.y is '-inf'"
    except AssertionError as e:
        pass

    original.right = max(original.right, sub.right)
    original.bottom = max(original.bottom, sub.bottom)
    original.left = min(original.left, sub.left)
    original.top = min(original.top, sub.top) 
    try:
        assert original.right != float("-inf"), "svg_point.x is 'inf'"
        assert original.bottom != float("-inf"), "svg_point.x is '-inf'"
        assert original.left != float("inf"), "svg_point.y is 'inf'"
        assert original.top != float("inf"), "svg_point.y is '-inf'"
    except AssertionError as e:
        pass

import math
from enum import IntEnum
from typing import (NoReturn, List)

from boxmaker_constants import (
    HAS_DEBUG_MESSAGES, get_style, PathStyles
)

from boxmaker_exceptions import (
    SoftwareError
) 

class Transform:
    """
    Class for holding transform parameters to use for new points.

    simplifies internal software as it is easier to generate SVG
    code for tabbed box elements starting from origin (0, 0) on
    the X-Y axis and then use a transform on the element as new points
    are added to put them in the proper location and orientation

    :iparam  x:          horizontal relocation
    :iparam  y:          vertical relocation
    :iparam angle:       rotation angle        
    """

    def setup(self, x : float, y : float, angle : float) -> None:
        """
        set transform parameters to be applied to new points that are added
        
        :iparam  x:          horizontal relocation
        :iparam  y:          vertical relocation
        :iparam angle:       rotation angle
        """
        self.x_transform = x
        self.y_transform = y
        self.angle = angle
        assert (angle + 360) % 90 == 0, "bad angle" # program only uses 0. 90. 180. 270 degrees

        try:
            assert x != float("inf"), "svg_point.x is 'inf'"
            assert x != float("inf"), "svg_point.x is '-inf'"
            assert y != float("inf"), "svg_point.y is 'inf'"
            assert y != float("inf"), "svg_point.y is '-inf'"
        except AssertionError as e:
            pass

        # Store sin and cos now as they only need to be calculated once
        self._sin = math.sin(math.radians(angle))
        self._cos = math.cos(math.radians(angle))
        # print(f"Transform: [X, Y, angle] [{formatNumeric(x)}, {formatNumeric(y)}, {formatNumeric(angle)}]")
        return    
    
    def __init__(self, x : float, y : float, angle : float) -> None:
        
        self.setup(x, y, angle)
        return
          
    def transform_point(self, X: int | float, Y: int | float) -> SVG_Point:
        """
        Create and return a SVG_Point from *X, Y" using current "transfrom.)
        
        :param X:       horizontal co-ord
        :type X:        int | float
        :param Y:       vertical co-ord
        :type Y:        int | float
        """

        # rotate about (0, 0)  
        _x = (X * self._cos) - (Y * self._sin)
        _y = (X * self._sin) + (Y * self._cos)

        # move
        _xx = _x + self.x_transform
        _yy = _y + self.y_transform
        new_point = SVG_Point(_xx, _yy)
        return new_point
    
    def transform_SVG_Point(self, pt: SVG_Point) -> SVG_Point:
        return self.transform_point(pt.x, pt.y)  

    
    #  Function to apply skew (shear) transformation
    # // shx = shear factor along X-axis
    # shy = shear factor along Y-axis

        
# def _draw_text_string(text : str, transform : Transform, x : float, y : float, angle: float, 
#                         font_size: float = 14, dominant_baseline: str = "middle") -> TextBlock:
#     """Draw text string at X, Y"""

#     text_block = TextBlock(PathStyles.TEXT, x, y, angle, text, font_size, dominant_baseline, "middle", None, None)
#     return text_block


def skew_point(x : float, y : float, shx : float, shy : float) -> SVG_Point:
    
    # Apply shear transformation matrix:
    # [ 1   shx ] [x]
    # [ shy  1  ] [y]
    new_pt = SVG_Point(0, 0)
    new_pt.x = (x * 1.0) + (y * shx)
    new_pt.y = (x * shy) + (y * 1.0)
    return new_pt

def skew_SVG_Point(pt : SVG_Point, shx : float, shy : float) -> SVG_Point:      return skew_point(pt.x, pt.y, shx, shy)     

class BasicBlock():

    @abstractmethod
    def __init__(self, path_style : PathStyles):
        super().__init__()
        self.path_style = path_style
        pass

    @abstractmethod
    def generate_svg_string(self, _svg : SvgString, optionalStyleStr: str | None = None) -> None:
            return
        
    @abstractmethod
    def has_content(self) -> bool:   return False
    
    @abstractmethod
    def transform(self, transform : Transform) -> None:
        # Nothing to do. Should be overwritten by sub-classes
        raise SoftwareError("Virtual function 'transform' not over-written")    
                   
    @abstractmethod
    def skew(self, shx : float, shy : float) -> None:
        # Nothing to do. Should be overwritten by sub-classes
        raise SoftwareError("Virtual function 'skew' not over-written") 

    @abstractmethod
    def get_bounding_box(self) -> Extents:
        """Returns the bounding box for the block as [left, top, right, bottom] or [left, top, right, bottom]"""
        raise SoftwareError("Virtual function 'get_bounding_box' not over-written")

    def merge_style_options(self, optionalStyleStr : str | None) -> str | None:
        """
        Merge the style options for the block with any optional style string provided.
        
        :param optionalStyleStr:   Optional style string to merge with the block's style
        :return:                   Merged style string or None
        """

        if self.path_style is not None:
            options = f'{get_style(self.path_style)}'
            if (optionalStyleStr is str) and (len(optionalStyleStr) > 0):
                options += "; " + optionalStyleStr  
        else:
            if (optionalStyleStr is str) and (len(optionalStyleStr) > 0):
                options = optionalStyleStr  
            else:
                options = ''
        return options

            
class BlockWithSubBlocks(BasicBlock):

    def __init__(self, path_style : PathStyles, group_id : str | None = None, style : str | None = None):
        super().__init__(path_style)
        self.sub_blocks: List[BasicBlock] = []
        self.group_id = group_id

    def append_block(self, transform : Transform, new_block : BasicBlock) -> None:
        """
        Appends a Block to the 'self.sub_blocks' list.
        """
        new_block.transform(transform)
        self.sub_blocks.append(new_block)
        return
    
    def has_content(self) -> bool: 
        for index, sub_block in enumerate(self.sub_blocks):
            if sub_block.has_content():
                return True

        return False

    def generate_svg_string(self, _svg : SvgString, optionalStyleStr: str | None = None) -> None:
        if len(self.sub_blocks):
            group_start(_svg, self.group_id, self.merge_style_options(optionalStyleStr))
            for index, block in enumerate(self.sub_blocks):
                block.generate_svg_string(_svg)
            group_end(_svg)
        return
      
    def transform(self, transform : Transform):
        for index, block in enumerate(self.sub_blocks):
            block.transform(transform)
        return
       
    def skew(self, shx : float, shy : float):
        for index, block in enumerate(self.sub_blocks):
            block.skew(shx, shy)
        return

    def has_contents(self) -> bool:
        return len(self.sub_blocks) > 0
        
    def get_bounding_box(self) -> Extents:
        """Returns the bounding box for the block as [left, top, right, bottom] or [left, top, right, bottom]"""
        extents = Extents()
        for index, block in enumerate(self.sub_blocks):
            sub_extents = block.get_bounding_box()
            merge_sub_extent(extents, sub_extents)
        return extents
        
class GroupBlock(BlockWithSubBlocks):
    def __init__(self, path_style : PathStyles, group_id : str | None):
        super().__init__(path_style, group_id)
        return

class TextBlock(BasicBlock):
    
    def __init__(self, style: PathStyles, cx : float, cy : float, base_text_angle : float,
            text: str, font_size : float, 
            text_anchor : str = "middle", dominant_baseline : str = "middle" ,
            optionalStyleStr: str | None = None, font_family : str | None = None):
        super().__init__(style)
        self.pt = SVG_Point(cx, cy)
        self.text = text
        self.font_size = font_size
        self.font_family = font_family
        self.text_anchor = text_anchor
        self.dominant_baseline = dominant_baseline
        self.style = style
        self.optionalStyleStr = optionalStyleStr
        self.base_text_angle = base_text_angle
        self.rotation_angle = 0
        self.transform_cnt = 0
        return

    def has_content(self) -> bool: return False
        
    
    def generate_svg_string(self, _svg : SvgString, optionalStyleStr: str | None = None) -> None:
        angle_combined = (self.rotation_angle + self.base_text_angle) % 360
        text_start(_svg, self.pt.x, self.pt.y, self.rotation_angle, self.font_size, self.text_anchor, self.dominant_baseline, 
                   self.font_family, self.merge_style_options(optionalStyleStr))
        _svg.s += self.text
        text_end(_svg)
        return

    def transform(self, transform : Transform):
        self.transform_cnt += 1
        # assert self.transform_cnt < 3, "S/W error, multiple transform of TextBlock"
        self.pt = transform.transform_SVG_Point(self.pt)
        if (self.rotation_angle != 0) and (transform.angle != 0):
            # already been modified. this is unexpected
            # print(F"Unexpected multiple update {other_block.rotation_angle} of text block rotation angle {self.transform.angle}")
            pass
        
        old = self.rotation_angle 
        self.rotation_angle = (self.rotation_angle + transform.angle) % 360
        # print(f"Text block '{other_block.text:8}' angle  New:{other_block.rotation_angle:3}   Xform:{self.transform.angle:3}:   Old:{old:3}   Base:{other_block.base_text_angle:3}")
        return  
               
    def skew(self, shx : float, shy : float):
        self.pt = skew_SVG_Point(self.pt, shx, shy)
        return 

    def get_bounding_box(self) -> Extents:
        """Returns the bounding box for the block as [left, top, right, bottom] """

        # NOTE: box is length,width of zero because don't know size of text
        extents = Extents()
        extents.update(self.pt)
        return extents
    
class PolygonBlock(BlockWithSubBlocks):
    
    def __init__(self, path_style : PathStyles):
        super().__init__(path_style)
        self.points: List[SVG_Point] = []
        pass

    def transform_and_append_SVG_Point(self, transform : Transform, pt : SVG_Point):
        """
        Creates a new SVG_Point and appends to self.points list.
        """

        def are_points_colinear(new_point : SVG_Point, last_point : SVG_Point, second_last_point : SVG_Point) -> bool    :
            xdiff1 = float(last_point.x - new_point.x)
            xdiff2 = float(second_last_point.x - last_point.x)
            if xdiff1 == 0 or xdiff2 == 0:
                return xdiff1 == xdiff2
             
            ydiff1 = float(last_point.y - new_point.y)
            ydiff2 = float(second_last_point.y - last_point.y)
            if math.isclose(ydiff1/xdiff1, ydiff2/xdiff2, abs_tol = 1e-7):
                return True # same slope, so colinear
            
            return False

        new_point = transform.transform_SVG_Point(pt)

        if (len(self.points) > 0):
            #check for duplicate add
            last_point = self.points[- 1]

            if (math.isclose(new_point.x, last_point.x,   abs_tol = 1e-7)):
                pass # horizontal line
            elif (math.isclose(new_point.y, last_point.y, abs_tol = 1e-7)):
                pass # vertical line
            else:
                if False:
                    print(f"Software integrity error. Line not horizontal or vertical {last_point.__str__()} to {new_point.__str__()}")

            if new_point.is_same_point(last_point):
                if HAS_DEBUG_MESSAGES and False:
                    print(f"Skipped duplicate point [{len(self.points) -1 }] at {new_point.to_polygon_point()}")
                return
            if (len(self.points) > 1):
                second_last_point = self.points[- 2]
                if are_points_colinear(new_point, last_point, second_last_point):
                    if (second_last_point.y == last_point.y) and (last_point.y == new_point.y):
                        if (second_last_point.x <= last_point.x) and (last_point.x <= new_point.x):
                            # all 3 points are colinear and last point is between other two points
                            if HAS_DEBUG_MESSAGES and False:
                                print(f"Skipped colinear point [{len(self.points) -1 }] at {new_point.to_polygon_point()}")
                            self.points[- 1] = new_point  
                            return
                        pass
                    elif (second_last_point.x == last_point.x) and (last_point.x == new_point.x):
                        if (second_last_point.y <= last_point.y) and (last_point.y <= new_point.y):
                            # all 3 points are colinear and last point is between other two points
                            if HAS_DEBUG_MESSAGES and False:
                                print(f"Skipped colinear point [{len(self.points) -1 }] at {new_point.to_polygon_point()}")
                            self.points[- 1] = new_point  
                            return
                        if (second_last_point.y >= last_point.y) and (last_point.y >= new_point.y):
                            # all 3 points are colinear and last point is between other two points
                            if HAS_DEBUG_MESSAGES and False:
                                print(f"Skipped colinear point [{len(self.points) -1 }] at {new_point.to_polygon_point()}")
                            self.points[- 1] = new_point  
                            return
                        pass
                    else:
                        pass
                    
        if HAS_DEBUG_MESSAGES and False:
            if (len(self.points) > 0):
                deltaX = new_point.x - last_point.x
                deltaY = new_point.y - last_point.y
                if (deltaX == 0):
                    print(f"Index [{len(self.points)}] in path is {new_point.to_polygon_point()}. Vertical, {formatNumeric(deltaY)}]")
                elif (deltaY == 0):
                    print(f"Index [{len(self.points)}] in path is {new_point.to_polygon_point()}. Horizontal, {formatNumeric(deltaX)}]")
                else:
                    print(f"Index [{len(self.points)}] in path is {new_point.to_polygon_point()}. Diff is [{formatNumeric(deltaX)}, {formatNumeric(deltaY)}]")
            else:
                print(f"Index [{len(self.points)}] in path is {new_point.to_polygon_point()}.")
        self.points.append(new_point)
        return  

    def has_content(self) -> bool: 
        return len(self.points) > 0
    
    def generate_svg_string(self, _svg : SvgString, optionalStyleStr: str | None = None) -> None:

        def polygon_start(_svg : SvgString, points: str, optionalStyleStr: str | None) -> None:
            """Generate SVG code for a SVG polygon

            :param points:      a string containing a list of {X,Y} movements
            :param style_str:   SVG style string for the path
            """

            _svg.s += f"<polygon style='{self.merge_style_options(optionalStyleStr)}' points='{points}'>"
            return

        def polygon_end(_svg : SvgString) -> None:
            """Generate SVG code for </polygon>"""

            _svg.s += f"</polygon>"
            return
        
        def generate_points_for_polygon() -> str:
            _points = ""   
            last_point = SVG_Point(0, 0)   
            for index, point in enumerate(self.points):
                if (index > 0):
                    if point.is_same_point(last_point):
                        continue # Skip if the same point
                last_point = point
                if len(_points) > 0:
                    _points += " "
                _points += point.to_polygon_point()
            if HAS_DEBUG_MESSAGES and False:
                print(f"'<polygon>' parameter 'points' is: '{_points}'")
            return _points
       
        _points = generate_points_for_polygon()
        polygon_start(_svg, _points, optionalStyleStr)
        polygon_end(_svg)
        return
    
            
    def transform(self, transform : Transform):
        for index, _point in enumerate(self.points):
            temp = transform.transform_SVG_Point(_point)
            self.points[index] = temp
        return
       
    def skew(self, shx : float, shy : float):

        for index, _point in enumerate(self.points):
            temp = skew_SVG_Point(_point, shx, shy)
            self.points[index] = temp
        return                 

    def get_bounding_box(self) -> Extents:
        """Returns the bounding box for the block as [left, top, right, bottom] or [left, top, right, bottom]"""
        extents = Extents()
        for index, point in enumerate(self.points):
            extents.left = min(extents.left, point.x)
            extents.top = min(extents.top , point.y)
            extents.right = max(extents.right , point.x)
            extents.bottom = max(extents.bottom , point.y)
        return extents

        
def _draw_text_string(text : str, style : PathStyles, transform : Transform, x : float, y : float, angle: float, 
                        font_size: float = 14, dominant_baseline: str = "middle") -> TextBlock:
    """Draw text string at X, Y"""

    text_block = TextBlock(style, x, y, angle, text, font_size, dominant_baseline, "middle", None, None)
    return text_block

