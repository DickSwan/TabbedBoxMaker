#!/usr/bin/env python3
"""
Example CLI usage of the BoxMakerEffect
Demonstrates how to use the boxmaker from command line
"""

import sys
import os
import subprocess

from boxmaker_constants import LayoutStyle, TabSymmetry, DividerKeys, DIRECTORY_FOR_TEST_FILES
from boxmaker_core import splitCommmandStr

def run_example(description : str, cmd : str) -> bool:
    """Run a single example on a separate subprocess"""

    # collect output file

    indx = cmd.find("--output ")
    if (indx >= 0):
        fname = cmd[indx + 9:]
        fname = splitCommmandStr(fname)[0]
        split = fname.split('/')
        shortfname = split[-1]
    else:
        shortfname = ""

    try:
        # Run the boxmaker with the given arguments
        # cmd_str = f"'{sys.executable}' boxmaker.py {cmd}"
        # cmd_str = f"boxmaker.py {cmd}"
        split_cmds = splitCommmandStr(cmd)
        result = subprocess.run([sys.executable, 'boxmaker.py'] + split_cmds, 
                              shell=False, 
                              check=True, 
                              capture_output=True, 
                              encoding='utf-8', 
                              text=True)
 
    except subprocess.CalledProcessError as e:
        print(f"Error: {e}")
        if e.stdout:
            print(f"Output XXXXX: {e.stdout}")
        if e.stderr:
            print(f"Error Output: {e.stderr}")
        if len(shortfname) > 0:
            print(f"    ❌ {shortfname} :: {description}")
        return False
   
    else:
        if len(shortfname) > 0:
            print(f"    ✅ {shortfname} :: {description}")

    temp = result.stdout # '\n' may be added by inskcape, remove it for cleaner output
    if (len(temp) > 1) and (temp[-1] == '\n'):
        temp = temp[:-1]

    if len(temp) > 0:
        print(temp)
    if result.stderr:
        print(f"\n   ⚠️ : {result.stderr}")
    return True
    

global run_with_help_parameter
def run_with_help_parameter():
    # Verify "--help" parameter works
    
    print("\nTest Output of '--help' argument\n")

    try:
        run_example("Test Help", "--help")

    except SystemExit as e:
        print(f"Intercepted exit request! Code: {e.code}")      

    else:  
        pass     
    return

