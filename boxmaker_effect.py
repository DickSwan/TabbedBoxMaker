
# Try to import Inkscape modules, fallback gracefully for CLI usage

try:
    import inkex  # pyright: ignore[reportMissingImports]
    INKSCAPE_AVAILABLE = True
except ImportError:
    inkex = None
    INKSCAPE_AVAILABLE = False

if INKSCAPE_AVAILABLE:
        
    try:
        from lxml import etree  # pyright: ignore[reportMissingImports]
    except ImportError:
        etree = None

    import gettext
    _ = lambda x: x  # Simple fallback for translation
    _ = gettext.gettext


    from boxmaker_core import (
        getBoxMakerCore, normalize_parameters,
    )

    from boxmaker_conversions import toPixels

    from boxmaker_constants import (
        DEFAULT_UNIT, DEFAULT_LENGTH,DEFAULT_WIDTH,DEFAULT_TAB_WIDTH,DEFAULT_HEIGHT,DEFAULT_KERF,DEFAULT_SPACE_BETWEEN_PARTS,
        HAIRLINE_STROKE,HAS_DEBUG_MESSAGES, DividerKeys, LayoutStyle, TabSymmetry
    )

    from boxmaker_svg import SvgString, group_start, group_end

    from boxmaker_exceptions import (TabSizeError, DimensionError, 
        UUnitError, MaterialError)


    def add_parser_arguments_Extension(parser: object, units = str):

        def getPixels(value) -> float:
            return toPixels(value, units)
                    
        cmdPrefix = "--"
        def add_arg(name, **kwargs):
            temp = cmdPrefix + name
            parser.add_argument(temp, action = "store", dest = name, **kwargs)

        def add_Bool_argument(name : str, default_value : bool, help_text : str):
            if (False):
                add_arg(name, type = int, dest = name, default = default_value, help = help_text)
            else:
                add_arg(name, type = inkex.Boolean) # default value is specified in inx file
            return
        
        add_arg("unit",        type = str, default = DEFAULT_UNIT, help = "Measurement Units (px, mm, cm, in)")
        add_arg("schroff",     type = int, default = 0, help = "Enable Schroff mode")
        add_arg("rail_height", type = float, default = 10.0, help = "Height of rail")
        add_arg("rail_mount_depth", type = float, default = 17.4, help = "Depth at which to place hole for rail mount bolt")
        add_arg("rail_mount_centre_offset", type = float, default = 0.0, help = "How far toward row centreline to offset rail mount bolt (from rail centreline)")
        add_arg("rows",        type = int, default = 0, help = "Number of Schroff rows")
        add_arg("hp",          type = int, default = 0, help = "Width (TE/HP units) of Schroff rows")
        add_arg("row_spacing", type = float, default = 10.0, help = "Height of rail")

        add_arg("length",      type = str, default = DEFAULT_LENGTH, help = "Length of Box")
        add_arg("width",       type = str, default = DEFAULT_WIDTH, help = "Width of Box")
        add_arg("height",      type = str, default = DEFAULT_HEIGHT, help = "Height of Box") 
        add_arg("tab",         type = str, default = DEFAULT_TAB_WIDTH, help = "Nominal Tab and Slot Width")
        add_arg("kerf",        type = str, default = DEFAULT_KERF, help = "Kerf (width of cut)")
        add_arg("spacing",     type = str, default = DEFAULT_SPACE_BETWEEN_PARTS, help = "Space Between Parts")
        add_arg("dimpleheight",type = str, default = "0", help = "Tab Dimple Height")
        add_arg("dimplelength",type = str, default = "0", help = "Tab Dimple Tip Length")
        add_arg("thickness",   type = str, default = HAIRLINE_STROKE, help = "Thickness of Material")
            
        add_arg("my_notebook", type = str, default = "empty name", help = "Notebook page")
        
        add_Bool_argument("showKerf",       False, "Show kerf outline for debugging")
        add_Bool_argument("dogbone",        False, "Use Dogbone (i.e. CNC cutting)")
        add_Bool_argument("inside",         False, "Use Inside dimensions")
        add_Bool_argument("fixedSizeTabs",  False, "Fixed Size/Proportional Tabs")
        add_Bool_argument("divideredges",   True,  "Divider slots on edges")
        add_Bool_argument("facerect",       True,  "Draw face rectangle outline")
        add_Bool_argument("dividerrect",    True,  "Draw divider rectangle outline")

        add_arg("hairline",    type = int, default = 0, help = "Line Thickness")
        
        add_Bool_argument("open_top",        False, "Is top face open?")
        add_Bool_argument("open_bottom",     False, "Is bottom face open?")
        add_Bool_argument("open_left",       False, "Is left face open?")
        add_Bool_argument("open_right",      False, "Is right face open?")
        add_Bool_argument("open_front",      False, "Is front face open?")
        add_Bool_argument("open_back",       False, "Is back face open?")
        
        add_arg("tabsymmetry", type = int, default = TabSymmetry.XY_SYMMETRIC_BIG, help = "Taabbing Types")
        add_arg("style",       type = int, default = LayoutStyle.COMPACT, help = "Layout Style")
        add_arg("keydiv",      type = int, default = DividerKeys.ALL, help = "Key divider into sides")      
        
        add_arg("div_l",       type = int, default = 0, help = "Dividers (left-right plane)")
        add_arg("div_w",       type = int, default = 0, help = "Dividers (front-back plane)")
        add_arg("div_h",       type = int, default = 0, help = "Dividers (top-bottom plane)")
        return
    
    def use_Inkscape_Extension_to_Create_TabbedBox() -> int:

        # def newGroup(canvas : inkex.Effect()):
        #     """Create a new group"""
        #     panelId = canvas.svg.get_unique_id('panel')
        #     group = canvas.svg.get_current_layer().add(inkex.Group(id=panelId))
        #     return group
                

        class BoxMakerEffect(inkex.Effect):

            def add_arguments(self, parser: object):
                add_parser_arguments_Extension(parser, DEFAULT_UNIT)
                return

            def __init__(self):
                # Call the base class constructor.
                inkex.Effect.__init__(self)
                return

            def effect(self):
                # Create BoxMakerCore instance and configure it
                core = getBoxMakerCore()

                # Get script's option values and transfer to core
                core.parms = self.options
                normalize_parameters(core.parms)

                # Generate the box using core functionality
                if False:
                    svg_string_content = core.generate_file_svg()
                else:
                    svg_string_content = core.generate_box_SVG()

                _svg = SvgString("")
                group_start(_svg, "the_box")
                _svg.s += svg_string_content
                group_end(_svg)
                svg_string_content = _svg.s
                            
                # inkex.utils.debug(f"Boxmaker extension - generate SVG finished. Size {len(svg_string_content)}")
                        
                svg_element = etree.fromstring(svg_string_content)
                current_layer = self.svg.get_current_layer()
                current_layer.append(svg_element)
                
                # inkex.utils.debug(repr(svg_element))
                # group = newGroup(self)
                # group.add(svg_element)
                # inkex.utils.debug(f"Boxmaker extension - svg string added to main file")
        
        def handleParameterError(exceptionType : str, e : str, tip : str = ""):
            err = f"❌  {exceptionType} Error: {e}"
            if (len(tip) > 0):
                err += "\n  💡 Tip: " + tip
            raise inkex.AbortExtension(err) from e

        try:
                    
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
            return

        except DimensionError as e:
            handleParameterError('DimensionX', e)

        except TabSizeError as e:
            handleParameterError('Tab', e, "Use tab values between material thickness and dimension")

        except MaterialError as e:
            handleParameterError('Material', e, "Material thickness should be much smaller than box dimensions")

        # except Exception as e:
        #     printExceptionError('Unexpected', e)
        #     sys.exit(1)

        else:
            pass                                                                