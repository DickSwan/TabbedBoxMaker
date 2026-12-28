#!/usr/bin/env python3
"""
Example CLI usage of the BoxMakerEffect
Demonstrates how to use the boxmaker from command line
"""

import sys
import os
import subprocess

from boxmaker_constants import LayoutStyle, TopShape, SideShape, DividerKeys, DIRECTORY_FOR_TEST_FILES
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

def run_divider_examples(directory : str = DIRECTORY_FOR_TEST_FILES) -> bool:
    """Run a set of CLI command examples"""

    print("\nBoxMakerEffect Divider Test Examples")
    print("=" * 50)
    
    # Ensure test_assets directory exists

    os.makedirs(directory, exist_ok = True)  

    examples = [                  
        {
            "description": "Front + Side Divider Both Bad",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                    f"--thickness 6mm --tab 60px --laser  "
                    f"--div_front 4 --div_side 1 --keydiv {DividerKeys.ALL} "
                    "--top_shape both "
                    "--side_shape symmetric "
                    "--output 'test_assets/frontSideDivider_Both_Bad.svg'"
        },  
                 
        {
            "description": "Front + Top Divider Both",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                    f"--thickness 6mm --tab 60px --laser  "
                    f"--div_front 4 --div_top 1 --keydiv {DividerKeys.ALL} "
                    "--top_shape both "
                    "--side_shape symmetric "
                    "--no-bottom_visible --top_visible "
                    "--output 'test_assets/front_TopDivider_Both.svg'"
        },        
        {
            "description": "Front + Top Divider Big",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                    f"--thickness 6mm --tab 60px --laser  "
                    f"--div_front 4 --div_top 1 --keydiv {DividerKeys.ALL} "
                    "--top_shape big "
                    "--side_shape symmetric "
                    "--no-bottom_visible --top_visible "
                    "--output 'test_assets/front_TopDivider_Big.svg'"
        },        
        {
            "description": "Front + Top Divider Small",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                    f"--thickness 6mm --tab 60px --laser  "
                    f"--div_front 4 --div_top 1 --keydiv {DividerKeys.ALL} "
                    "--top_shape small "
                    "--side_shape symmetric "
                    "--no-bottom_visible --top_visible "
                    "--output 'test_assets/front_TopDivider_Small.svg'"
        },
                
        {
            "description": "Front + Side Divider Both",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                    f"--thickness 6mm --tab 60px --laser  "
                    f"--div_front 4 --div_side 1 --keydiv {DividerKeys.ALL} "
                    "--top_shape both "
                    "--side_shape symmetric "
                    "--output 'test_assets/frontSideDivider_Both.svg'"
        },                
        {
            "description": "Front + Side Divider Small",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                    f"--thickness 6mm --tab 60px --laser  "
                    f"--div_front 4 --div_side 1 --keydiv {DividerKeys.ALL} "
                    "--top_shape small "
                    "--side_shape symmetric "
                    "--output 'test_assets/frontSideDivider_Small.svg'"
        },                
        {
            "description": "Front + Side Divider Big",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                    f"--thickness 6mm --tab 60px --laser  "
                    f"--div_front 4 --div_side 1 --keydiv {DividerKeys.ALL} "
                    "--top_shape big "
                    "--side_shape symmetric "
                    "--output 'test_assets/frontSideDivider_Big.svg'"
        },        

        {
            "description": "Left-Right Plane Divider Symmetric Small",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                    "--thickness 6mm --tab 60px --laser  "
                    f"--div_side 3 --div_front 1 --keydiv {DividerKeys.ALL} "
                    "--top_shape both "
                    "--side_shape symmetric "
                    "--output 'test_assets/leftRightDivider_symmetric_small.svg'"
        },        

        {
            "description": "Left-Right Plane Divider Asymmetric Big",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                    "--thickness 6mm --tab 60px --laser  "
                    f"--div_side 3 --div_front 1 --keydiv {DividerKeys.ALL} "
                    "--top_shape big "
                    "--side_shape asymmetric "
                    "--output 'test_assets/leftRightDivider_asymmetric_big.svg'"
        },
               
        {
            "description": "Left-Right Plane Divider Asymmetric Big",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                    "--thickness 6mm --tab 60px --laser  "
                    f"--div_side 3 --div_front 1 --keydiv {DividerKeys.ALL} "
                    "--top_shape both "
                    "--side_shape asymmetric "
                    "--output 'test_assets/leftRightDivider_asymmetric_both.svg'"
        },
        
        {
            "description": "Left-Right Plane Divider Asymmetric Small",
            "cmd" : "--unit px --length 1000 --width 800 --height 500 --spacing 15px "
                    "--thickness 6mm --tab 60px --laser  "
                    f"--div_side 3 --div_front 1 --keydiv {DividerKeys.ALL} "
                    "--top_shape small "
                    "--side_shape asymmetric "
                    "--output 'test_assets/leftRightDivider_asymmetric_small.svg'"
        },
    ]

    print(f"\nGenerate files in directory '{directory}' for manual inspection:")
    success_count = 0
    count = 0
    for example in examples:      
        count += 1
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
        break

    if success_count == count: #len(examples):
        print("✅ All Divider Test examples generated successfully!")
        return True
    else:
        print(f"❌ {len(examples) - success_count} CLI examples failed")
        return False

def main():
    """Run CLI examples"""

    sys.stdin.reconfigure(encoding='utf-8')  # pyright: ignore[reportAttributeAccessIssue]
    sys.stdout.reconfigure(encoding='utf-8') # pyright: ignore[reportAttributeAccessIssue]

    run_divider_examples()

if __name__ == '__main__':
    main()
