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
    import inkex # pyright: ignore[reportMissingModuleSource, reportMissingImports]
except ImportError:
    inkex = None
    INKSCAPE_AVAILABLE = False


import gettext
_ = lambda x: x  # Simple fallback for translation
_ = gettext.gettext

#from typing import TextIO, IO

from boxmaker_core import createTabbedBoxFrom_CLI_List, BoxMakerCore

def log(text: str):
    if "SCHROFF_LOG" in os.environ:
        schroff_filename = str(os.environ.get("SCHROFF_LOG"))
        with open(schroff_filename, "a") as f:
            f.write(text + "\n")

def main() -> int:
    """Main CLI function"""
    
    # force stdin and stdout to use "utf-8"
    sys.stdin.reconfigure(encoding='utf-8')  # pyright: ignore[reportAttributeAccessIssue]
    sys.stdout.reconfigure(encoding='utf-8') # pyright: ignore[reportAttributeAccessIssue]

    # Simple check: if we have CLI-style arguments, run in CLI mode
    cli_args = [
        "--unit", "--length", "--width", "--height", "--thickness", "--kerf", 
        "--tab", "--dogbone", "--div_l", "--div_w", "--div_h", "--inside", 
        "--output", "--tabsymmetry", "--divkey", "--divideredges",
        "--fixedSizeTabs", "--spacing", "--dimpleheight", "--dimplelength", "--hairline", 
        "--opentop","--openbottom","--openleft","--openright","--openfront","--openback",

        # schroff parameters

        "--schroff", "--rail_height", "--rail_mount_depth", "--rail_height", 
        "--rail_mount_depth", "--rail_mount_centre_offset", "--rows", "--hp", "--row_spacing",
    ]
    is_CLI = any(arg in sys.argv for arg in cli_args)

    if INKSCAPE_AVAILABLE and not is_CLI:
        from boxmaker_effect import use_Inkscape_Extension_to_Create_TabbedBox
        return use_Inkscape_Extension_to_Create_TabbedBox()
    else:
        result = createTabbedBoxFrom_CLI_List(sys.argv, False)
        return isinstance(result, BoxMakerCore)

if __name__ ==  "__main__":

    main()
