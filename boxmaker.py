#! /usr/bin/env python -t
"""
Generates Inkscape SVG file containing box components needed to
CNC (laser/mill) cut a box with tabbed joints taking kerf and clearance into account

Refactored for testability while maintaining Inkscape compatibility

Original Tabbed Box Maker Copyright (C) 2011 elliot white
Refactoring for testability by GitHub Copilot 2025

[Previous changelog preserved...]
"""
__version__ = (
    "1.3"
    """ please report bugs, suggestions etc at https://github.com/paulh-rnd/TabbedBoxMaker """
)

from email import parser
import os
import sys
import argparse
from pathlib import Path

from boxmaker_core import (
    BoxMakerCore,
    getBoxMakerCore,
    adjustLineThickness,
    add_parser_arguments_CLI,
)

from boxmaker_conversions import toPixels, toPrettyValue

from boxmaker_exceptions import (
    BoxMakerError,
    DimensionError,
    TabSizeError,
    MaterialError,
    UUnitError,
    SoftwareError
)

from boxmaker_constants import (
    DEFAULT_FILL_COLOR,
    BoxType,
    TabSymmetry,
    LayoutStyle,
    KeyDividerType,
    DEFAULT_UNIT,
    DEFAULT_LENGTH,
    DEFAULT_WIDTH,
    DEFAULT_HEIGHT,
    DEFAULT_TAB_WIDTH,
    DEFAULT_FIXED_SIZE_TABS,
    DEFAULT_KERF,
    DEFAULT_SPACE_BETWEEN_Parts,
    DEFAULT_FILL_COLOR,
    DEFAULT_STROKE_COLOR,
    DEFAULT_DOCUMENT_WIDTH,
    DEFAULT_DOCUMENT_HEIGHT,
    DEFAULT_THICKNESS,
    hAIRLINE_STROKE,
    get_style,
    PathStyles,
    # MIN_TAB_TO_THICKNESS_RATIO, RECOMMENDED_MIN_TAB_TO_THICKNESS_RATIO,
    # MAX_TAB_TO_THICKNESS_RATIO, RECOMMENDED_MAX_TAB_TO_THICKNESS_RATIO,
)

global is_CLI

# Try to import Inkscape modules, fallback gracefully for CLI usage
try:
    import inkex

    # import 'C:\Program Files\Inkscape\share\inkscape\extensions\inkex'
    import simplestyle
    import gettext

    INKSCAPE_AVAILABLE = True
    _ = gettext.gettext
except ImportError:
    INKSCAPE_AVAILABLE = False
    _ = lambda x: x  # Simple fallback for translation

def log(text):
    if "SCHROFF_LOG" in os.environ:
        f = open(os.environ.get("SCHROFF_LOG"), "a")
        f.write(text + "\n")


# CLI support

is_CLI = False

