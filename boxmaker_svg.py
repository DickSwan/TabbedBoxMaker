"""utility functions to generate SVG objects"""


from boxmaker_constants import HAS_DEBUG_MESSAGES, Corner

import math
import sys
# from transforms import Vector2D

def formatNumeric(
    value: float | int,
) -> str:
    """Format a numeric for display without excessive decimal places"""

    if isinstance(value, int):
        return f"{value}"

    if isinstance(value, float):
        if value > 1000:
            return f"{value:.1f}"
        elif value > 100:
            return f"{value:.1f}"
        elif value > 10:
            return f"{value:.2f}"
        else:
            return f"{value:.5}"
    return str(value)

class SvgString():
    """ Contains a string of SVG code. Used to build up SVG code in a single string """

    def __init__(self, s : str):
        self.s = s
        return
    
def rect(_svg : SvgString, X: float, Y: float, width: float, height: float, fill: str = None) -> None:
    """generate SVG element for SVG <rect>"""
    # <rect x="nnn" y="nnn" width="nnn" height="nnn" fill="white"/>

    if (fill is None) or (len(fill) == 0):
        style = ""
    else:
        style = f' fill="{fill}"'
    _svg.s += f'<rect x="{X}" y="{X}" width="{formatNumeric(width)}" height="{formatNumeric(height)}"{style}></rect>'
    return


def group_start(_svg : SvgString, group_id : str) -> None:
    """
    generate SVG code for 'group
    
    :param  id:     optional id.    '<group  id='xxxxx'>'
    """
    # <group  id="aaaaa">

    if (group_id is None) or (not isinstance(group_id, str)) or (len(group_id) == 0):
        s = "<g>"
    else:
        s = f'<g  id="{group_id}">'
    _svg.s += s 
    return


def group_end(_svg : SvgString, id: str = None) -> None:
    """generate SVG code for </group>"""
    _svg.s += "</g>"
    return


def svg_start(_svg : SvgString, width: float, height: float) -> None:
    """generate SVG code for <svg>"""
    viewBox = f"0 0 {formatNumeric(width)} {formatNumeric(height)}"
    _svg.s += f"""<svg xmlns="http://www.w3.org/2000/svg" width="{formatNumeric(width)}" height="{formatNumeric(height)}" viewBox= "{viewBox}">"""
    return


def svg_end(_svg : SvgString, id: str = None) -> None:
    """generate SVG code for </svg>"""
    _svg.s += "</svg>"
    return


def title(_svg : SvgString, title_name: str) -> None:
    """generate SVG code for <title>"""
    # <title> title_name </title>
    _svg.s += f"<title>{title_name}</title>"
    return

def text_start(_svg : SvgString, cx: float, cy: float, angle : float, font_size : float, text_anchor : str, dominant_baseline : str, font_family : str, style : str) -> None:
    """
    generate SVG code for <text>

    :param   cx:             Text is displayed centered at this point
    :param   cy:             Text is displayed centered at this point
    :param   text:           Text string to display. It can be multiple lines
    :param   style:          Style to use
    :param   font_size:      Font size to use
    :param   font_family:    Font family to use
    """

    if (text_anchor is None) or (text_anchor == ""):
        text_anchor = "middle"       # Horizontal center
    if (dominant_baseline is None) or (dominant_baseline == ""):
        dominant_baseline = "middle"   # Vertical center
    if (font_family is None) or (font_family == ""):
        font_family = "san-serif"   
    
    _svg.s += f'<text x="{formatNumeric(cx)}" y="{formatNumeric(cy)}" transform="rotate({formatNumeric(angle)}, {formatNumeric(cx)}, {formatNumeric(cy)})" style="{style}" text-anchor = "{text_anchor}"'\
                + f' dominant-baseline="{dominant_baseline}" font-family="{font_family}" font-size="{font_size}">'
    return

def text_end(_svg : SvgString):
    """generate SVG code for </text>"""
    _svg.s += "</text>"
    return
    
def path_start(_svg : SvgString, d: str, style_str: str = None) -> str:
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


def path_end(_svg : SvgString) -> str:
    """Generate SVG code for </path>"""

    _svg.s += f"</path>"
    return 

def polygon_start(_svg : SvgString, points: str, styleStr: str = None) -> str:
    """Generate SVG code for a SVG polygon

    :param points:      a string containing a list of {X,Y} movements
    :param style_str:   SVG style string for the path
    """

    if (styleStr is not None) and (len(styleStr) > 0):
         _svg.s += f"<polygon style='{styleStr}' stroke-linejoin='round' opacity-fill='0.5' points='{points}'>"
    else:
         _svg.s += f"<polygon stroke-linejoin='round' opacity-fill='0.5' points='{points}'>"
    return


def polygon_end(_svg : SvgString) -> str:
    """Generate SVG code for </polygon>"""

    _svg.s += f"</polygon>"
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
        return f"SVG_Point(x={self.x}, y={self.y}, name={self.name!r})"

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