def run_CLI_examples(directory : str = DIRECTORY_FOR_TEST_FILES) -> bool:
    """Run a set of CLI command examples"""

    print("\nBoxMakerEffect CLI Examples")
    print("=" * 50)
    
    # Ensure test_assets directory exists

    os.makedirs(directory, exist_ok = True)  

    examples = [    
        {
            "description": "Basic box for CNC",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                    "--thickness 6mm --kerf 2mm --tab 60px --CNC "
                    f"--div_front 3 --keydiv {DividerKeys.ALL}  "
                    "--output 'test_assets/basic_CNC_box.svg'"
        },
                        
        {
            "description": "Basic box for laser",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                    "--thickness 6mm --kerf 0 --tab 60px --laser  "
                    f"--div_front 3 --keydiv {DividerKeys.ALL}  "
                    "--output 'test_assets/basic_laser_box.svg'"
        },

        {
            "description": "Same box but for CNC with dogbone",
            "cmd" : "--unit mm --length 100 --width 80 --height 50 "
                     "--thickness 3 --tab 6 --kerf 2mm --CNC "
                     "--output 'test_assets/basic_CNC2_box.svg'"
        },

                {
            "description": "Basic box for laser with div_top (top-bottom)",
            "cmd" : "--unit px --length 1860 --width 810 --height 510 --spacing 15px "
                    "--thickness 6mm --kerf 0 --tab 6mm --laser " 
                    f"--div_top 3 --keydiv {DividerKeys.WALLS} --style {LayoutStyle.SEPARATED} "
                    f"--tabsymmetry {TabSymmetry.XY_SYMMETRIC_BIG} "
                    " --output 'test_assets/basic_laser_box_div_top1.svg'"
        },

        {
            "description": "Basic box for laser with div_top (top-bottom)",
            "cmd" : "--unit px --length 1860 --width 810 --height 510 --spacing 15px "
                    " --thickness 6mm --kerf 0 --tab 6mm --laser "
                    f" --div_top 2 --keydiv {DividerKeys.ALL} --style {LayoutStyle.SEPARATED} " 
                    f" --tabsymmetry {TabSymmetry.XY_SYMMETRIC_SMALL} "
                    " --output 'test_assets/basic_laser_box_div_top2.svg'"
        },

        {
            "description": "Basic box for laser with div_top (top-bottom)",
            "cmd" : "--unit px --length 1860 --width 810 --height 510 --spacing 15px "
                    " --thickness 6mm --kerf 0 --tab 6mm --laser  "
                    f" --div_top 2 --keydiv {DividerKeys.ALL} --style {LayoutStyle.SEPARATED}  "
                    f" --tabsymmetry {TabSymmetry.ROTATE_SYMMETRIC} "
                    " --output 'test_assets/basic_laser_box_div_top.svg'"
        },

        {
            "description": "Basic box for laser with div_front (front-back)",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                     "--thickness 6mm --kerf 0 --tab 6mm --laser  "
                     f"--div_front 3 --keydiv {DividerKeys.ALL}  "
                     "--output 'test_assets/basic_laser_box_div_front.svg'"
        },

        {
            "description": "Basic box for laser with div_side (left-right)",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                     "--thickness 6mm --kerf 0 --tab 6mm --laser  "
                     f"--div_side 3 --keydiv {DividerKeys.ALL}  "
                     "--output 'test_assets/basic_laser_box_div_side.svg'"
        },  

        {
            "description": "Box with (2 length 1 width 10px spacing)",
            "cmd" : "--unit mm --length 120 --width 100 --height 60 " 
                     "--thickness 3 --tab 10 "
                     "--spacing 10px "
                     f"--div_front 1 --div_side 2 --div_top 0 --style {LayoutStyle.SEPARATED} " 
                     f"--kerf 2mm --CNC --tabsymmetry {TabSymmetry.ROTATE_SYMMETRIC} "
                     "--output 'test_assets/box_with_dividers_10px.svg'"
       },
       
        # {
        #     "description": "Box with (2 length 1 width 10px spacing)",
        #     "cmd" : "--unit mm --length 180 --width 180 --height 60 " 
        #              "--thickness 3 --tab 10 "
        #              "--spacing 10px "
        #              f"--div_front 7 --div_side 5 --div_top 0 --style {LayoutStyle.DEBUG} " 
        #              f"--kerf 2mm --CNC --tabsymmetry {TabSymmetry.ROTATE_SYMMETRIC} "
        #              "--output 'test_assets/box_with_dividers_debug.svg'"
        # },

        {
            "description": "Box with (2 length 1 width 20px spacing)",
            "cmd" : "--unit mm --length 120 --width 100 --height 60  "
                     "--thickness 3 --kerf 0 --tab 10 "
                     "--spacing 20px "
                    f"--div_front 3 --div_side 1 --div_top 0 --style {LayoutStyle.SEPARATED} " 
                     "--output 'test_assets/box_with_dividers_20px.svg'"
        },
       
        {
            "description": "Box with (2 length 1 width 30px spacing)",
            "cmd" : "--unit mm --length 120 --width 100 --height 60  "
                     "--thickness 3 --kerf 0 --tab 10 "
                     "--spacing 30px "
                     f"--div_front 3 --div_side 1 --div_top 0 --style {LayoutStyle.SEPARATED} " 
                     "--output 'test_assets/box_with_dividers_30px.svg'"
        },

       {
            "description": "Box with (2 length 1 width)",
            "cmd" : "--unit mm --length 120 --width 100 --height 60 " 
                     "--thickness 3 --kerf 0 --tab 10 "
                     f"--div_front 2 --div_side 1 --div_top 0 --style {LayoutStyle.COMPACT} " 
                     "--output 'test_assets/box_with_dividers.svg'"
        },
       
        {
            "description": "Thick material box (6mm plywood)",
            "cmd" : "--unit mm --length 150 --width 100 --height 75 " 
                     "--thickness 6 --kerf 0 --tab 15 "
                     "--output 'test_assets/thick_material_box.svg'"
        },

        {
            "description": "Inside dimensions box",
            "cmd" : "--unit mm --length 100 --width 80 --height 50 " 
                     "--thickness 3 --kerf 0 --tab 15 --inside "
                     "--output 'test_assets/inside_dimensions_box.svg'"
        },

        {
            "description": "Compact layout style",
            "cmd" : "--unit mm --length 100 --width 80 --height 50 "
                     f"--thickness 3 --kerf 0 --tab 15 --style {LayoutStyle.COMPACT} "
                     "--output 'test_assets/compact_layout_box.svg'"
        },

        {
            "description": "Use of {in | cm | mm | px}, in CLI parameters",
            "cmd" : "--unit px --length 100mm --width 80mm --height 50mm  "
                     "--thickness 3mm --kerf 0mm --tab 15mm --laser " 
                     "--output 'test_assets/basic_uunit_px.svg'"
        },
      
        {
            "description": "Use of {in | cm | mm | px}, in CLI parameters",
            "cmd" : "--unit mm --length 100mm --width 80mm --height 50mm " 
                     "--thickness 3mm --kerf 0mm --tab 15mm --laser " 
                     "--output 'test_assets/basic_uunit_mm.svg'"
        },
      
        {
            "description": "Use of {in | cm | mm | px}, in CLI parameters",
            "cmd" : "--unit cm --length 100mm --width 80mm --height 50mm " 
                     "--thickness 3mm --kerf 0mm --tab 15mm --laser " 
                     "--output 'test_assets/basic_uunit_cm.svg'"
        },
           
        {
            "description": "Use of {in | cm | mm | px}, in CLI parameters",
            "cmd" : "--unit in --length 100mm --width 80mm --height 50mm  "
                     "--thickness 3mm --kerf 0mm --tab 15mm --laser " 
                     "--output 'test_assets/basic_uunit_in.svg'"
        },
                         
        {
            "description": "Euchre Box - COMPACT",
            "cmd" : "--unit mm     --length 2.5in --width 2.25in --height 3.5in "
                    f"--thickness 0.06125in --kerf 0     --tab 0.15in --style {LayoutStyle.COMPACT} "
                    f"--div_front 2     --div_side 0 --div_top 0 --keydiv {DividerKeys.WALLS} "
                    "--output 'test_assets/Euchre_Box Compact.svg'"
        },

        {
            "description": "Euchre Box - SEPARATED",
            "cmd" : "--unit mm      --length 2.5in --width 2.25in --height 3.5in "
                     f"--thickness 0.06125in  --kerf 0     --tab 0.15in  --style {LayoutStyle.SEPARATED} "
                     f"--div_front 2      --div_side 0 --div_top 0 --keydiv {DividerKeys.WALLS} "
                    "--output 'test_assets/Euchre_Box Separated.svg'"
        },

        {
            "description": "Euchre Box",
            "cmd" : "--unit mm      --length 2.5in --width 2.25in --height 3.5in "
                     f"--thickness 0.06125in --kerf 0      --tab 0.15in --style {LayoutStyle.NESTED} "
                     f"--div_front 2     --div_side 0 --div_top 0 --keydiv {DividerKeys.WALLS} "
                     "--output 'test_assets/Euchre_Box Nested.svg'"
        },
    ]

    print(f"\nGenerate files in directory '{directory}' for manual inspection:")
    success_count = 0
    for example in examples:      
        description = example["description"]
        cli = example["cmd"]

        args = splitCommmandStr(cli)
        indx = cli.find("--output ")
        if (indx >= 0):
            fname = cli[indx + 9:]
            fname = splitCommmandStr(fname)[0]
            split = fname.split('/')
            shortfname = split[-1]
        else:
            shortfname = ""
        
        cmd = f'{cli} --description "{description}"'
        if run_example(description, cmd):
            success_count += 1
        # break

    if success_count == len(examples):
        print("✅ All CLI examples generated successfully!")
        return True
    else:
        print(f"❌ {len(examples) - success_count} CLI examples failed")
        return False

def main():
    """Run CLI examples"""

    sys.stdin.reconfigure(encoding='utf-8')  # pyright: ignore[reportAttributeAccessIssue]
    sys.stdout.reconfigure(encoding='utf-8') # pyright: ignore[reportAttributeAccessIssue]

    run_CLI_examples()

if __name__ == '__main__':
    main()