def main():
    """Main CLI function"""
    # Check if we're being run as CLI (no Inkscape SVG input)

    # force stdin and stdout to use "utf-8"
    sys.stdin.reconfigure(encoding = "utf-8")
    sys.stdout.reconfigure(encoding = "utf-8")

    # Simple check: if we have CLI-style arguments, run in CLI mode
    cli_args = [
        "--unit", "--length", "--width", "--height", "--thickness", "--kerf", "--tab", "--dogbone", "--div_l", "--div_w", "--div_h", "--inside", 
        "--output", "--tabsymmetry", "--divideredges", "--dividerrect", "--facerect",
        "--fixed_size_tabs", "--spacing", "--dimpleheight", "--dimplelength", "--hairline", "--boxtype", "--keydiv", 
        # schroff parameters
        "--schroff", "--rail_height", "--rail_mount_depth", "--rail_height", "--rail_mount_depth", "--rail_mount_centre_offset", "--rows", "--hp", "--row_spacing",
    ]
    is_CLI = any(arg in sys.argv for arg in cli_args)


    if INKSCAPE_AVAILABLE and not is_CLI:
        # Inkscape extension mode
        effect = BoxMaker()
        effect.run()
    
    # CLI mode
    
    def create_cli_parser() -> object:
        """Create command line argument parser"""
        parser = argparse.ArgumentParser(description = "Generate tabbed box SVG files")
        return parser
    
    parser = create_cli_parser()
    add_parser_arguments_CLI(parser, "--")
    parser.add_argument("--output", "-o", type = str, default = "box.svg", help = "Output SVG file")
    parser.add_argument("--description", "-d", type = str, default = "Box", help = "Description of the box")

    def getFilename(longName : str) -> str:
        split = longName.split('/')
        return split[-1]
    
    def printExceptionError(args, exceptionType : str, e : str):
        print(f"  ❌ {getFilename(args.output)}:: {exceptionType} Error: {e}  :: {args.description}")
        return
        
    try:

        try:
            helpPrinted = False
            args, unknown = parser.parse_known_args()

        except SystemExit as e:
            if e.code == 0:
                # sys.Exit(0) when '--help' parameter used
                helpPrinted = True
            args = None
            unknown = None
            # print(f"'SystemExit: {e}")
            return


        # SVG file generation

        if (unknown is not None) and (len(unknown) > 0):
            for index, bad_parm in enumerate(unknown):
                if (index % 2) ==  0:
                    print(f"⚠️ Invalid CLI Parameter '{bad_parm}' ignored")

        # Create core instance and set parameters

        core = BoxMakerCore()
        unit = args.unit
        match args.tabsymmetry:
            case TabSymmetry.XY_SYMMETRIC_BIG:     args.tabsymmetry = TabSymmetry.XY_SYMMETRIC_BIG
            case TabSymmetry.ROTATE_SYMMETRIC:     args.tabsymmetry = TabSymmetry.ROTATE_SYMMETRIC
            case TabSymmetry.XY_SYMMETRIC_SMALL:   args.tabsymmetry = TabSymmetry.XY_SYMMETRIC_SMALL
            case TabSymmetry.ANTI_SYMMETRIC:       args.tabsymmetry = TabSymmetry.ANTI_SYMMETRIC

        core.setParametersForCLI(
            unit         = args.unit, 
            
            length       = args.length, 
            width        = args.width, 
            height       = args.height,
            thickness    = args.thickness,
            kerf         = args.kerf, 
            spacing      = args.spacing,
            tab          = args.tab, 
            dimpleheight = args.dimpleheight,
            dimplelength = args.dimplelength,
            tabsymmetry  = args.tabsymmetry,
            dividerrect  = (hasattr(args, 'dividerrect') and args.dividerrect),
            facerect     = (hasattr(args, 'facerect') and args.facerect),
            style        = args.style,
            boxtype      = args.boxtype,
            dogbone      = (hasattr(args, 'CNC') and args.CNC),

            div_l        = args.div_l, 
            div_w        = args.div_w, 
            div_h        = args.div_h,  
            keydiv       = args.keydiv,
            
            inside       = (hasattr(args, 'inside') and args.inside) ,
        )

        # Generate SVG
        svg_content = core.generate_file_svg()
        # Write to file
        with open(args.output, "w") as f:
            f.write(svg_content)

    
    except DimensionError as e:
        printExceptionError(args, 'Dimension', e)
        print("  💡 Tip: All dimensions should be at least '40mm' for practical boxes")
        sys.exit(1)

    except TabSizeError as e:
        printExceptionError(args, 'Tab', e)
        print("  💡 Tip: Use tab values between material thickness and dimension")
        sys.exit(1)


    except MaterialError as e:
        printExceptionError(args, 'Material', e)
        print("  💡 Tip: Material thickness should be much smaller than box dimensions")
        sys.exit(1)

    except ValueError as e:
        printExceptionError(args, 'Value', e)
        sys.exit(1)
        
    except AssertionError as e:
        printExceptionError(args, 'Assertion', e)
        sys.exit(1)

    except SoftwareError as e:
        printExceptionError(args, 'Software', e)
        sys.exit(1)

    except Exception as e:
        printExceptionError(args, 'Unexpected', e)
        sys.exit(1)

    else:
        # No exceptions encountered
        if not helpPrinted:
            print(f"  ✅ {getFilename(args.output)} :: ({args.description})")
    
    return



