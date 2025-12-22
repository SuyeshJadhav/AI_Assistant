"""
Test runner script for the Personal AI Assistant.
Run all tests with optional coverage reporting.
"""

import subprocess
import sys

def run_tests():
    """Run pytest with optional coverage."""
    print("🧪 Running tests for Personal AI Assistant...\n")
    
    # Try to run with coverage first
    try:
        result = subprocess.run([
            sys.executable, "-m", "pytest",
            "tests/",
            "-v",
            "--cov=.",
            "--cov-report=term-missing",
            "--cov-report=html"
        ], capture_output=True, text=True)
        
        # Check if coverage worked
        if "unrecognized arguments" in result.stderr:
            raise ImportError("pytest-cov not available")
        
        print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        
        if result.returncode == 0:
            print("\n✅ All tests passed!")
            print("📊 Coverage report generated in htmlcov/index.html")
        else:
            print("\n❌ Some tests failed")
            sys.exit(1)
            
    except (ImportError, Exception):
        # Fallback to running without coverage
        print("ℹ️  Running without coverage (install pytest-cov for coverage reports)\n")
        result = subprocess.run([
            sys.executable, "-m", "pytest",
            "tests/",
            "-v"
        ])
        
        if result.returncode == 0:
            print("\n✅ All tests passed!")
        else:
            print("\n❌ Some tests failed")
            sys.exit(1)

if __name__ == "__main__":
    run_tests()
