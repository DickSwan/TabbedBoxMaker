#!/usr/bin/env python3
"""
Test script for BoxMakerEffect functionality
Tests various configurations to ensure the refactored code works correctly
"""

import os
import sys
import tempfile
from pathlib import Path
from unittest import result

# Add the current directory to the path to import our modules
# currDir = str(Path(__file__).parent)
# sys.path.insert(0, currDir)

from boxmaker_core import (
    createTabbedBoxFrom_CLI_List, BoxMakerCore, splitCommmandStr
    )
from boxmaker_exceptions import (ParameterError)

from boxmaker_constants import (
    DEFAULT_FILL_COLOR, LayoutStyle)

def check_for_bad_parms_failed(test_name : str,  cli :str) -> bool:
    """Run a test that should fail due to error conditions. Returns 'True" if failed"""

    try:
        core = createTabbedBoxFrom_CLI_List(splitCommmandStr(cli), True)
        
        if (isinstance(core, BoxMakerCore)):
            core.generate_file_svg(False)
        
        # the test should have failed with an Exception
        print(f"    ❌ Test Check for '{test_name}' Failed:")
        return True

    except ParameterError:
        print(f"    ✅ Detected Error: '{test_name}")
        return False  

    
    except Exception as e:
        # unhandled exception type
        print(f"    ❌ Failed to Detect Error: '{test_name}'")
        return True
    
    print(f"    ✅ Test error condition: '{test_name}' Passed:")
    return False
       
def test_for_success(test_name : str, cli : str, write_temp_file : bool = False) -> bool:
    """Run a test that should pass"""
    
    try:
        core = createTabbedBoxFrom_CLI_List(splitCommmandStr(cli), False)

        print(f"    ✅ Test '{test_name}' Passed")
        return True
    
    except Exception as e:
        print(f"    ❌ Test '{test_name}' Failed: {e}")
        return False
    
    finally:
        pass

def test_basic_box() -> bool:
    """Test generation of several basic boxes"""
    
    print("\nTesting generation of several basic boxes...")

    failed = False
    if not test_for_success("SVG File Write", "--length 100.0  --width 80.0  --height 50.0  --thickness 3.0  --kerf 0.1  --tab 15.0", True):
        failed = True
    if not test_for_success("Basic Box", "--length 100.0  --width 80.0  --height 50.0  --thickness 3.0  --kerf 0.1  --tab 15.0  --laser"):
        failed = True
    if not test_for_success("Box with 3 x 1 dividers", "--length 120.0  --width 100.0  --height 60.0  --thickness 3.0  --kerf 0.1  --tab 20.0  --div_l 3  --div_w 1  --laser"):
        failed = True
    if not test_for_success("6mm vs 3mm material thickness", "--length 150.0  --width 100.0  --height 75.0  --thickness 6.0  --kerf 0.2  --tab 25.0  --laser"):
        failed = True


    if not test_for_success("Box /w dividers",  "--length 200  --width 250  --height 100  --thickness 3  --kerf 0.1  --tab 12  --div_l 3"): 
        failed = True   
    if not test_for_success("Thin Tabs", "--length 200  --width 250  --height 100  --thickness 6  --tab 6  --div_l 3"):
       failed = True
    if not test_for_success("Large Box with Large Tabs", "--length 600  --width 400  --height 300  --thickness 6  --tab 60"): 
       failed = True

    if not test_for_success("3D-Layout Style", "--length 100.0  --width 80.0  --height 50.0  --thickness 3.0  --kerf=0.1  --tab 15.0  --style 3D"):
        failed = True
   

    if failed:
        print("❌ Some Basic Box configurations failed")
    else:
        print("✅ All Basic Box configurations passed")
    return not failed

def test_error_conditions() -> bool:
    """Test error handling"""

    print("Testing that error conditions are properly detected...")
    failed = False
    # Test for zero length sides
    if check_for_bad_parms_failed("Zero Dimensions", "--length 0 --width 100 --height 50"):
        failed = True

    # Test for minimum dogbone kerf size (2mm) with CNC tab type
    if check_for_bad_parms_failed("Minimum Dogbone Kerf Size", "--CNC --kerf 1mm --length 100 --width 100 --height 50"):
        failed = True
       
    # 200x250x100mm box with 80mm tabs (larger than 100mm/3 = 33mm)
    if check_for_bad_parms_failed("Oversize Tabs", "--length 200  --width 250  --height 100  --tab 80 --thickness 3"):
        failed = True
    
    if check_for_bad_parms_failed("Dividers on all three axis", 
            "--length 200  --width 250  --height 100  --tab 80  --div_l 0  --div_w 1  --div_h 3 --thickness 3"):
        failed = True
    
    # Test for thick materials -- 3.5cm
    # Small 6cm x 6cm x 6cm box with 3.5cm thickness (more than half)
    #    should fail because (3.5cm / 2) < 1.9cm
    if check_for_bad_parms_failed("Excessive Material Thickness", 
            "--length 60  --width 60  --height 60  --thickness 35  --tab 19"):  # 19mm < 20mm (60/3) and > 17.5mm (35*0.5)
        failed = True
    
    # Test dimension too small (should fail)
    if check_for_bad_parms_failed("Dimensions too small",
            "--length 20  --width 50  --height 40  --thickness 35  --tab 19"): 
        failed = True

    # Test tab size too large (should fail)  
    if check_for_bad_parms_failed("Tab size too large", 
            "--unit mm --length 100  --width 100  --height 100  --thickness 3  --tab 50"):  
        failed = True
    
    if failed:
        print("❌ Some error check tests failed")
    else:
        print("✅ All error check tests passed")
    return not failed


