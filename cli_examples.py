#!/usr/bin/env python3
"""
Example CLI usage of the BoxMaker
Demonstrates how to use the boxmaker from command line
"""

import sys
import os
import subprocess
from pathlib import Path

from boxmaker_constants import BoxType,  LayoutStyle, KeyDividerType, TabSymmetry

def run_example(directory : str, args):
    """Run a single example"""

    for i, arg in enumerate(args):
        if (i + 1 < len(args)):
            if arg == '--description':
                description = args[i + 1]
  
            if arg == '--output':
                args[i + 1] = directory + args[i + 1]

   
    try:
        # Run the boxmaker with the given arguments
        result = subprocess.run([sys.executable, 'boxmaker.py'] + args, 
                              capture_output=True, encoding='utf-8', text=True, check=True)
        temp = result.stdout # '\n' added by inskcape, remove it for cleaner output
        if (temp[-1] == '\n'):
            temp = temp[:-1]
        print(temp)
        if result.stderr:
            print(f"\n    Warnings: {result.stderr}")
        return True
    
    except subprocess.CalledProcessError as e:
        print(f"Error: {e}")
        if e.stdout:
            print(f"Output: {e.stdout}")
        if e.stderr:
            print(f"Error output: {e.stderr}")
        return False

def main():
    """Run CLI examples"""

    sys.stdin.reconfigure(encoding='utf-8')
    sys.stdout.reconfigure(encoding='utf-8')

    print("BoxMaker CLI Examples")
    print("=" * 50)
    
              
    # Ensure test_assets directory exists

    os.makedirs("test_assets", exist_ok = True)  

    # Verify "--help" parameter works
    
    print("\nTest Output of '--help' argument\n")

    args = ['--help']
    args.append(' --description boxmaker.py --help')

    try:
        run_example("", ['--description', '"Test It"', '--help'])

    except SystemExit as e:
        print(f"Intercepted exit request! Code: {e.code}")      

    else:  
        pass     


    examples = [     
        {
            'description': "Basic box for laser /w dividers div_h (top-bottom)",
            'args': ['--unit', 'px',     '--length', '1860',  '--width', '810', '--height', '510', '--spacing', '100',
                     '--thickness', '30', '--kerf', '0', '--tab', '60',     '--laser', 
                     '--div_h', '3', '--keydiv', str(LayoutStyle.SEPARATED), '--tabsymmetry', str(TabSymmetry.XY_SYMMETRIC_BIG),
                     '--output', 'basic_laser_box_div_h1.svg']
        },

        {
            'description': "Basic box for laser /w dividers div_h (top-bottom)",
            'args': ['--unit', 'px',     '--length', '1860',  '--width', '810', '--height', '510', '--spacing', '100',
                     '--thickness', '30', '--kerf', '0', '--tab', '60',     '--laser', 
                     '--div_h', '2', '--keydiv', str(LayoutStyle.SEPARATED), '--tabsymmetry', str(TabSymmetry.XY_SYMMETRIC_SMALL),
                     '--output', 'basic_laser_box_div_h2.svg']
        },

        {
            'description': "Basic box for laser /w dividers div_h (top-bottom)",
            'args': ['--unit', 'px',     '--length', '1860',  '--width', '810', '--height', '510', '--spacing', '100',
                     '--thickness', '30', '--kerf', '0', '--tab', '60',     '--laser', 
                     '--div_h', '2', '--keydiv', str(LayoutStyle.SEPARATED), '--tabsymmetry', str(TabSymmetry.ROTATE_SYMMETRIC),
                     '--output', 'basic_laser_box_div_h.svg']
        },

        {
            'description': "Basic box for laser /w dividers div_l (front-back)",
            'args': ['--unit', 'px',     '--length', '1000',  '--width', '800', '--height', '500', '--spacing', '100',
                     '--thickness', '30', '--kerf', '0', '--tab', '40',     '--laser', 
                     '--div_l', '3', '--keydiv', str(LayoutStyle.SEPARATED),
                     '--output', 'basic_laser_box_div_l.svg']
        },

        {
            'description': "Basic box for laser /w dividers div_w (left-right)",
            'args': ['--unit', 'px',     '--length', '1000',  '--width', '800', '--height', '500', '--spacing', '100',
                     '--thickness', '30', '--kerf', '0', '--tab', '40',     '--laser', 
                     '--div_w', '3', '--keydiv', str(LayoutStyle.SEPARATED),
                     '--output', 'basic_laser_box_div_w.svg']
        },  

        {
            'description': "Box /w dividers (2 length, 1 width, 10px spacing)",
            'args': ['--unit', 'mm',     '--length', '120',  '--width', '100', '--height', '60', 
                     '--thickness', '3', '--tab', '10',
                     '--spacing', '10px',
                     '--div_l', '1',     '--div_w', '2',     '--div_h', '0',    '--style', str(LayoutStyle.SEPARATED), 
                     '--kerf', '2mm', '--CNC', '--tabsymmetry', str(TabSymmetry.ROTATE_SYMMETRIC),
                     '--output', 'box_with_dividers_10px.svg']
        },
       
        {
            'description': 'box_with_dividers',
            'args': [
                '--length', '120.0', '--width', '100.0', '--height', '60.0',
                '--thickness', '3.0', '--kerf','0', '--tab', '20.0',   '--style', str(LayoutStyle.SEPARATED), 
                '--div_l', '2', '--div_w', '0', '--laser',
                '--output', 'box_with_dividers_fail.svg']
        },

        {
            'description': "Box /w dividers (2 length, 1 width, 10px spacing)",
            'args': ['--unit', 'mm',     '--length', '180',  '--width', '180', '--height', '60', 
                     '--thickness', '3', '--tab', '10',
                     '--spacing', '10px',
                     '--div_l', '7',     '--div_w', '5',     '--div_h', '0',    '--style', str(LayoutStyle.DEBUG), 
                     '--kerf', '2mm', '--CNC', '--tabsymmetry', str(TabSymmetry.ROTATE_SYMMETRIC),
                     '--output', 'box_with_dividers_debug.svg']
        },

        {
            'description': "Box /w dividers (2 length, 1 width, 20px spacing)",
            'args': ['--unit', 'mm',     '--length', '120',  '--width', '100', '--height', '60', 
                     '--thickness', '3', '--kerf', '0',    '--tab', '10',
                     '--spacing', '20px',
                    '--div_l', '3',     '--div_w', '1',     '--div_h', '0',    '--style', str(LayoutStyle.SEPARATED), 
                     '--output', 'box_with_dividers_20px.svg']
        },
       
        {
            'description': "Box /w dividers (2 length, 1 width, 30px spacing)",
            'args': ['--unit', 'mm',     '--length', '120',  '--width', '100', '--height', '60', 
                     '--thickness', '3', '--kerf', '0',    '--tab', '10',
                     '--spacing', '30px',
                     '--div_l', '3',     '--div_w', '1',     '--div_h', '0',    '--style', str(LayoutStyle.SEPARATED), 
                     '--output', 'box_with_dividers_30px.svg']
        },

        {
            'description': "Basic box for laser",
            'args': ['--unit', 'px',     '--length', '1000',  '--width', '800', '--height', '500', '--spacing', '100',
                     '--thickness', '30', '--kerf', '0', '--tab', '40',     '--laser', 
                     '--div_l', '3', '--keydiv', str(LayoutStyle.SEPARATED),
                     '--output', 'basic_laser_box2.svg']
        },

        {
            'description': "Basic box for laser",
            'args': ['--unit', 'mm',     '--length', '100',  '--width', '80', '--height', '50', 
                     '--thickness', '3', '--kerf', '0', '--tab', '6',     '--laser',
                     '--output', 'basic_laser_box.svg']
        },

        {
            'description': "Same box but for CNC with dogbone",
            'args': ['--unit', 'mm',     '--length', '100',  '--width', '80', '--height', '50', 
                     '--thickness', '3', '--tab', '6', '--kerf', '2mm', '--CNC']
        },

        {
            'description': "Box /w dividers (2 length, 1 width)",
            'args': ['--unit', 'mm',     '--length', '120',  '--width', '100', '--height', '60', 
                     '--thickness', '3', '--kerf', '0',    '--tab', '10',
                     '--div_l', '2',     '--div_w', '1',     '--div_h', '0',    '--style', str(LayoutStyle.COMPACT), 
                     '--output', 'box_with_dividers.svg']
        },
       
        {
            'description': "Thick material box (6mm plywood)",
            'args': ['--unit', 'mm',     '--length', '150',  '--width', '100', '--height', '75', 
                     '--thickness', '6', '--kerf', '0',  '--tab', '15',
                     '--output', 'thick_material_box.svg']
        },

        {
            'description': "Inside dimensions box",
            'args': ['--unit', 'mm',     '--length', '100',  '--width', '80', '--height', '50', 
                     '--thickness', '3', '--kerf', '0', '--tab', '15', '--inside',
                     '--output', 'inside_dimensions_box.svg']
        },

        {
            'description': "Compact layout style",
            'args': ['--unit', 'mm',     '--length', '100',  '--width', '80', '--height', '50', 
                     '--thickness', '3', '--kerf', '0',    '--tab', '15', '--style', str(LayoutStyle.COMPACT),
                     '--output', 'compact_layout_box.svg']
        },

        {
            'description': "Use of {in | cm | mm | px} in CLI parameters",
            'args': ['--unit', 'px',     '--length', '100mm',  '--width', '80mm', '--height', '50mm', 
                     '--thickness', '3mm', '--kerf', '0', '--tab', '10mm',    '--laser', 
                     '--output', 'basic_uunit_px.svg']
        },
      
        {
            'description': "Use of {in | cm | mm | px} in CLI parameters",
            'args': ['--unit', 'mm',     '--length', '100mm',  '--width', '80mm', '--height', '50mm', 
                     '--thickness', '3mm', '--kerf', '0mm', '--tab', '15mm',    '--laser', 
                     '--output', 'basic_uunit_mm.svg']
        },
      
        {
            'description': "Use of {in | cm | mm | px} in CLI parameters",
            'args': ['--unit', 'cm',       '--length', '100mm',  '--width', '80mm', '--height', '50mm', 
                     '--thickness', '3mm', '--kerf', '0mm', '--tab', '15mm',    '--laser', 
                     '--output', 'basic_uunit_cm.svg']
        },
           
        {
            'description': "Use of {in | cm | mm | px} in CLI parameters",
            'args': ['--unit', 'in',       '--length', '100mm',  '--width', '80mm', '--height', '50mm', 
                     '--thickness', '3mm', '--kerf', '0mm', '--tab', '15mm',    '--laser', 
                     '--output', 'basic_uunit_in.svg']
        },
                         
        {
            'description': "Euchre Box - COMPACT",
            'args': ['--unit', 'mm',             '--length', "2.5in", '--width', "2.25in", '--height', "3.5in",
                    '--thickness', "0.06125in", '--kerf', "0",     '--tab', "0.15in", '--style', str(LayoutStyle.COMPACT),
                    '--div_l', '2',             '--div_w', '0',      '--div_h', '0',  '--keydiv', str(KeyDividerType.WALLS_AND_FLOOR), 
                    '--output', 'Euchre_Box Compact.svg']
        },

        {
            'description': "Euchre Box - SEPARATED",
            'args': ['--unit', 'mm',              '--length', "2.5in", '--width', "2.25in", '--height', "3.5in",
                     '--thickness', "0.06125in",  '--kerf', "0",     '--tab', "0.15in",  '--style', str(LayoutStyle.SEPARATED),
                     '--div_l', '2',              '--div_w', '0',      '--div_h', '0',      '--keydiv', str(KeyDividerType.WALLS_AND_FLOOR), 
                    '--output', 'Euchre_Box Separated.svg']
        },

        {
            'description': "Euchre Box",
            'args': ['--unit', 'mm',              '--length', "2.5in", '--width', "2.25in", '--height', "3.5in",
                     '--thickness', "0.06125in", '--kerf', "0",      '--tab', "0.15in", '--style', str(LayoutStyle.NESTED),
                     '--div_l', '2',             '--div_w', '0',       '--div_h', '0',  '--keydiv', str(LayoutStyle.COMPACT), 
                     '--output', 'Euchre_Box Nested.svg']
        },
    ]

    directory = "test_assets/"
    print(f"\nGenerated files in directory '{directory})' for manual inspection:")
    success_count = 0
    count = 0
    for example in examples:
        count += 1
        
        description = example['description']
        args = example['args']
        args.append('--description')
        args.append(description)

        if run_example(directory, args):
            success_count += 1 

    if success_count == len(examples):
        print("✅ 🎉 All examples generated successfully!")
    else:
        print(f"❌ {len(examples) - success_count} examples failed")

if __name__ == '__main__':
    main()
