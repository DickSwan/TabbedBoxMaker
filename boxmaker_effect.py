
# Try to import Inkscape modules, fallback gracefully for CLI usage

from argparse import ArgumentParser

from boxmaker_constants import UUnitParm, get_UUnitParm_from_float
from boxmaker_core import StrokeWidth, the_core


try:
    import inkex #### pyright: ignore[reportMissingImports]
    INKSCAPE_AVAILABLE = True
except ImportError:
    # inkex = None
    INKSCAPE_AVAILABLE = False

if INKSCAPE_AVAILABLE:

    import sys
    import inkex 
    from lxml import (etree)  #### pyright: ignore[reportAttributeAccessIssue]

    import gettext
    _ = lambda x: x  # Simple fallback for translation
    _ = gettext.gettext


    from boxmaker_core import (
        normalize_parameters, check_validity_of_SVG_string
    )

    from boxmaker_constants import (
        DEFAULT_UNIT, DEFAULT_LENGTH, DEFAULT_WIDTH, DEFAULT_TAB_WIDTH, DEFAULT_HEIGHT, DEFAULT_KERF, DEFAULT_SPACE_BETWEEN_PARTS,
        DEFAULT_THICKNESS, DividerKeys, LayoutStyle, TopShape, SideShape
    )

    from SVG_Drawing_Utilities import SvgString, group_start, group_end

    from boxmaker_exceptions import (printWarning, TabSizeError, DimensionError, UUnitError, MaterialError)

    import argparse

    def add_arguments_effect(pars : argparse.ArgumentParser):
                            
        cmdPrefix = "--"
        
        def add_arg(name : str, **kwargs):
            temp = cmdPrefix + name
            pars.add_argument(temp, action = "store", dest = name, **kwargs)

        def add_Bool_argument(name : str, default_value : bool, help_text : str):
            add_arg(name, type = inkex.Boolean) # default value is specified in inx file

        def add_measurement_arg(name : str, default_value : UUnitParm, help_text : str):
            add_arg(name, type = float, default = str(default_value), help = help_text)
            return

        def add_measurement_arg_with_unit(name : str, default_value : UUnitParm, help_text : str):
            add_arg(name, type = float, default = str(default_value), help = help_text)
            add_arg("unit_" + name, type = str, default = DEFAULT_UNIT, help = "Measurement Units (px, mm, cm, in)")
            return
                 
        add_arg("unit",        type = str, default = DEFAULT_UNIT, help = "Measurement Units (px, mm, cm, in)")
        add_measurement_arg("length",             DEFAULT_LENGTH, "Length of Box")
        add_measurement_arg("width",              DEFAULT_WIDTH, "Width of Box")
        add_measurement_arg("height",             DEFAULT_HEIGHT, "Height of Box") 
        add_measurement_arg("tab",                DEFAULT_TAB_WIDTH, "Nominal Tab and Slot Width")

        add_measurement_arg_with_unit("dimpleheight",    UUnitParm(0, ""), "Tab Dimple Height")
        add_measurement_arg_with_unit("dimplelength",    UUnitParm(0, ""),"Tab Dimple Tip Length")
        add_measurement_arg_with_unit("spacing",         DEFAULT_SPACE_BETWEEN_PARTS, "Space Between Parts")     
        add_measurement_arg_with_unit("thickness",       DEFAULT_THICKNESS, "Material Thickness")
        add_measurement_arg_with_unit("kerf",            DEFAULT_KERF, "Kerf (width of cut)")
                        
        add_arg("my_notebook", type = str, default = "empty name", help = "Notebook page")
        
        add_Bool_argument("dimples",        False, "Use dimples on tabs")
        add_Bool_argument("dogbone",        False, "Use Dogbone (i.e. CNC cutting)")
        add_Bool_argument("inside",         False, "Use Inside dimensions")
        add_Bool_argument("fixedSizeTabs",  False, "Fixed Size/Proportional Tabs")
        add_Bool_argument("divideredges",   True,  "Divider slots on edges")

        add_arg("stroke_width", type = int, default = StrokeWidth.STROKE_NORMAL, help = "Display Line Width")
        add_arg("font_size",    type = int, default = 14, help = "Font Size")
        
        add_Bool_argument("top_visible",        False,"Is top face open?")
        add_Bool_argument("bottom_visible",     True, "Is bottom face open?")
        add_Bool_argument("left_visible",       True, "Is left face open?")
        add_Bool_argument("right_visible",      True, "Is right face open?")
        add_Bool_argument("front_visible",      True, "Is front face open?")
        add_Bool_argument("back_visible",       True, "Is back face open?")

        add_Bool_argument("debug_zero_spacing",   False,  "Use zero spacing between faces")
        add_Bool_argument("debug_face_fill",      False,  "Backgroumd Fill of face names")
        add_Bool_argument("debug_divider_outline",False,  "Draw Divider outlines")
        add_Bool_argument("debug_face_names",     True,   "Draw face name")
        add_Bool_argument("debug_edge_names",     False,  "Draw face edge names")

        add_Bool_argument("show_shape_outline",   False,  "Show shape outline")
        add_Bool_argument("show_kerf",            False,  "Show kerf")
        add_Bool_argument("show_legend",          True,  "Show legend")
        
        add_arg("style",       type = int, default = LayoutStyle.DIAGRAM, help = "Layout Style")
        add_arg("top_shape",   type = int, default = TopShape.TOP_BIG, help = "Shape of top face corners (big, small or both)")
        add_arg("side_shape",  type = int, default = SideShape.SIDE_ASYMMETRIC_ODD, help = "Shape of box sides faces (Symmetric or Anti-Symmetric)")
        add_arg("keydiv",      type = int, default = DividerKeys.ALL, help = "Key divider into sides")      
        
        add_arg("div_front",   type = int, default = 0, help = "Dividers (left-right plane)")
        add_arg("div_side",    type = int, default = 0, help = "Dividers (front-back plane)")
        add_arg("div_top",     type = int, default = 0, help = "Dividers (top-bottom plane)")
        return

    class BoxMakerEffect(inkex.Effect):

        def __init__(self):
            # Call the base class constructor.
            super().__init__()     
            return

        def add_arguments(self, pars: ArgumentParser) -> None:
            super().add_arguments(pars)
            add_arguments_effect(pars)
            return

        def normalize_extension_unit_parameters(self, parms):
            """ convert original length parameters to numeric values of pixels"""

            # when running from Inkscape Extension instead of via CLI command the
            # measurements are obtained from a 'float' value with a second param
            # for the unit ( px | mm | ...) value 
            #
            # On the CLI side, there is only a single string param that can be
            # optionally postfixed with unit type ('px' | 'mm' | ...)

            def getDimensionParm(value : float) -> UUnitParm:
                return get_UUnitParm_from_float(value, parms.unit)

            # Box dimensions share a single 'unit' parm
            parms.length       = getDimensionParm(parms.length)
            parms.width        = getDimensionParm(parms.width)
            parms.height       = getDimensionParm(parms.height)
            parms.tab          = getDimensionParm(parms.tab)

            # These dimensions have their own 'unit' parm
            
            parms.thickness    = get_UUnitParm_from_float(parms.thickness, parms.unit_thickness)
            parms.kerf         = get_UUnitParm_from_float(parms.kerf, parms.unit_kerf)
            parms.spacing      = get_UUnitParm_from_float(parms.spacing, parms.unit_spacing)

            # special globals

            half_kerf = parms.kerf.px() / 2 
            material_thickness = parms.thickness.px()

            # these still need to be fixed
            parms.dimpleheight = get_UUnitParm_from_float(parms.dimpleheight, parms.unit)
            parms.dimplelength = get_UUnitParm_from_float(parms.dimplelength, parms.unit)

        def effect(self):
        
            # Get script's option values and transfer to core
            the_core.set_parms(self.options)
            normalize_parameters(the_core.parms)
            self.normalize_extension_unit_parameters(the_core.parms)

            if False:
                inkex.utils.debug(f"self.options:\n    {str(self.options)}\n")
                inkex.utils.debug(f"core.parms:\n     {str(core.parms)}\n")

                inkex.utils.debug(f"self.options: L x W x H    {str(self.options.length)} x {str(self.options.width)} x {str(self.options.height)}\n")
                inkex.utils.debug(f"core.parms: L x W x H    {str(core.parms.length)} x {str(core.parms.width)} x {str(core.parms.height)}\n")

                inkex.utils.debug(f"self.options: L x W x H    {str(self.options.length.px())} x {str(self.options.width.px())} x {str(self.options.height.px())}\n")
                inkex.utils.debug(f"core.parms: L x W x H    {str(core.parms.length.px())} x {str(core.parms.width.px())} x {str(core.parms.height.px())}\n")

                inkex.utils.debug(f"Boxmaker extension - Parameters normalized")

            # Generate the box using core functionality

            _svg = SvgString("")
            group_start(_svg, "the_core", None)
            _svg.s += the_core.generate_SVG_SnippetForBox()
            group_end(_svg)
            svg_string_content = _svg.s
                        
            if False:
                inkex.utils.debug(f"Boxmaker extension - generate SVG finished. Size {len(svg_string_content)}")
                inkex.utils.debug("")
                printWarning(f"{svg_string_content[:100]} ... {svg_string_content[-100:]}")
                printWarning(f"{svg_string_content[1800:2100]}")
                printWarning(f"{svg_string_content[1900:2100]}")
                printWarning(f"{svg_string_content[2000:2100]}")

            check_validity_of_SVG_string(svg_string_content, False)
            
            svg_element = etree.fromstring(svg_string_content)
            
            current_layer = self.svg.get_current_layer()
            current_layer.append(svg_element)
            
            # inkex.utils.debug(f"Boxmaker extension - svg string added to main file")
        
    def use_Inkscape_Extension_to_Create_TabbedBox() -> int:
                                  
        def handleParameterError(exceptionType : str, e : str, tip : str = ""):

            err = f"❌  {exceptionType} Error: {e}"
            if (len(tip) > 0):
                err += "\n  💡 Tip: " + tip

            # To avoid backtrace dump completely
            # 
            # Use inkex.errormsg() directly: Print your user-facing string via inkex.errormsg() 
            # and exit gracefully with sys.exit(0) instead of raising the exception 
            # if you want to avoid stack footprints entirely.
            inkex.errormsg(err) 
            sys.exit(0)

            raise inkex.AbortExtension(err) from None

        try: 
            global effect
            effect = BoxMakerEffect()
            effect.run()
            return 1

        except UUnitError as e:
            is_preview = getattr(effect, 'is_preview', False) 
            if not is_preview:            
                raise inkex.AbortExtension(_(str(e))) 
            else:
                # Ignore the error because re.g. typing "1.25i" before '1.25in' will cause error
                pass
            return 0

        except DimensionError as e:
            handleParameterError('Dimension', str(e))

        except TabSizeError as e:
            handleParameterError('Tab', str(e))

        except MaterialError as e:
            handleParameterError('Material', str(e))


        # except Exception as e:
        #     printExceptionError('Unexpected', e)
        #     sys.exit(1)

        else:
            return 1  

        return 1