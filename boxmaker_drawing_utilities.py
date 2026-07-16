import math
from enum import IntEnum
from boxmaker_svg import (
    SVG_Point, formatNumeric, text_start, text_end, polygon_start, polygon_end,
    group_start, group_end, SvgString
)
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
        assert (angle + 360) % 90 == 0, "bad angle"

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

    def generate_svg_string(self, svg : SvgString) -> None:
        return
    
    def transform_block(self, transform : Transform):
        # Nothing to do. Should be overwritten by sub-classes
        raise SoftwareError("Virtual function 'transform_block' not over-written")    
                   
    def skew_block(self, shx : float, shy : float):
        # Nothing to do. Should be overwritten by sub-classes
        raise SoftwareError("Virtual function 'skew_block' not over-written") 

    def get_bounding_box(self) -> tuple[float, float, float, float]:
        """Returns the bounding box for the block as [min_x, min_y, max_x, max_y] or [left, top, right, bottom]"""
        raise SoftwareError("Virtual function 'get_bounding_box' not over-written")
    
class GroupBlock(BasicBlock):

    def __init__(self, group_id : str):
        self.sub_blocks = []
        self.group_id = group_id

    def append_block(self, transform : Transform, block : BasicBlock) -> None:
        """
        Appends a TextBlock to the 'self.sub_blocks' list.
        
        :param cx:          text horizontal center 
        :type cx:           int | float
        :param cy:          text vertical center
        :type cy:           int | float
        :param other_block:  text block to be added to list
        :type other_block:   TextBlock
        """
        
        block.transform_block(transform)
        self.sub_blocks.append(block)
        return
    
    def generate_svg_string(self, _svg : SvgString) -> None:
        group_start(_svg, self.group_id)
        for index, block in enumerate(self.sub_blocks):
            block.generate_svg_string(_svg)
        group_end(_svg)
        return
      
    def transform_block(self, transform : Transform):
        for index, block in enumerate(self.sub_blocks):
            block.transform_block(transform)
        return
       
    def skew_block(self, shx : float, shy : float):
        for index, block in enumerate(self.sub_blocks):
            block.skew_block(shx, shy)
        return

    def get_bounding_box(self) -> tuple[float, float, float, float]:
        """Returns the bounding box for the block as [min_x, min_y, max_x, max_y] or [left, top, right, bottom]"""
        [left, top, right, bottom] = [+ float("inf"), + float("inf"), - float("inf"), - float("inf")]
        for index, block in enumerate(self.sub_blocks):
            [block_left, block_top, block_right, block_bottom] = block.get_bounding_box()
            left   = min(left, block_left)
            top    = min(top, block_top)
            right  = max(right, block_right)
            bottom = max(bottom, block_bottom)
        return [top, left, bottom, right]
    
class TextBlock(BasicBlock):
    
    def __init__(self, cx : float, cy : float, base_text_angle : float,
            text: str, font_size : float, 
            text_anchor : str = None, dominant_baseline : str = None ,
            style: str = None, font_family : str = None):
        self.pt = SVG_Point(cx, cy)
        self.text = text
        self.font_size = font_size
        self.font_family = font_family
        self.text_anchor = text_anchor
        self.dominant_baseline = dominant_baseline
        self.style = style
        self.base_text_angle = base_text_angle
        self.rotation_angle = 0
        self.transform_cnt = 0
        return

    def generate_svg_string(self, _svg : SvgString) -> None:
        angle_combined = (self.rotation_angle + self.base_text_angle) % 360
        text_start(_svg, self.pt.x, self.pt.y, self.rotation_angle, self.font_size, self.text_anchor, self.dominant_baseline, self.font_family, self.style)
        _svg.s += self.text
        text_end(_svg)
        return
    

    def transform_block(self, transform : Transform):
      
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
               
    def skew_block(self, shx : float, shy : float):
        self.pt = skew_SVG_Point(self.pt, shx, shy)
        return 

    def get_bounding_box(self) -> tuple[float, float, float, float]:
        """Returns the bounding box for the block as [min_x, min_y, max_x, max_y] or [left, top, right, bottom]"""
        [left, top, right,  bottom] = [self.pt.x, self.pt.y, self.pt.x, self.pt.y]
        return [left, top, right, bottom]
    
class PolygonBlock(BasicBlock):
    
    def __init__(self, path_style : PathStyles):
        self.points = []
        self.path_style = path_style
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
            if ydiff1/xdiff1 == ydiff2/xdiff2:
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
        
    def generate_svg_string(self, _svg : SvgString) -> None:

        def generate_points_for_polygon() -> str:
            _points = ""      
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
        polygon_start(_svg, _points, get_style(self.path_style))
        polygon_end(_svg)
        return
    
            
    def transform_block(self, transform : Transform):
        for index, _point in enumerate(self.points):
            temp = transform.transform_SVG_Point(_point)
            self.points[index] = temp
        return
       
    def skew_block(self, shx : float, shy : float):

        for index, _point in enumerate(self.points):
            temp = skew_SVG_Point(_point, shx, shy)
            self.points[index] = temp
        return                 

    def get_bounding_box(self) -> tuple[float, float, float, float]:
        """Returns the bounding box for the block as [min_x, min_y, max_x, max_y] or [left, top, right, bottom]"""
        [left, top, right, bottom] = [+ float("inf"), + float("inf"), - float("inf"), - float("inf")]
        for index, point in enumerate(self.points):
            left   = min(left, point.x)
            top    = min(top, point.y)
            right  = max(right, point.x)
            bottom = max(bottom, point.y)
        return [left, top, right, bottom]

