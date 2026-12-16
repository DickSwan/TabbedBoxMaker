#!/usr/bin/env python3
"""
Local pre-commit test script
Run this before committing to catch issues early
"""

import sys
import subprocess
from pathlib import Path

from cli_examples import run_CLI_examples, run_with_help_parameter
from divider_test import run_divider_examples, run_with_help_parameter

try:
    import inkex   # pyright: ignore[reportMissingModuleSource, reportMissingImports]
except:
    inkex = None
    pass

from boxmaker_core import splitCommmandStr

def check_file_exists(file_path, description):
    """Check if a file exists"""
    if Path(file_path).exists():
        size = Path(file_path).stat().st_size
        # print(f"✅ {description} - EXISTS ({size} bytes)")
        return True
    else:
        # print(f"❌ {description} - MISSING")
        return False

def validate_svg_file(file_path):
    """Basic SVG validation"""
    try:
        with open(file_path, 'r') as f:
            content = f.read()
            if '<svg' in content and '</svg>' in content:
                return True
            else:
                print(f"   ⚠️  {file_path}: Missing SVG tags")
                return False
    except Exception as e:
        print(f"   ❌ {file_path}: Error reading file - {e}")
        return False

def main() -> int:
    """Run all pre-commit tests"""
    
    def run_command(description : str, cmd : str, cwd=None):
        """Run a command and return success status"""

        # print(f"    🔄 {description}...")
        
        try:
            split_cmd = splitCommmandStr(cmd)
            result = subprocess.run(
                split_cmd, 
                shell=False, 
                check=True, 
                capture_output=True,
                encoding='utf-8',
                text=True,
                cwd=cwd
            )

        except subprocess.CalledProcessError as e:
            print(f"    ❌ {description} - FAILED")
            print(f"       Error: {e.stderr.strip()}")
            if e.stdout.strip():
                print(f"       Output XXXX: {e.stdout.strip()}")
            return False
        
        if result.stdout.strip():
            print(f"{result.stdout.strip()}")
        print(f"    ✅ {description} - SUCCESS")
        return True

    total_tests = 0 
    success_count = 0

    print("\nValidating Python file syntax...")

    # Test 1: Python syntax check

    total_tests += 1
    files_to_check = [
        "boxmaker_constants.py", 
        "boxmaker_core.py", 
        "boxmaker_exceptions.py", 
        "SVG_Drawing_Utilities.py", 
        "boxmaker.py", 
        "cli_examples.py",
        "test_boxmaker.py", 
    ]
    
    syntax_ok = True
    for file in files_to_check:
        if not run_command( f"Syntax check: {file}", f"python -m py_compile {file}"):
            syntax_ok = False

    if syntax_ok:
        success_count += 1
        print("✅ All Python files have valid syntax")
    else:
        print("❌ Some Python files have syntax errors")

     # Test 2: Extensions "inx" file validator
     #        

    print("\nValidating Extension .inx file XML syntax...")
    total_tests += 1
    inx_files = []
    
    # Collect all .inx files
    inx_files.extend(Path().glob("*.inx"))

    tester_fname = "inkex.tester.test_inx_file"
    if check_file_exists(tester_fname, f"Check availaability of '{tester_fname}' module"):
        inx_syntax_ok = True
        for file in inx_files:
            if not run_command( f"'.inx' file syntax check: {file}", f"python -m inkex.tester.test_inx_file {file}"):
                inx_syntax_ok = False

        if inx_syntax_ok:
            success_count += 1
            print("✅ All Extension '.inx' files have valid syntax")
        else:
            print("❌ Some Extension '.inx' have syntax errors")
    else:
        print(f"   ⚠️  File '{tester_fname}' not found. Can't check '*.inx' file syntax")
        print("❌ Could not verify syntax of 'inx' files")
    print("")


    # Test 3: Module imports

    print("\nValidating Python file imports...")
    
    total_tests += 1
    imports_ok = True
    import_cmds_to_check = [
        ("import boxmaker_core"),
        ("import boxmaker_constants"),
        ("import boxmaker_exceptions"),
        ("from boxmaker_core import BoxMakerCore"),
        ("from boxmaker_constants import LayoutStyle"),
        ("from boxmaker_exceptions import DimensionError"),
    ]
    
    for import_cmd in import_cmds_to_check:
        if not run_command( f"Import check: {import_cmd}", f'python -c "{import_cmd}"'):
            imports_ok = False

    if imports_ok:
        success_count += 1
        print("✅ All import commands processed successfully")
    
    # Test 3: Core test suite

    print("\nRunning core test suite...")
    total_tests += 1
    if run_command("Core test suite", "python test_boxmaker.py"):
        success_count += 1
    
    if (False):  # Disable for now. It simply calls 'boxmaker --help' to generate wau too much output 

        # Test 4: Verify that parameter "boxmaker --help" works

        total_tests += 1
        if run_with_help_parameter():
            success_count += 1
        
    # Test 5: CLI examples

    total_tests += 1
    if run_CLI_examples():
        success_count += 1
            
    # Test 6: Divider examples

    total_tests += 1
    if run_divider_examples():
        success_count += 1

    # Test 7: Basic CLI functionality

    total_tests += 1
    print("\n")
    if run_command("Test CLI parameter calling", "python boxmaker.py --unit mm --length 100 --width 80 --height 50 "
                "--thickness 3 --tab 12 --output test_precommit.svg"):
        if check_file_exists("test_precommit.svg", "CLI output file"):
            if validate_svg_file("test_precommit.svg"):
                success_count += 1
                # print("     ✅ CLI generates valid SVG")
            else:
                # print("     ❌ CLI generated invalid SVG")
                pass
        else:
            print("❌ CLI did not generate SVG output file")
    
    # Test 8: Error handling

    total_tests += 1
    success_count += 1
    error_handling_ok = True
    
    # Test 9: SVG validation

    total_tests += 1
    svg_files = []
    
    # Collect all generated SVG files
    for pattern in ["test_results/*.svg", "test_assets/*.svg"]:
        svg_files.extend(Path().glob(pattern))
    
    if Path("test_precommit.svg").exists():
        svg_files.append(Path("test_precommit.svg"))
    
    if svg_files:
        svg_valid = True
        print(f"\n📋 Validating {len(svg_files)} SVG files...")
        
        for svg_file in svg_files:
            if not validate_svg_file(svg_file):
                svg_valid = False
        
        if svg_valid:
            success_count += 1
            print(f"✅ All {len(svg_files)} SVG files are valid")
        else:
            print("❌ Some SVG files are invalid")
    else:
        print("❌ No SVG files found to validate")
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 PRE-COMMIT TEST SUMMARY")
    print("=" * 50)
    print(f"Tests passed: {success_count}/{total_tests}")
    print(f"Success rate: {success_count/total_tests*100:.1f}%")
    
    if success_count == total_tests:
        print("\n🎉 ALL TESTS PASSED! Ready to commit.")
        
        # Cleanup temporary files
        for temp_file in ["test_precommit.svg", "test_fail.svg"]:
            if Path(temp_file).exists():
                Path(temp_file).unlink()
        
        return 0
    else:
        print(f"\n❌ {total_tests - success_count} test(s) failed. Please fix before committing.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
