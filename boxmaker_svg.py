"""utility functions to generate SVG objects"""


from boxmaker_constants import has_debug_messages, CornerType

import math
import sys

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


def rect(X: float, Y: float, width: float, height: float, fill: str = None) -> str:
    """generate SVG element for SVG <rect>"""
    # <rect x="nnn" y="nnn" width="nnn" height="nnn" fill="white"/>

    if (fill is None) or (len(fill) == 0):
        style = ""
    else:
        style = f' fill="{fill}"'
    element = f'<rect x="{X}" y="{X}" width="{formatNumeric(width)}" height="{formatNumeric(height)}"{style}></rect>'
    return element


def group_start(id : str = None) -> str:
    """
    generate SVG code for 'group
    
    :param  id:     optional id.    '<group  id='xxxxx'>'
    """
    # <group  id="aaaaa">

    if (id is not None) and (len(id) > 0):
        element = f'<g  id="{id}">'
    else:
        element = "<g>"
    return element


def group_end(id: str = None) -> str:
    """generate SVG code for </group>"""

    element = "</g>"
    return element


def svg_start(width: float, height: float) -> str:
    """generate SVG code for <svg>"""
    viewBox = f"0 0 {formatNumeric(width)} {formatNumeric(height)}"
    element = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{formatNumeric(width)}" height="{formatNumeric(height)}" viewBox= "{viewBox}">"""
    return element


def svg_end(id: str = None) -> str:
    """generate SVG code for </svg>"""
    element = "</svg>"
    return element


def title(title_name: str) -> str:
    """generate SVG code for <title>"""
    # <title> title_name </title>
    element = f"<title>{title_name}</title>"
    return element

def text_start(cx: float, cy: float, angle : float, font_size : float, text_anchor : str, dominant_baseline : str, font_family : str, style : str = None) -> str:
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
    
    # element = f'<text x="0" y="0" transform = "translate({cx},{cy}) rotate=({angle})" style="{style}" text-anchor = "{text-anchor}"'\
    #             + f' dominant_baseline="{dominant_baseline}" font-family="{font_family}" font-size="{font_size}">'
    # element = f'<text x="{cx}" y="{cy}" transform = "rotate=({angle})" style="{style}" text-anchor = "{text-anchor}"'\
    #             + f' dominant_baseline="{dominant_baseline}" font-family="{font_family}" font-size="{font_size}">'
    element = f'<text x="{formatNumeric(cx)}" y="{formatNumeric(cy)}" transform="rotate({formatNumeric(angle)}, {formatNumeric(cx)}, {formatNumeric(cy)})" style="{style}" text-anchor = "{text_anchor}"'\
                + f' dominant-baseline="{dominant_baseline}" font-family="{font_family}" font-size="{font_size}">'
    return element

def text_end():
    """generate SVG code for </text>"""
    element = "</text>"
    return element
    
def path_start(d: str, style_str: str = None) -> str:
    """
    Generate SVG code for <path>

    
    :param d:           list of path cmds ("M" | "L" | "A" | ...) and points converted to str
    :param style_str:   SVG style string for the path
    """

    if (style_str is not None) and (len(style_str) > 0):
        element = f"<path style='{style_str}' d='{d}'>"
    else:
        element = f"<path d='{d}'>"
    return element


def path_end() -> str:
    """Generate SVG code for </path>"""

    element = f"</path>"
    return element

def polyline_start(points: str, styleStr: str = None) -> str:
    """Generate SVG code for a SVG polyline

    :param points:      a string containing a list of {X,Y} movements
    :param style_str:   SVG style string for the path
    """

    if (styleStr is not None) and (len(styleStr) > 0):
        element = f"<polyline style='{styleStr}' points='{points}'>"
    else:
        element = f"<polyline points='{points}'>"
    return element


def polyline_end() -> str:
    """Generate SVG code for </polyline>"""

    element = f"</polyline>"
    return element


class SVG_Point:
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

    def is_same_point(self, other : SVG_Point) -> bool:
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
                
            if ((self.x == other.x) and (self.y == other.y)):
                return True
            
            # check if the points are different by less than
            # about 0.01%

            if (self.x != other.x):
                if (abs(self.x) > abs(other.x)):
                    if abs((self.x - other.x) / self.x) >= 0.0001:
                        return False
                else:
                    if abs((self.x - other.x) / other.x) >= 0.0001:
                        return False
            
            if (self.y != other.y):
                if (abs(self.y) > abs(other.y)):
                    if abs((self.y - other.y) / self.y) >= 0.0001:
                        return False
                else:
                    if abs((self.y - other.y) / other.y) >= 0.0001:
                        return False
            
        except Exception as e:
            raise Exception(e)
        
        return True
        
    def to_polyLine_point(self) -> str:
        """
        Return the point as an SVG polyline 'point': i.e. 'x,y'
        """
        return f"{formatNumeric(self.x)},{formatNumeric(self.y)}"

    def to_path_point(self) -> str:
        """
        Return the point as an SVG coordinate string: i.e. 'M x,y' or 'L x,y'
        """
        return f"{formatNumeric(self.x)},{formatNumeric(self.y)}"

    def __str__(self) -> str:
        """
        Convert the point to a formatted 'str'
        """
        return f"[{self.x},{self.y}]"

    def __repr__(self) -> str:
        """
        Developer-friendly representation.
        """
        return f"SVG_Point(x={self.x}, y={self.y}, name={self.name!r})"

    def __eq__(self, other) -> bool:
        """
        Compare two points for equality.
        """
        if isinstance(other, SVG_Point):
            return self.x == other.x and self.y == other.y and self.name == other.name
        return NotImplemented

    def copy(self):
        """
        Return a new copy of the point.
        """
        return SVG_Point(self.x, self.y, self.name)

    def __add__(self, other) -> SVG_Point:
        """
        implement '+' operator
        """
        if isinstance(other, SVG_Point):
            return SVG_Point(self.x + other.x, self.y + other.y)
        return NotImplemented

    def __sub__(self, other) -> bool:
        """
        implement '+' operator
        """
        if isinstance(other, SVG_Point):
            return SVG_Point(self.x - other.x, self.y - other.y)

        return NotImplemented

    def __iadd__(self, other) -> SVG_Point:
        """
        implement "+=" operator
        """
        if isinstance(other, SVG_Point):
            self.x += other.x
            self.y += other.y
            return self
        return NotImplemented

    def __isub__(self, other) -> SVG_Point:
        """
        implement '-='' operator
        """
        if isinstance(other, SVG_Point):
            self.x -= other.x
            self.y -= other.y
            return self
        return NotImplemented

    def copy(self):
        """
        Return a new copy of the point.
        """
        return SVG_Point(self.x, self.y, self.name)
