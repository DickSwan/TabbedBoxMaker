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

from boxmaker_conversions import toRawNumber, toPrettyValue

from boxmaker_exceptions import (
    BoxMakerError,
    DimensionError,
    TabSizeError,
    MaterialError,
    UUnitError,
)

from boxmaker_constants import (
    DEFAULT_FILL_COLOR,
    BoxType,
    TabType,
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

def newGroup(canvas):
    # Create a new group and add element created from line string
    panelId = canvas.svg.get_unique_id("panel")
    group = canvas.svg.get_current_layer().add(inkex.Group(id=panelId))
    return group

def getLine(XYstring):
    line = inkex.PathElement()
    line.style = get_style(PathStyles.EDGE_LINES)
    line.path = XYstring
    return line

def getCircle(r, c):
    (cx, cy) = c
    log("putting circle at (%d,%d)" % (cx, cy))
    circle = inkex.PathElement.arc((cx, cy), r)
    circle.style = get_style(PathStyles.EDGE_LINES)
    return circle


# CLI support


def add_parser_arguments_Extension(parser: object, units=str):

    # def getRawValue(value) -> float:
    #     return toRawNumber(value, units)
        
    def getRawValue(value) -> float:
        return value

    parser.add_argument("--unit",        action="store", type=str, dest="unit", default=DEFAULT_UNIT, help="Measure Units (px, mm, cm, in)")
    parser.add_argument("--schroff",     action="store", type=int, dest="schroff", default=0, help="Enable Schroff mode")
    parser.add_argument("--rail_height", action="store", type=float, dest="rail_height", default=10.0, help="Height of rail")
    parser.add_argument("--rail_mount_depth", action="store", type=float, dest="rail_mount_depth", default=17.4, help="Depth at which to place hole for rail mount bolt")
    parser.add_argument("--rail_mount_centre_offset", action="store", type=float, dest="rail_mount_centre_offset", default=0.0, help="How far toward row centreline to offset rail mount bolt (from rail centreline)")
    parser.add_argument("--rows",        action="store", type=int, dest="rows", default=0, help="Number of Schroff rows")
    parser.add_argument("--hp",          action="store", type=int, dest="hp", default=0, help="Width (TE/HP units) of Schroff rows")
    parser.add_argument("--row_spacing", action="store", type=float, dest="row_spacing", default=10.0, help="Height of rail")
    parser.add_argument("--inside",      action="store", type=int, dest="inside",    default=0, help="Int or Ext Dimension")

    parser.add_argument("--length",      action="store", type=str, dest="length",    default=getRawValue(DEFAULT_LENGTH), help="Length of Box")
    parser.add_argument("--width",       action="store", type=str, dest="width",     default=getRawValue(DEFAULT_WIDTH), help="Width of Box")
    parser.add_argument("--depth",       action="store", type=str, dest="height",    default=getRawValue(DEFAULT_HEIGHT), help="Height of Box")  # # # ???? 'height' vs 'depth' ??
    parser.add_argument("--tab",         action="store", type=str, dest="tab",       default=getRawValue(DEFAULT_TAB_WIDTH), help="Nominal Tab Width")
    parser.add_argument("--kerf",        action="store", type=str, dest="kerf",    default=getRawValue(DEFAULT_KERF), help="Kerf (width of cut)")
    parser.add_argument("--spacing",     action="store", type=str, dest="spacing",   default=getRawValue(DEFAULT_SPACE_BETWEEN_Parts), help="Space Between Parts")
    parser.add_argument("--dimpleheight", action="store",type=str, dest="dimpleheight", default=getRawValue(0), help="Tab Dimple Height")
    parser.add_argument("--dimplelength", action="store",type=str, dest="dimplelength", default=getRawValue(0), help="Tab Dimple Tip Length")
    parser.add_argument("--thickness",   action="store", type=str, dest="thickness", default=getRawValue(hAIRLINE_STROKE), help="Thickness of Material")

    parser.add_argument("--equal_sized_tabs", action="store", type=int, dest="fixedSizeTabs", default=0, help="Fixed Size/Proportional Tabs")
    parser.add_argument("--tabsymmetry", action="store", type=int, dest="tabsymmetry", default=0, help="Tab style")
    parser.add_argument("--tabtype",     action="store", type=int, dest="tabtype",    default=0, help="Tab type: regular or dogbone")
    parser.add_argument("--hairline",    action="store", type=int, dest="hairline",   default=0, help="Line Thickness")
    parser.add_argument("--boxtype",     action="store", type=int, dest="boxtype",    default=BoxType.FULL_BOX, help="Select which sides of box to create")
    parser.add_argument("--div_l",       action="store", type=int, dest="div_l",      default=0, help="Dividers (Length axis)")
    parser.add_argument("--div_w",       action="store", type=int, dest="div_w",      default=0, help="Dividers (Width axis)")
    parser.add_argument("--div_h",       action="store", type=int, dest="div_h",      default=0, help="Dividers (Height axis)")
    parser.add_argument("--keydiv",      action="store", type=int, dest="keydiv",     default=KeyDividerType.NONE, help="Key dividers into walls/floor")
    parser.add_argument("--optimize",    action="store", type=inkex.utils.Boolean, dest="optimize", default=True, help="Optimize paths")
    return

    """Dump 'length'parameters in various formats for debugging"""

    names = {
        #'unit', #'inside', "length", "width", "height", "thickness", "kerf", "tab", #'style', #'boxtype', #'tabtype', #'div_l', #'div_w', #'div_h', #'keydiv', #'output',
    }
    for name in names:
        value = getattr(parser, name)
        print(f"{name}: {value} ")
    return


def create_cli_parser() -> object:
    """Create command line argument parser"""
    parser = argparse.ArgumentParser(description = "Generate tabbed box SVG files")
    return parser


def main():
    """Main CLI function"""
    # Check if we're being run as CLI (no Inkscape SVG input)

    # force stdin and stdout to use "utf-8"
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")

    # Simple check: if we have CLI-style arguments, run in CLI mode
    cli_args = [
        "--unit", "--length", "--width", "--height", "--thickness", "--kerf", "--tab", "--tabtype", "--div_l", "--div_w", "--div_h", "--inside", "--output", "--tabsymmetry", "--equal_sized_tabs", "--spacing", "--dimpleheight", "--dimplelength", "--hairline", "--boxtype", "--keydiv", "--optimize", # schroff parameters
        "--schroff", "--rail_height", "--rail_mount_depth", "--rail_height", "--rail_mount_depth", "--rail_mount_centre_offset", "--rows", "--hp", "--row_spacing",
    ]
    is_cli = any(arg in sys.argv for arg in cli_args)

    if not INKSCAPE_AVAILABLE or is_cli:
        # CLI mode
        parser = create_cli_parser()
        add_parser_arguments_CLI(parser, "--")
        parser.add_argument("--output", "-o", type=str, default="box.svg", help="Output SVG file")

        try:

            args, unknown = parser.parse_known_args()
            if (unknown is not None) and (len(unknown) > 0):
                for index, bad_parm in enumerate(unknown):
                    if (index % 2) == 0:
                        print(f"⚠️ Invalid CLI Parameter '{bad_parm}' ignored")

            # Create core instance and set parameters

            core = BoxMakerCore()
            unit = args.unit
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
            
                style        = args.style,
                boxtype      = args.boxtype,
                tabtype      = args.tabtype, 
                div_l        = args.div_l, 
                div_w        = args.div_w, 
                div_h        = args.div_h,  
                keydiv       = args.keydiv,
                inside       = True if args.inside else False
            )

            # Generate SVG
            svg_content = core.generate_file_svg()
            # Write to file
            with open(args.output, "w") as f:
                f.write(svg_content)

        except DimensionError as e:
            print(f"❌ Dimension Error: {e}")
            print("💡 Tip: All dimensions should be at least '40mm' for practical boxes")
            sys.exit(1)

        except TabSizeError as e:
            print(f"❌ Tab Error: {e}")
            print("💡 Tip: Use tabs between material thickness and dimension")
            sys.exit(1)

        except MaterialError as e:
            print(f"❌ Material Error: {e}")
            print("💡 Tip: Material thickness should be much smaller than box dimensions")
            sys.exit(1)

        except ValueError as e:
            print(f"S Value Error: {e}")
            sys.exit(1)
            
        except AssertionError as e:
            print(f"❌ Assertion Error: {e}")
            sys.exit(1)

        except Exception as e:
            print(f"❌ Unexpected Error: {e}")
            sys.exit(1)

        finally:
            print(f"✅ SVG file generated: {args.output}")

    else:
        # Inkscape extension mode
        effect = BoxMaker()
        effect.run()


