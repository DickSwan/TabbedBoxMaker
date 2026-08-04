import math
from enum import IntEnum
from numpy import angle

from boxmaker_constants import (HAS_DEBUG_MESSAGES, Corner, CornerType, get_style, PathStyles)
from boxmaker_exceptions import (SoftwareError) 
from SVG_Drawing_Utilities import (SVG_Point, formatNumeric, Transform, GroupBlock, TextBlock, PolygonBlock)

from typing import List
            
class FaceElements:
    """
    Class for holding the SVG elements that contain a list of points

    This includes the <path>, <polygon> and <polygon elements

    :var d: Description
    :vartype d: Any
    """
           
    def __init__(self, the_box):
        super().__init__()
        self.reset_position_to_origin()
        self.the_box = the_box
        return            

    def reset_position_to_origin(self) -> None:
        self.edge_points = PolygonBlock(PathStyles.EDGE_LINES)
        self.face_rect_points = PolygonBlock(PathStyles.OUTLINE)
        self.blocks = GroupBlock(PathStyles.NO_FACE, "Divider_Blocks")
        self._xPos = 0
        self._yPos = 0
        return
            
    def transform(self, x : float, y : float, angle : float):  
        _transform = Transform(x, y, angle) 
        self.edge_points.transform(_transform)      # Do the points that draw a face
        self.face_rect_points.transform(_transform) # Do the points that outline a rectangular face
        self.blocks.transform(_transform)
        return
  
    def skew(self, shx : float, shy : float):  
        self.edge_points.skew(shx, shy) 
        self.face_rect_points.skew(shx, shy) 
        self.blocks.skew(shx, shy)
        return
         
    def get_bounding_box(self) -> tuple[float, float, float, float]:
        """Returns the bounding box for the block as [min_x, min_y, max_x, max_y] or [left, top, right, bottom]"""
        [left, top, right, bottom] = [+ float("inf"), + float("inf"), - float("inf"), - float("inf")]
        for index in range(0, 3):
            match index:
                case 0: [block_left, block_top, block_right, block_bottom] = self.edge_points.get_bounding_box()
                case 1: [block_left, block_top, block_right, block_bottom] = self.face_rect_points.get_bounding_box()
                case 2 | _: [block_left, block_top, block_right, block_bottom] = self.blocks.get_bounding_box()
            left   = min(left,   block_left)
            top    = min(top,    block_top)
            bottom = max(bottom, block_bottom)
            right  = max(right,  block_right)
        return (left, top, right, bottom)
        
    def _draw_face_edge_name(self, text : str, transform : Transform, side_length : float, angle : float, material_thickness : float):
        """Draws the name of the adjoining face just below the face edge"""

        font_size = 14
        cx = side_length / 2
        cy = 10 + material_thickness + font_size / 2 # position below the face edge slots
        text_block =  TextBlock(PathStyles.TEXT, cx, cy, angle, text, font_size, "middle", "middle", None, None)
        self.blocks.append_block(transform, text_block)
        return
        
    def _draw_face_name(self, text : str, transform : Transform, cx : float, cy : float, angle : float):
        """Draws the face name in the center of the face"""

        font_size = 30
        text_style = None
        text_block =  TextBlock(PathStyles.TEXT, cx, cy, 0, text, font_size, "middle", "middle", text_style, None)
        self.blocks.append_block(transform, text_block)
        return
        
    def draw_filled_face_rect_outline(self, side_length : float, side_height : float) -> None:
        """draw rectangular outline of face"""

        half_kerf = self.the_box.parms.kerf.px() / 2 
        points = (
                    SVG_Point(0.0 - half_kerf,               0.0 - half_kerf),
                    SVG_Point(0.0 + side_length + half_kerf, 0.0 - half_kerf),
                    SVG_Point(0.0 + side_length + half_kerf, 0.0 + side_height + half_kerf),
                    SVG_Point(0.0 - half_kerf,               0.0 + side_height + half_kerf),
                    SVG_Point(0.0 - half_kerf,               0.0 - half_kerf),
        )
        transform = Transform(0, 0, 0)
        for i, point in enumerate(points):
            self.face_rect_points.transform_and_append_SVG_Point(transform, point)
        return 

    def draw_face_one_edge(self, transform: Transform, face_name : str, other_name : str, horiz : bool, is_divider : bool, 
                           side_length : float, side_width : float, numb_of_dividers : int, 
                           left_corner : Corner, right_corner : Corner, next_corner : Corner):

        class NodeType(IntEnum):
            TAB_STRT = 0
            TAB_END = 1
            DIVIDER_START = 2
            DIVIDER_END = 3
            START = 4
            END = 5

        def get_node_type_str(node_type : NodeType):
            match  node_type:
                case NodeType.TAB_STRT:      return "TbStrt"
                case NodeType.TAB_END:       return "TbEnd "
                case NodeType.DIVIDER_START: return "DvStrt"
                case NodeType.DIVIDER_END:   return "DvEnd "
                case NodeType.START:         return "STRT  "
                case NodeType.END:           return "END   "
                case _:                      return "BAD   "
    
        class EdgeItem():
            def __init__(self, position : float, node_type : NodeType):
                self.node_type = node_type
                self.position = position

        def add_point(pt : SVG_Point):

            last_pts.append(pt.copy())
            if (pt.x < - half_kerf) or (pt.x > side_length + half_kerf):
                print("s/w error adding last point")
            elif (pt.y < - half_kerf):
                print("s/w error adding last point")
            self.edge_points.transform_and_append_SVG_Point(transform, pt)

        def add_node(position : float, node_type : NodeType):
            if (position < - half_kerf) or (position > side_length + half_kerf):
                raise SoftwareError("Invalid x-position value for 'add_node'")
            # print(f"Add node: {len(nodes)} at {formatNumeric(position)} {get_node_type_str(node_type)}")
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

        # print(f"\nFace edge::{face_name}::{other_name}: {"Horiz" if horiz else "Vert"}  {formatNumeric(side_length)}, {formatNumeric(side_width)}, {left_corner.get_corner_string()} {right_corner.get_corner_string()} {next_corner.get_corner_string()}")
        
        # calculate starting positions and spacing for TAB_STRT and TAB_END
        [start_pt, end_pt, gap_width, divisions,
          dummy, half_kerf] = self.the_box.calculate_gap_tab_sizes("Tab Size      ", horiz, side_length, left_corner, right_corner)
              
        # calculate the depth of corner cutouts for dividers
        [dummy, dummy, slot_depth, slot_cnt,
          material_thickness, dummy] = self.the_box.calculate_gap_tab_sizes("Divider Height", not horiz, side_width, right_corner, next_corner)
        divider_depth = material_thickness + slot_depth
        end_pt.x -= half_kerf
        # print(f"Face edge::{face_name}::{other_name}: {"Horiz" if horiz else "Vert"}  width {side_width}, {slot_cnt}, {formatNumeric(slot_depth)} :::length {formatNumeric(side_length)}, {divisions}, {formatNumeric(gap_width)}")
        pt = start_pt.copy()
        nodes: List[EdgeItem] = []
        last_pts: List[SVG_Point] = []
        save_divider_return = 0
                # build list of line segments nodes

        # add the first point - i.e. start of edge
        add_node(start_pt.x, NodeType.START)

        add_edge_nodes_for_dividers()            # must precede tab-gap list for sort order
        if (horiz):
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
                    if HAS_DEBUG_MESSAGES and False:
                        print(f'Node Start:  {"TAB_STRT" if (pt.y == - half_kerf) else "TAB_END"}  {formatNumeric(pt.x)} ({formatNumeric(last_pos.x - pt.x)}) ({formatNumeric(last_pos.y - pt.y)})')
                
                case NodeType.END:
                    #  assert((pt.x == end_pt.x) and (pt.y == end_pt.y)), "S/W error"
                    
                    if HAS_DEBUG_MESSAGES and False:
                        print(f'Node   End:  {"TAB_STRT" if (pt.y == - half_kerf) else "TAB_END"}  {formatNumeric(pt.x)} ({formatNumeric(last_pos.x - pt.x)}) ({formatNumeric(last_pos.y - pt.y)})')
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
                                # print(f'Node {index:5}: {n_type}  {formatNumeric(pt.x)}           Save return {formatNumeric(save_divider_return)})')
                                no_vert_line = True
                            else:
                                pt.y = (0.0 - half_kerf)
                                    
                        case NodeType.TAB_END:        
                            if divider_active:
                                save_divider_return = (0.0 - half_kerf) + material_thickness 
                                # print(f'Node {index:5}: {n_type}  {formatNumeric(pt.x)}           Save return {formatNumeric(save_divider_return)})')
                                no_vert_line = True
                            else:
                                pt.y = (0.0 - half_kerf) + material_thickness 

                        case NodeType.DIVIDER_START:
                            save_divider_return = pt.y              
                            pt.y = (0.0 - half_kerf) + divider_depth
                            assert not divider_active, "S/W error"
                            # print(f'Node {index:5}: {n_type}  {formatNumeric(pt.x)}            Save return {formatNumeric(save_divider_return)})')
                            divider_active = True

                        case NodeType.DIVIDER_END:
                            pt.y = save_divider_return
                            divider_active = False
                            # print(f'Node {index:5}: {n_type}  {formatNumeric(pt.x)} Restore     {formatNumeric(save_divider_return)})')
                            
                        case _:                     
                            assert False, "S/W error"
                    

                    def add_point_with_optional_dogbone():

                        if self.the_box.parms.dogbone:
                            # optional dogbone and vert line to the horiz position for this node
                            if (pt.y < last_y):
                                add_point(SVG_Point(pt.x, last_y + half_kerf))  # add vertical line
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