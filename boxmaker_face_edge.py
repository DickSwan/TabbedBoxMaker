import math
from boxmaker_svg import (
    SVG_Point, formatNumeric, text_start, text_end, 
)
from boxmaker_constants import (
    has_debug_messages, CornerType, get_corner_string, get_style,
    PathStyles
)

def rotate(X : float, Y : float, angle : float) -> tuple[float, float] :

    _sin = math.sin(math.radians(angle))
    _cos = math.cos(math.radians(angle))            # rotate about (0, 0)  
    _x = (X * _cos) - (Y * _sin)
    _y = (X * _sin) + (Y * _cos)
    return [_x, _y]   
    
class TextBlock:
    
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
        return

    def generate_SVG(self) -> str:
        angle_combined = self.base_text_angle + self.rotation_angle
        _svg = text_start(self.pt.x, self.pt.y, angle_combined, self.font_size, self.text_anchor, self.dominant_baseline, self.font_family, self.style)
        _svg += self.text
        _svg += text_end()
        return _svg


class FaceElements:
    """
    Class for holding the SVG elements that contain a list of points

    This includes the <path>, <polyline> and <polygon elements

    :var d: Description
    :vartype d: Any
    """

    class Transform():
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
            """
            set transform parameters to be applied to new points that are added

            The edge paths of the four sides of a tabbed box face are all originally
            drawn from origin (0, 0) to the right. As each line is changed a
            different "Transforms are applied as follows:

                Edge       Starts at      Rotation     Side Length
                ----       ---------      --------     ----------
                top        (top-left)        0°        box length
                right      (top-right)      90°        box width
                bottom     (bottom-right)  180°        box length
                right      (bottom-left)   270°        box width
                
            The transform is also used in positioning text along an edge or
            in the center of the face

                :iparam  x:          horizontal relocation
                :iparam  y:          vertical relocation
                :iparam angle:       rotation angle
            """
            self.setup(x, y, angle) 
            return
        
        def _transform_point(self, X: int | float, Y: int | float) -> SVG_Point:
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
        
    class PointList():
        
        def __init__(self):
            self.points = []
            return
        
        def generate_points_for_polyline(self) -> str:
    
            _points = ""      
            for index, point in enumerate(self.points):
                if (index > 0):
                    if point.is_same_point(last_point):
                        continue # Skip if the same point
                last_point = point
                if len(_points) > 0:
                    _points += " "
                _points += point.to_polyLine_point()
            if has_debug_messages and False:
                print(f"'<polyline>' parameter 'points' is: '{_points}'")
            return _points

        def append_point(self, new_point : SVG_Point):
            """
            Creates a new SVG_Point and appends to self.points list.
            """

            if (len(self.points) > 0):
                #check for duplicate add
                last_point = self.points[len(self.points) - 1]
                if new_point.is_same_point(last_point):
                    if has_debug_messages and False:
                        print(f"Skipped duplicate point [{len(self.points) -1 }] at {new_point.to_path_point()}. X = {formatNumeric(X)}, Y = {formatNumeric(Y)}")
                    return
            if has_debug_messages and False:
                print(f"Index [{len(self.points)}] in path is {new_point.to_path_point()}. X = {formatNumeric(X)}, Y = {formatNumeric(Y)}")
            self.points.append(new_point)
            return  
    
    def __init__(self, the_box):
        super().__init__()
        self.edge_points = self.PointList()
        self.outline_points = self.PointList()
        self.text_blocks = []
        self._transform = self.Transform(0, 0, 0)   
        self._xPos = 0
        self._yPos = 0
        self.the_box = the_box
        return

    def _transform_SVGpoint(self, pt : SVG_Point) -> SVG_Point:
        """
        Transform an SVG_Point in place using current "transfrom".
        """

        # rotate about (0, 0)  
        _x = (pt.x * self._transform._cos) - (pt.y * self._transform._sin)
        _y = (pt.x * self._transform._sin) + (pt.y * self._transform._cos)

        # move
        _xx = _x + self._transform.x_transform
        _yy = _y + self._transform.y_transform
        return SVG_Point(_xx, _yy)
    
    def _transform_point(self, X: int | float, Y: int | float) -> SVG_Point:
        """
        Create and return a SVG_Point from *X, Y" using current "transfrom.)
        
        :param X:       horizontal co-ord
        :type X:        int | float
        :param Y:       vertical co-ord
        :type Y:        int | float
        """

        # rotate about (0, 0)  
        _x = (X * self._transform._cos) - (Y * self._transform._sin)
        _y = (X * self._transform._sin) + (Y * self._transform._cos)

        # move
        _xx = _x + self._transform.x_transform
        _yy = _y + self._transform.y_transform
        new_point = SVG_Point(_xx, _yy)
        return new_point
        
    def append_point(self, list : PointList, X: float, Y: float):
        """
        Creates a new SVG_Point and appends to self.edge_points list.
        
        :param X:       horizontal co-ord
        :type X:        int | float
        :param Y:       vertical co-ord
        :type Y:        int | float
        """
        
        new_point = self._transform_point(X, Y)
        list.append_point(new_point)
        return  
      
    def _transform_TextBlock(self, text_block : TextBlock) -> None:
        """
        Transform an TextBlock inplace using current "transfrom".
        """

        text_block.pt = self._transform_SVGpoint(text_block.pt)
        if (text_block.rotation_angle != 0) and (self._transform.angle != 0):
            # already been modified. this is unexpected
            print("Unexpected multiple update of text block rotation angle")
            pass
        text_block.rotation_angle += self._transform.angle
        return 
 
    def _append_text_block(self, text_block : TextBlock) -> None:
        """
        Appends a TextBlock to the 'self.text_blocks' list.
        
        :param cx:          text horizontal center 
        :type cx:           int | float
        :param cy:          text vertical center
        :type cy:           int | float
        :param text_block:  text block to be added to list
        :type text_block:   TextBlock
        """
        
        self._transform_TextBlock(text_block)
        if has_debug_messages and False:
            print(f"Text '{text_block.text}' angle '{0}' at {text_block.pt.to_path_point()}. X = {formatNumeric(text_block.pt.x)}, Y = {formatNumeric(text_block.pt.y)}")
        self.text_blocks.append(text_block)
        return

    def transform_all_elements(self, x : float, y : float, angle : float):  
    
        self._transform.setup(x, y, angle)
        # Do the points that outline a face
        for index, _point in enumerate(self.edge_points.points):
            temp = self._transform_SVGpoint(_point)
            self.edge_points.points[index] = temp
        # Do the points that outline a rectangular face
        for index, _point in enumerate(self.outline_points.points):
            self.outline_points.points[index] = self._transform_SVGpoint(_point)

        # do all the text blocks
        for index, text_block in enumerate(self.text_blocks):
            self._transform_TextBlock(text_block)
        return
  
    def _draw_face_edge_name(self, text : str, side_length : float, angle : float, material_thickness : float, text_style : str):
        """
        Draws the name of the adjoining face just below the face edge
        
        :param side_length: length of the side/edge
        """

        font_size = 14
        cx = side_length / 2
        cy = 10 + material_thickness + font_size / 2
        text_block =  TextBlock(cx, cy, angle, text, font_size, None, None, text_style, None)
        self._append_text_block(text_block)
        return
        
    def _draw_face_name(self, text : str, cx : float, cy : float, angle : float, text_style : str):
        """
        Draws the face name in the center of the face
        
        :param self: Description
        :param text: Face Name
        :type text: str
        :param cx:      text is centered at (cx, cy)
        :type cx: float
        :param cy:      text is centered at (cx, cy)
        :type cy: float
        :param angle:   rotation angle of text
        :type angle: float
        :param text_style: stroke and fill styling
        :type text_style: str
        """

        font_size = 30
        text_block =  TextBlock(cx, cy, 0, text, font_size, None, None, text_style, None)
        self._append_text_block(text_block)
        return
        
    def _draw_face_location(self, 
                            _name : str, 
                            cx : float, 
                            cy : float,
                            side_length : float, 
                            side_height : float,
                            angle : float, 
                            text_style : str):

        font_size = 14

        def pretty(value: float) -> str:
            return formatNumeric(value)
        
        print(f"Draw  face '{_name}' at {pretty(cx)}, {pretty(cy)}, size ({pretty(side_length)}, {pretty(side_height)}), angle {angle})")
        
        # text = f"(TL: {pretty(cx)}, {pretty(cy) }, {angle})"
        # text_block =  TextBlock(0, 0, 0, text, font_size, None, None, text_style, None)
        # self._append_text_block(text_block)
       
        # text = f"(TR: {pretty(cx + side_length)}, {pretty(cy)}, {angle})"
        # text_block =  TextBlock(side_length, 0, 0, text, font_size, None, None, text_style, None)
        # self._append_text_block(text_block)
             
        # text = f"(BR: {pretty(cx + side_length)}, {pretty(cy + side_height)}, {angle})"
        # text_block =  TextBlock(side_length, side_height, 0, text, font_size, None, None, text_style, None)
        # self._append_text_block(text_block)
             
        # text = f"(BL: {pretty(cx)}, {pretty(cy + side_height)}, {angle})"
        # text_block =  TextBlock(0, side_height, 0, text, font_size, None, None, text_style, None)
        # self._append_text_block(text_block)
        return

    def draw_face_outline(self, xTop: float , yTop : float, angle : float,
                            side_length : float, side_height : float) -> None:
        """draw rectangular outline of face"""

        half_kerf = self.the_box.parms.kerf / 2 
        points = [
                    SVG_Point(0.0 - half_kerf,               0.0 - half_kerf),
                    SVG_Point(0.0 + side_length + half_kerf, 0.0 - half_kerf),
                    SVG_Point(0.0 + side_length + half_kerf, 0.0 + side_height + half_kerf),
                    SVG_Point(0.0 - half_kerf,               0.0 + side_height + half_kerf),
                    SVG_Point(0.0 - half_kerf,               0.0 - half_kerf),
                ]
        for i, point in enumerate(points):
            self.outline_points.append_point(self._transform_SVGpoint(point))
        return 
        
    def _draw_face_edge_outline(self, face_name : str, other_name : str, side_length : float,  start : CornerType, end : CornerType):
        """
        Draws the name of the adjoining face just below the face edge
        
        :param self: Description
        """
        #
        #  Move to the first point where the edge face will begin

        tab_width = self.the_box.parms.tab
        material_thickness = self.the_box.parms.thickness 

        half_kerf = self.the_box.parms.kerf / 2
        if (start.horiz):
            y = (0.0 - half_kerf)  # horiz tab
        else:
            y = (0.0 - half_kerf) + material_thickness  
            
        if (start.vert):
            x = (0.0 - half_kerf)  # vertical tab
        else:
            x = (0.0 - half_kerf) + material_thickness 
               
        self.append_point(self.edge_points, x, y)            # start of edge
          
        # determine whether even or odd number of tab - gap = tab =... requiured
        # 
        even_numb_of_gaps = start.horiz != end.horiz
        divisions = int(side_length / tab_width)
        if even_numb_of_gaps:
            if ((divisions % 2) == 1):
                divisions -= 1
        else:
            if ((divisions % 2) == 0):
                divisions -= 1    

        if (has_debug_messages and False):
            print(f"Start '{face_name}'::{other_name}' at  {formatNumeric(x)}, {formatNumeric(y)}': length {formatNumeric(side_length)}," +
                   f" from {get_corner_string(start)} to {get_corner_string(end)} divisions {divisions}")        
        gap_width = (side_length / divisions)

        _tab = start.horiz
        for i in range(0, divisions):
            x_old = x
            y_old = y
            
            if (i < (divisions - 1)):
                if _tab:
                    x = (0.0 + half_kerf) + ((i + 1) * gap_width)
                else:
                    x = (0.0 - half_kerf) + ((i + 1) * gap_width)
                    # add dogbone
            else:
                # last item. Need to adjust last 'x' position based on whether next edge starts with TAB or GAP
                x = (0.0 + half_kerf) + ((i + 1) * gap_width)
                if (not end.vert): 
                    x -= material_thickness 

            self.append_point(self.edge_points, x, y) 
            if has_debug_messages and False:
                if (_tab):
                    print(f'{i}. "TAB" from {formatNumeric(x_old)}, {formatNumeric(y_old)} to {formatNumeric(x)}, {formatNumeric(y_old)}, DeltaX  {formatNumeric(x - x_old)}')
                else:
                    print(f'{i}. "GAP" from {formatNumeric(x_old)}, {formatNumeric(y_old)} to {formatNumeric(x)}, {formatNumeric(y_old)}, DeltaX  {formatNumeric(x - x_old)}')
            
            if (i < (divisions - 1)):
                if _tab:
                    y = (0.0 - half_kerf) + material_thickness 
                else:
                    y = (0.0 - half_kerf)

                self.append_point(self.edge_points, x, y)  # vertical line 
                if (has_debug_messages and False):
                    print(f'{i}. "Ver" from {formatNumeric(x)}, {formatNumeric(y_old)} to {formatNumeric(x)}, {formatNumeric(y)}')
            _tab = not _tab
            
        x = (0.0 + side_length + half_kerf)
        if not end.horiz: 
            x -= material_thickness  
        self.append_point(self.edge_points, x, y)
        if (has_debug_messages and False):
            print(f"End at   '{formatNumeric(x)}, {formatNumeric(y)}'") 

        if end.horiz:
            y_end = (0.0 - half_kerf)
        else:
            y_end = (0.0 - half_kerf + material_thickness)

        if (y_end != y):
            e = (f"Failed edge line integrity GAP_TAB {y} vs {y_end}")
            print(e)
            raise AssertionError(e)

        return