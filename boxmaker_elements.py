

from enum import IntEnum
import math
import copy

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
    SideShape, StrokeWidth, stroke_width, calculate_stroke_width, TopShape, PathStyles, LayoutStyle, DividerKeys,
    UUnitParm, to_Uunit_Value, get_UUnitParm_from_string, get_UUnitParm_from_UUnitParm, 
    HAS_DEBUG_MESSAGES, get_styles_SVG
)
from SVG_Drawing_Utilities import (
    formatNumeric, rect, group_start, group_end, title, svg_start, svg_end, merge_sub_extent,
    _draw_text_string, SVG_Point, SVG_Point_List, SvgString, PolygonBlock, GroupBlock, Transform, Extents, skew_point, transform_null,
    formatNumeric, Transform, Extents, merge_sub_extent)

from boxmaker_exceptions import (
    SoftwareError
) 

class CornerType(IntEnum):
    SLOT = 0
    TAB  = 1
    UNKNOWN = 2
    
    def get_corner_name(self) -> str: 
        match  self:
            case CornerType.TAB: return "TAB"
            case CornerType.SLOT: return "SLOT"
            case _: return "UNKN" 

class CornerTypes():
    def __init__(self, top_left : CornerType, top_right : CornerType, bottom_right : CornerType, bottom_left : CornerType):
        self.top_left     = top_left
        self.top_right    = top_right
        self.bottom_right = bottom_right
        self.bottom_left  = bottom_left
        return
            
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
      
TAB_TAB   = Corner(CornerType.TAB,  CornerType.TAB)
TAB_SLOT  = Corner(CornerType.TAB,  CornerType.SLOT)
SLOT_SLOT = Corner(CornerType.SLOT, CornerType.SLOT)
SLOT_TAB  = Corner(CornerType.SLOT, CornerType.TAB)
UNK_UNK   = Corner(CornerType.UNKNOWN, CornerType.UNKNOWN)


class Corners():

    def __init__(self):
        """corner types for a face""" 
        self.top_left     = copy.copy(UNK_UNK)
        self.top_right    = copy.copy(UNK_UNK)
        self.bottom_right = copy.copy(UNK_UNK)
        self.bottom_left  = copy.copy(UNK_UNK)
        return
    
    def set_corners(self, top_left : Corner, top_right : Corner, bottom_right : Corner, bottom_left : Corner):
        """
        Set the tab "corner type" orientation of each corner of face
        """
        self.top_left     = copy.copy(top_left)
        self.top_right    = copy.copy(top_right)
        self.bottom_right = copy.copy(bottom_right)
        self.bottom_left  = copy.copy(bottom_left)
        return
       

    def set_horizontal_tabs(self, corners : CornerTypes):
        """
        Set the horizontal orientation of each corner of face
        """
        self.top_left.horiz     = corners.top_left
        self.top_right.horiz    = corners.top_right
        self.bottom_right.horiz = corners.bottom_right
        self.bottom_left.horiz  = corners.bottom_left
        return
            
    def set_vertical_tabs(self, corners : CornerTypes):
        """
        Set the vertical orientation of each corner of face
        """
        self.top_left.vert     = corners.top_left
        self.top_right.vert    = corners.top_right
        self.bottom_right.vert = corners.bottom_right
        self.bottom_left.vert  = corners.bottom_left
        return
 