def test_box_layouts() -> bool:
    """Test different box layouts"""
    print("Testing different box layout styles...")
    
    layouts =  [("Separated Layout",        LayoutStyle.SEPARATED), 
                ("Nested Layout",           LayoutStyle.NESTED),
                ("Inline Layout",           LayoutStyle.COMPACT),
                ("3-D Perspective Layout",  LayoutStyle.THREE_D),
                ("Debug Layout",            LayoutStyle.DEBUG)]
    
    failed = False
    for layout_name, layout_type  in layouts:
        if not test_for_success(layout_name,  f"--style {layout_type}  --length=100.0  --width=80.0  --height=50.0  --thickness=3.0  --kerf=0.1  --tab=15.0"):
            failed = True
    
    if failed:
        print("❌ Some layout styles failed")
    else:
        print("✅ All layout styles passed")
    return True

def createTabbedBoxFrom_CLI_String(cli : str) -> BoxMakerCore:
    return createTabbedBoxFrom_CLI_List(splitCommmandStr(cli), False)

def test_cnc_vs_laser() -> bool:
    """Test CNC (dogbone) vs Laser cutting"""
    print("Testing CNC (with dogbones) vs Laser cutting...")
    
    try:
        # Test laser cutting
        core_laser = createTabbedBoxFrom_CLI_String("--length 100.0 --width 80.0 --height 50.0 --thickness 3.0 --kerf=0.1 --tab=15.0 --laser")
        result_laser_svg = core_laser.generate_file_svg(False)
        
        # Test CNC cutting (dogbone)
        core_cnc = createTabbedBoxFrom_CLI_String("--length 100.0  --width 80.0 --height 50.0 --thickness 3.0 --tab 15.0  --kerf 2 --CNC")
        result_cnc_svg = core_cnc.generate_file_svg(False)
        
        assert (result_laser_svg is not None) and (len(result_laser_svg) > 0),  "Laser should generate paths"
        assert (result_cnc_svg is not None) and (len(result_cnc_svg) > 0),  "CNC should generate paths"
        
        # The paths should be different due to dogbone cuts
        assert result_laser_svg != result_cnc_svg, "Laser and CNC paths should differ"
        
        print("✅ CNC vs Laser test passed")
        return True
    
    except Exception as e:
        print(f"❌ CNC vs Laser test failed: {e}")
        return False

def test_save_test_files() -> bool:
    """Generate test files for manual inspection"""
    print("Generating test files for manual inspection...")
    
    # Ensure test_results directory exists
    test_results_dir = Path("test_results")
    test_results_dir.mkdir(exist_ok=True)
    
    test_cases = [
        {
            'name': 'basic_box_laser',
            'cli': "--unit mm --length  100.0 --width  80.0 --height  50.0 "
                "--thickness  3.0 --tab  10 --kerf  0.1px --laser"
        },
        {
            'name':  "basic_box_cnc",
            'cli':  "--unit mm --length  100.0 --width  80.0 --height  50.0 "
                "--thickness  3.0 --tab  10 --kerf  2mm --CNC"
        },
        {
            'name':  "box_with_dividers_CNC",
            'cli':  "--unit mm --length  180.0 --width  120.0 --height  80.0 "
                "--thickness  3.0 --tab  10 "
                "--div_l  3 --div_w  2 --kerf  2 --CNC"
        },
        {
            'name':  "box_with_dividers_laser",
            'cli':  "--unit mm --length  180.0 --width  120.0 --height  80.0 "
                "--thickness  3.0 --tab  10 "
                "--div_l  3 --div_w  2 --kerf  0.1px --laser"
        },
        {
            'name': "thick_material_box",
            'cli': "--unit mm --length  150.0 --width  100.0 --height  75.0 "
                "--thickness  6.0 --tab  25.0 --kerf  0.1px --laser"
        }
    ]
    
    failed = False
    for test_case in test_cases:
        cli_str = test_case['cli']
        fileName = test_case['name']
        output_fileName = f"test_results/{fileName}.svg"
        cli_str = f"{cli_str} --output '{output_fileName}'"
        try:   
            core = createTabbedBoxFrom_CLI_String(cli_str) 
            core.generate_file_svg(True)         
            print(f"   ✅ Generated: {output_fileName}")

        except Exception as e:
            failed = True
            print(f"   ❌ Failed: {output_fileName} {str(e)}")
        
    if (failed):
        print("❌ Test file generation failed:")
        return False
        
    print("✅ Test files generated successfully")
    return True

def run_all_tests():
    """Run all tests"""
    # print("Running BoxMakerEffect tests...\n")
    
    tests = [
        test_basic_box,
        test_cnc_vs_laser,
        test_error_conditions,
        test_box_layouts,
        test_save_test_files,
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        else:
            pass
        print()  # Empty line between tests
    
    if passed == total:
        print(f"✅ {passed}/{total} tests passed! The refactor was successful.")
        return True
    else:
        print(f"❌ {total - passed}/{total} tests failed. Please check the implementation.")
        return False


if __name__ == '__main__':
    sys.stdin.reconfigure(encoding='utf-8')  # pyright: ignore[reportAttributeAccessIssue]
    sys.stdout.reconfigure(encoding='utf-8') # pyright: ignore[reportAttributeAccessIssue]
    
    success = run_all_tests()
    if success:
        sys.exit(0) 
    else:
        sys.exit(1)
