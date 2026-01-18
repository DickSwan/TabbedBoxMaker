#!/usr/bin/env python3
"""
Example CLI usage of the BoxMaker
Demonstrates how to use the boxmaker from command line
"""

import sys
import os
import subprocess
from pathlib import Path

from boxmaker_constants import BoxType, TabType, LayoutStyle, KeyDividerType

def run_example(description, args):
    """Run a single example"""
    print(f"\n{description}")
    print(f"Command: python boxmaker.py {' '.join(args)}")
    print("-" * 50)
    
    try:
        # Run the boxmaker with the given arguments
        result = subprocess.run([sys.executable, 'boxmaker.py'] + args, 
                              capture_output=True, encoding='utf-8', text=True, check=True)
        #decoded = result.stdout.decode();
        print(result.stdout)
        if result.stderr:
            print(f"Warnings: {result.stderr}")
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

    examples = [

        {
            'description': "Basic 100x80x50mm box for laser cutting",
            'args': ['--unit', 'px',     '--length', '1000',  '--width', '800', '--height', '500', '--spacing', '100',
                     '--thickness', '40', '--kerf', '5', '--tab', '80',     '--tabtype', str(TabType.LASER),
                      '--keydiv', str(LayoutStyle.SEPARATED),
                     '--output', 'test_assets/basic_laser_box.svg']
        },

        {
            'description': "Basic 100x80x50mm box for laser cutting",
            'args': ['--unit', 'mm',     '--length', '100',  '--width', '80', '--height', '50', 
                     '--thickness', '3', '--kerf', '0.1', '--tab', '15',     '--tabtype', str(TabType.LASER),
                     '--output', 'test_assets/basic_laser_box.svg']
        },

        {
            'description': "Same box but for CNC milling (with dogbone cuts)",
            'args': ['--unit', 'mm',     '--length', '100',  '--width', '80', '--height', '50', 
                     '--thickness', '3', '--kerf', '0.1', '--tab', '15', '--tabtype', str(TabType.CNC),
                     '--output', 'test_assets/basic_cnc_box.svg']
        },

        {
            'description': "Box with dividers (2 length, 1 width)",
            'args': ['--unit', 'mm',     '--length', '120',  '--width', '100', '--height', '60', 
                     '--thickness', '3', '--kerf', '0.1',    '--tab', '20',
                     '--div_l', '2',     '--div_w', '1',     '--div_h', '1',    '--keydiv', str(LayoutStyle.COMPACT), 
                     '--output', 'test_assets/box_with_dividers.svg']
        },
       
        {
            'description': "Box with dividers (2 length, 1 width, 10px spacing)",
            'args': ['--unit', 'mm',     '--length', '120',  '--width', '100', '--height', '60', 
                     '--thickness', '3', '--kerf', '0.1',    '--tab', '20',
                     '--spacing', '10px',
                     '--div_l', '2',     '--div_w', '1',     '--div_h', '1',    '--keydiv', str(LayoutStyle.COMPACT), 
                     '--output', 'test_assets/box_with_dividers_10px.svg']
        },
       
        {
            'description': "Box with dividers (2 length, 1 width, 20px spacing)",
            'args': ['--unit', 'mm',     '--length', '120',  '--width', '100', '--height', '60', 
                     '--thickness', '3', '--kerf', '0.2',    '--tab', '20',
                     '--spacing', '20px',
                     '--div_l', '2',     '--div_w', '1',     '--div_h', '1',    '--keydiv', str(LayoutStyle.COMPACT), 
                     '--output', 'test_assets/box_with_dividers_20px.svg']
        },
       
        {
            'description': "Box with dividers (2 length, 1 width, 30px spacing)",
            'args': ['--unit', 'mm',     '--length', '120',  '--width', '100', '--height', '60', 
                     '--thickness', '3', '--kerf', '0.3',    '--tab', '20',
                     '--spacing', '30px',
                     '--div_l', '2',     '--div_w', '1',     '--div_h', '1',    '--keydiv', str(LayoutStyle.COMPACT), 
                     '--output', 'test_assets/box_with_dividers_30px.svg']
        },

        {
            'description': "Thick material box (6mm plywood)",
            'args': ['--unit', 'mm',     '--length', '150',  '--width', '100', '--height', '75', 
                     '--thickness', '6', '--kerf', '0.2',  '--tab', '25',
                     '--output', 'test_assets/thick_material_box.svg']
        },

        {
            'description': "Inside dimensions box (interior 100x80x50)",
            'args': ['--unit', 'mm',     '--length', '100',  '--width', '80', '--height', '50', 
                     '--thickness', '3', '--kerf', '0.1', '--tab', '15', '--inside', '0',
                     '--output', 'test_assets/inside_dimensions_box.svg']
        },

        {
            'description': "Compact layout style",
            'args': ['--unit', 'mm',     '--length', '100',  '--width', '80', '--height', '50', 
                     '--thickness', '3', '--kerf', '0.1',    '--tab', '15', '--style', str(LayoutStyle.COMPACT),
                     '--output', 'test_assets/compact_layout_box.svg']
        },

        {
            'description': "Use of {in | cm | mm | px} in CLI parameters",
            'args': ['--unit', 'px',     '--length', '100mm',  '--width', '80mm', '--height', '50mm', 
                     '--thickness', '3mm', '--kerf', '0.1mm', '--tab', '15mm',    '--tabtype', str(TabType.LASER),
                     '--output', 'test_assets/basic_uunit_px.svg']
        },
      
        {
            'description': "Use of {in | cm | mm | px} in CLI parameters",
            'args': ['--unit', 'mm',     '--length', '100mm',  '--width', '80mm', '--height', '50mm', 
                     '--thickness', '3mm', '--kerf', '0.1mm', '--tab', '15mm',    '--tabtype', str(TabType.LASER),
                     '--output', 'test_assets/basic_uunit_mm.svg']
        },
      
        {
            'description': "Use of {in | cm | mm | px} in CLI parameters",
            'args': ['--unit', 'cm',       '--length', '100mm',  '--width', '80mm', '--height', '50mm', 
                     '--thickness', '3mm', '--kerf', '0.1mm', '--tab', '15mm',    '--tabtype', str(TabType.LASER),
                     '--output', 'test_assets/basic_uunit_cm.svg']
        },
           
        {
            'description': "Use of {in | cm | mm | px} in CLI parameters",
            'args': ['--unit', 'in',       '--length', '100mm',  '--width', '80mm', '--height', '50mm', 
                     '--thickness', '3mm', '--kerf', '0.1mm', '--tab', '15mm',    '--tabtype', str(TabType.LASER),
                     '--output', 'test_assets/basic_uunit_in.svg']
        },
                         
        {
            'description': "Euchre Box - COMPACT",
            'args': ['--unit', 'mm',             '--length', "2.5in", '--width', "2.25in", '--height', "3.5in",
                     '--thickness', "0.06125in", '--kerf', "0.1",     '--tab', "0.15in", '--style', str(LayoutStyle.COMPACT),
                     '--div_l', '2',             '--div_w', '0',      '--div_h', '0',  '--keydiv', str(KeyDividerType.WALLS_AND_FLOOR), 
                    '--output', 'test_assets/Euchre_Box Compact.svg']
        },

        {
            'description': "Euchre Box - SEPARATED",
            'args': ['--unit', 'mm',              '--length', "2.5in", '--width', "2.25in", '--height', "3.5in",
                     '--thickness', "0.06125in",  '--kerf', "0.1",     '--tab', "0.15in",  '--style', str(LayoutStyle.SEPARATED),
                     '--div_l', '2',              '--div_w', '0',      '--div_h', '0',      '--keydiv', str(KeyDividerType.WALLS_AND_FLOOR), 
                      '--output', 'test_assets/Euchre_Box Separated.svg']
        },

        {
            'description': "Euchre Box",
            'args': ['--unit', 'mm',              '--length', "2.5in", '--width', "2.25in", '--height', "3.5in",
                     '--thickness', "0.06125in", '--kerf', "0.1",      '--tab', "0.15in", '--style', str(LayoutStyle.NESTED),
                     '--div_l', '2',             '--div_w', '0',       '--div_h', '0',  '--keydiv', str(LayoutStyle.COMPACT), 
                     '--output', 'test_assets/Euchre_Box Nested.svg']
        },

  ]
    
    success_count = 0
    count = 0
    for example in examples:
        count += 1
        if run_example(f"{count}: {example['description']}", example['args']):
            success_count += 1
    
    print(f"\n\nSummary: {success_count}/{len(examples)} examples completed successfully")
    
    if success_count == len(examples):
        print("✅ 🎉 All examples generated successfully!")
        print("\nGenerated files in directory 'test_assets/':")
        for example in examples:
            output_file = None
            args = example['args']
            for i, arg in enumerate(args):
                if arg == '--output' and i + 1 < len(args):
                    output_file = args[i + 1]
                    break
            if output_file and Path(output_file).exists():
                print(f" ✅ {output_file}")
    else:
        print(f"\n❌ {len(examples) - success_count} examples failed")

if __name__ == '__main__':
    main()