class FaceElement:
    """
    Class for holding the SVG element for a single that contain a list of points

    This includes the <path>, <polygon> and <polygon element

    :var d: Description
    :vartype d: Any
    """
           
    def __init__(self, the_core):
        super().__init__()
        self.code = DrawingElement()
        self.the_core = the_core
        return            
  
    def _draw_face_edge_name(self, text : str, transform : Transform, side_length : float, angle : float, material_thickness : float):
        """Draws the name of the adjoining face just below the face edge"""

        cx = side_length / 2
        font_size = 14
        cy = 10 + material_thickness + font_size / 2 # position below the face edge slots
        text_block = _draw_text_string(text,  PathStyles.TEXT, transform, cx, cy, angle, font_size) 
        self.code.layer_top.append_block(transform, text_block)
        return
        
    def _draw_face_name(self, text : str, cx : float, cy : float, angle : float):
        """Draws the face name in the center of the face"""

        text_block = _draw_text_string(text, PathStyles.TEXT, transform_null, cx, cy, angle, self.the_core.parms.font_size * 2) 
        self.code.layer_top.append_block(transform_null, text_block)
        return
        
    def draw_filled_face_rect_outline(self, side_length : float, side_height : float, style : PathStyles) -> None:
        """draw rectangular outline of face"""

        INCLUDE_KERF = False
        if INCLUDE_KERF:
            half_kerf = self.the_core.parms.kerf.px() / 2 
            kerf_adjust = half_kerf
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

    def draw_face_one_edge(self, transform: Transform, 
                           horiz : bool, is_divider : bool, 
                           side_length : float, side_width : float,
                           numb_of_dividers : int, 
                           solid_line : bool,
                           left_corner : Corner, right_corner : Corner):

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

        def add_point(pt : SVG_Point):
            if (pt.x < - half_kerf) or (pt.x > side_length + half_kerf):
                print("s/w error adding last point")
            elif (pt.y < - half_kerf):
                print("s/w error adding last point")
            self.code.outline_points.transform_and_append_SVG_Point(transform, pt)

        def add_node(position : float, node_type : NodeType):
            if (position < - half_kerf) or (position > side_length + half_kerf):
                raise SoftwareError("Invalid x-position value for 'add_node'")
            if HAS_DEBUG_MESSAGES:
                print(f"Add node: {len(nodes)} {get_node_type_str(node_type)} at {formatNumeric(position)}")
            nodes.append(EdgeItem(position, node_type))

        def add_edge_nodes_for_dividers():
            # add nodes for divider slots first so that they come first in sort order
            # when a TAB_END or TAB node starts at the same 'x' position


            
            if is_divider and (numb_of_dividers > 0):
                has_divider_half_slots = True
            else:
                has_divider_half_slots = False

            if (has_divider_half_slots):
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

        
        # calculate starting positions and spacing for TAB_STRT and TAB_END

        half_kerf = self.the_core.parms.kerf.px()  / 2
        [start_pt, end_pt, gap_width, divisions] \
            = self.the_core.calculate_gap_tab_sizes(horiz, side_length, solid_line,  left_corner, right_corner)
              
        has_adjacent_face = True # Always true for dividers????
        material_thickness : float = self.the_core.parms.thickness.px()
        divider_depth = side_width / 2
        
        pt = start_pt.copy()
        nodes: list[EdgeItem] = []
        save_divider_return = 0

        # build list of line segments nodes

        # add the first point - i.e. start of edge
        add_node(start_pt.x, NodeType.START)

        add_edge_nodes_for_dividers()            # must precede tab-gap list for sort order
        if solid_line:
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
                    add_point(pt)
                    if HAS_DEBUG_MESSAGES and True:
                        print(f'{index:2} Node Start:  {"TAB_STRT" if (pt.y == - half_kerf) else "TAB_END"}  {formatNumeric(pt.x)} ({formatNumeric(last_pos.x - pt.x)}) ({formatNumeric(last_pos.y - pt.y)})')
                
                case NodeType.END:
                    #  assert((pt.x == end_pt.x) and (pt.y == end_pt.y)), "S/W error"
                    
                    if HAS_DEBUG_MESSAGES and True:
                        print(f'{index:2} Node   End:  {"TAB_STRT" if (pt.y == - half_kerf) else "TAB_END"}  {formatNumeric(pt.x)} ({formatNumeric(last_pos.x - pt.x)}) ({formatNumeric(last_pos.y - pt.y)})')
                    pt = end_pt
                    # pt.x += half_kerf
                    add_point(pt)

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

                        if self.the_core.parms.dogbone:
                            # optional dogbone and vert line to the horiz position for this node
                            if (pt.y < last_y):
                                add_point(SVG_Point(pt.x, last_y + half_kerf))  # add vertical line with NodeType.DOGBONE
                                add_point(pt) # back to original point
                                    
                            elif (pt.y > last_y):
                                add_point(pt)  # add vertical line
                                add_point(SVG_Point(pt.x, pt.y + half_kerf)) # add right bottom dogbone
                                add_point(pt) # back to original point
                        else:
                            add_point(pt)  # add vertical line
                                                        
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

                    add_point(pt) # add horiz line
                    last_y = pt.y
        pass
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