if INKSCAPE_AVAILABLE:

    class BoxMaker(inkex.Effect):

        def add_parser_arguments_Extension(self, parser: object, units = str):

            def getPixels(value) -> float:
                return toPixels(value, units)
                         
            cmdPrefix = "--"
            def add_arg(name, **kwargs):
                temp = cmdPrefix + name
                parser.add_argument(temp, action = "store", dest = name, **kwargs)

            def add_Bool_argument(name : str, default_value : bool, help_text : str):
                if (is_CLI):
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

            add_arg("length",      type = str, default = getPixels(DEFAULT_LENGTH), help = "Length of Box")
            add_arg("width",       type = str, default = getPixels(DEFAULT_WIDTH), help = "Width of Box")
            add_arg("depth",       type = str, default = getPixels(DEFAULT_HEIGHT), help = "Height of Box")  # # # ???? 'height' vs 'depth' ??
            add_arg("tab",         type = str, default = getPixels(DEFAULT_TAB_WIDTH), help = "Nominal Tab and Slot Width")
            add_arg("kerf",        type = str, default = getPixels(DEFAULT_KERF), help = "Kerf (width of cut)")
            add_arg("spacing",     type = str, default = getPixels(DEFAULT_SPACE_BETWEEN_Parts), help = "Space Between Parts")
            add_arg("dimpleheight",type = str, default = getPixels(0), help = "Tab Dimple Height")
            add_arg("dimplelength",type = str, default = getPixels(0), help = "Tab Dimple Tip Length")
            add_arg("thickness",   type = str, default = getPixels(hAIRLINE_STROKE), help = "Thickness of Material")
                
            add_Bool_argument("inside",         False, "Inside dimensions")
            add_Bool_argument("fixed_size_tabs",False, "Fixed Size/Proportional Tabs")
            add_Bool_argument("tabsymmetry",    False, "Tab style")
            add_Bool_argument("divideredges",   True,  "Divider slots on edges")
            add_Bool_argument("facerect",       True,  "Draw face rectangle outline")
            add_Bool_argument("dividerrect",    True,  "Draw divider rectangle outline")

            add_arg("hairline",    type = int, default = 0, help = "Line Thickness")
            add_arg("boxtype",     type = int, default = BoxType.FULL_BOX, help = "Select which sides of box to create")
            add_arg("div_l",       type = int, default = 0, help = "Dividers (left-right plane)")
            add_arg("div_w",       type = int, default = 0, help = "Dividers (front-back plane)")
            add_arg("div_h",       type = int, default = 0, help = "Dividers (top-bottom plane)")
            
            add_arg("keydiv",      type = int, default = KeyDividerType.NONE, help = "Key dividers into walls/floor")
            return
        
        def add_arguments(self, parser: object):
            self.add_parser_arguments_Extension(parser, 'mm')
            return

        def __init__(self):
            # Call the base class constructor.
            inkex.Effect.__init__(self)
            # Define options - keeping original
            # self.add_parser_arguments_Extension(self.pars)
            return

        def effect(self):
            # Create BoxMakerCore instance and configure it
            core = getBoxMakerCore()

            # Get script's option values and transfer to core

            # load unit measurement first
            unit = self.options.unit
            core.hairline = self.options.hairline
            adjustLineThickness(self.hairline)  # Set line thickness based on hairline option
            core.inside = self.options.inside

            # Convert units using Inkscape's unit conversion
            core.length    = toPrettyValue(toPixels(self.options.length, unit) + toPixels(self.options.kerf, unit), unit)
            core.width     = toPrettyValue(toPixels(self.options.width, unit)  + toPixels(self.options.kerf, unit), unit)
            core.height    = toPrettyValue(toPixels(self.options.height, unit) + toPixels(self.options.kerf, unit), unit)
            core.thickness = toPrettyValue(self.options.thickness, unit)
            core.tab       = toPrettyValue(self.options.tab, unit)
            core.kerf      = toPrettyValue(self.options.kerf, unit)
            core.spacing   = toPrettyValue(self.options.spacing, unit)
            core.dimpleheight = toPrettyValue(self.options.dimpleheight, unit)
            core.dimplelength = toPrettyValue(self.options.dimplelength, unit)

            # Set other options
            core.fixedSizeTabs      = self.options.fixedSizeTabs
            core.tabsymmetry        = self.options.tabsymmetry
            
            core.divideredges       = self.options.divideredges
            core.parms.dividerrect  = self.parms.dividerrect
            core.parms.facerect     = self.parms.facerect 
            core.dogbone            = self.options.dogbone
            core.style              = self.options.style
            core.boxtype            = self.options.boxtype
            core.div_l              = self.options.div_l
            core.div_w              = self.options.div_w
            core.div_h              = self.options.div_h
            core.keydiv             = self.options.keydiv

            try:
                # Generate the box using core functionality
                svg = core.generate_file_svg()

            except ValueError as e:
                inkex.errormsg(_(str(e)))
                return


if __name__ ==  "__main__":

    main()
