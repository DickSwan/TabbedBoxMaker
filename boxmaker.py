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

import os
import sys


# Try to import Inkscape modules, fallback gracefully for CLI usage

INKSCAPE_AVAILABLE = True

try:
    import inkex  # pyright: ignore[reportMissingImports]
except ImportError:
    inkex = None
    INKSCAPE_AVAILABLE = False

try:
    from lxml import etree  # pyright: ignore[reportMissingImports]
except ImportError:
    etree = None

try:
    import boxmaker_effect  # pyright: ignore[reportMissingImports]
    from boxmaker_effect import use_Inkscape_Extension_to_Create_TabbedBox
except ImportError:
    pass


try:
    from lxml import etree  # pyright: ignore[reportMissingImports]
except ImportError:
    etree = None


import gettext
_ = lambda x: x  # Simple fallback for translation
_ = gettext.gettext
   
from boxmaker_core import createTabbedBoxFrom_CLI_List

def log(text):
    if "SCHROFF_LOG" in os.environ:
        with open(os.environ.get("SCHROFF_LOG"), "a") as f:
            f.write(text + "\n")

def main() -> int:
    """Main CLI function"""
    
    # force stdin and stdout to use "utf-8"
    sys.stdin.reconfigure(encoding = "utf-8")
    sys.stdout.reconfigure(encoding = "utf-8")

    # Simple check: if we have CLI-style arguments, run in CLI mode
    cli_args = [
        "--unit", "--length", "--width", "--height", "--thickness", "--kerf", 
        "--tab", "--dogbone", "--div_l", "--div_w", "--div_h", "--inside", 
        "--output", "--tabsymmetry", "--divkey", "--divideredges", "--dividerrect", "--facerect",
        "--fixedSizeTabs", "--spacing", "--dimpleheight", "--dimplelength", "--hairline", 
        "--opentop","--openbottom","--openleft","--openright","--openfront","--openback",

        # schroff parameters

        "--schroff", "--rail_height", "--rail_mount_depth", "--rail_height", 
        "--rail_mount_depth", "--rail_mount_centre_offset", "--rows", "--hp", "--row_spacing",
    ]
    is_CLI = any(arg in sys.argv for arg in cli_args)

    if INKSCAPE_AVAILABLE and not is_CLI:
        return use_Inkscape_Extension_to_Create_TabbedBox()
    else:
        result = createTabbedBoxFrom_CLI_List(sys.argv, False)
        return result

if __name__ ==  "__main__":

    main()
