

class BoxParms():

    def __init__(self) -> None:
        self.material_thickness : float = -1
        self.half_kerf : float          = -1
        self.stroke_width : str         = ""
        self.spacing : float            = -1
        return

    def set_parms(self, parms) -> None:
        self.half_kerf  = parms.kerf.px() / 2 
        self.material_thickness  = parms.thickness.px()

        match parms.stroke_width:
            case  '0':      self.stroke_width = "0.1px"
            case  '1':      self.stroke_width = "1px"
            case  '2':      self.stroke_width = "2px"
            case  '3':      self.stroke_width = "4px"
            case _: 
                self.stroke_width = parms.stroke_width
                assert False, f"Invalid 'stroke_width' parm of {parms.stroke_width}"   

        self.spacing = parms.spacing.px()
        return

box_parms = BoxParms()

def get_thickness() -> float:
    return box_parms.material_thickness

def get_half_kerf() -> float:
    return box_parms.half_kerf

def get_spacing() -> float:
    return box_parms.spacing

def get_stroke_width() -> str:
    return box_parms.stroke_width


def calculate_material_thickness(parms) -> None:
    
    box_parms.set_parms(parms)
        
    # print (f"Thickness raw:    {parms.thickness.px()}; Half_kerf: {parms.kerf.px() / 2}; stroke_width {parms.stroke_width}; spacing {parms.spacing}")
    # print (f"Thickness before: {box_parms.material_thickness}; Half_kerf: {box_parms.half_kerf}; {box_parms.material_thickness}; {box_parms.spacing}")
    return