if INKSCAPE_AVAILABLE:

    class BoxMaker(inkex.Effect):

        def __init__(self):
            # Call the base class constructor.
            inkex.Effect.__init__(self)
            # Define options - keeping original
            add_parser_arguments_Extension(self.parser)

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
            core.length    = toPrettyValue(toRawNumber(self.options.length, unit) + toRawNumber(self.options.kerf, unit), unit)
            core.width     = toPrettyValue(toRawNumber(self.options.width, unit)   + toRawNumber(self.options.kerf, unit), unit)
            core.height    = toPrettyValue(toRawNumber(self.options.height, unit) + toRawNumber(self.options.kerf, unit), unit)
            core.thickness = toPrettyValue(self.options.thickness, unit)
            core.tab       = toPrettyValue(self.options.tab, unit)
            core.kerf      = toPrettyValue(self.options.kerf, unit)
            core.spacing   = toPrettyValue(self.options.spacing, unit)
            core.dimpleheight = toPrettyValue(self.options.dimpleheight, unit)
            core.dimplelength = toPrettyValue(self.options.dimplelength, unit)

            # Set other options
            core.fixedSizeTabs = self.options.fixedSizeTabs
            core.tabsymmetry = self.options.tabsymmetry
            core.tabtype = self.options.tabtype
            core.style = self.options.style
            core.boxtype = self.options.boxtype
            core.div_l = self.options.div_l
            core.div_w = self.options.div_w
            core.div_h = self.options.div_h
            core.keydiv = self.options.keydiv
            core.optimize = self.options.optimize

            try:
                # Generate the box using core functionality
                svg = core.generate_file_svg()

            except ValueError as e:
                inkex.errormsg(_(str(e)))
                return


if __name__ == "__main__":

    main()
