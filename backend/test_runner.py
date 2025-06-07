#!/usr/bin/env python3
"""
Test runner script for the Traffic Monitoring System.
Provides different test execution modes and reporting options.
"""

import subprocess
import sys
import argparse
from pathlib import Path


class TrafficTestRunner:
    """Test runner for traffic monitoring system."""
    
    def __init__(self):
        self.base_dir = Path(__file__).parent
        self.test_dir = self.base_dir / "app" / "tests"
    
    def run_unit_tests(self, verbose=False):
        """Run unit tests only."""
        cmd = [
            "python", "-m", "pytest",
            str(self.test_dir / "test_traffic_monitoring_api.py"),
            str(self.test_dir / "test_traffic_models.py"),
            "-m", "not slow and not integration",
            "--cov=app.new_api_request",
            "--cov=app.models.models",
            "--cov-report=term-missing"
        ]
        
        if verbose:
            cmd.extend(["-v", "-s"])
        
        return subprocess.run(cmd, cwd=self.base_dir)
    
    def run_integration_tests(self, verbose=False):
        """Run integration tests."""
        cmd = [
            "python", "-m", "pytest",
            str(self.test_dir / "test_scheduled_tasks.py"),
            str(self.test_dir / "test_dependency_injection.py"),
            "-m", "integration",
            "--cov=app.tasks",
            "--cov=app.api",
            "--cov-report=term-missing"
        ]
        
        if verbose:
            cmd.extend(["-v", "-s"])
        
        return subprocess.run(cmd, cwd=self.base_dir)
    
    def run_performance_tests(self, verbose=False):
        """Run performance tests."""
        cmd = [
            "python", "-m", "pytest",
            str(self.test_dir / "test_performance.py"),
            "-m", "performance",
            "--tb=short"
        ]
        
        if verbose:
            cmd.extend(["-v", "-s"])
        
        return subprocess.run(cmd, cwd=self.base_dir)
    
    def run_all_tests(self, verbose=False, coverage=True):
        """Run all tests with comprehensive coverage."""
        cmd = [
            "python", "-m", "pytest",
            str(self.test_dir),
            "-m", "not external_api"  # Skip tests requiring real API access
        ]
        
        if coverage:
            cmd.extend([
                "--cov=app",
                "--cov-report=term-missing",
                "--cov-report=html:htmlcov",
                "--cov-fail-under=75"
            ])
        
        if verbose:
            cmd.extend(["-v", "-s"])
        else:
            cmd.append("-q")
        
        return subprocess.run(cmd, cwd=self.base_dir)
    
    def run_specific_test(self, test_name, verbose=False):
        """Run a specific test by name or pattern."""
        cmd = [
            "python", "-m", "pytest",
            "-k", test_name,
            str(self.test_dir)
        ]
        
        if verbose:
            cmd.extend(["-v", "-s"])
        
        return subprocess.run(cmd, cwd=self.base_dir)
    
    def run_failed_tests(self, verbose=False):
        """Run only previously failed tests."""
        cmd = [
            "python", "-m", "pytest",
            "--lf",  # Last failed
            str(self.test_dir)
        ]
        
        if verbose:
            cmd.extend(["-v", "-s"])
        
        return subprocess.run(cmd, cwd=self.base_dir)
    
    def generate_coverage_report(self):
        """Generate detailed coverage report."""
        print("Generating coverage report...")
        
        # Run tests with coverage
        subprocess.run([
            "python", "-m", "pytest",
            str(self.test_dir),
            "--cov=app",
            "--cov-report=html:htmlcov",
            "--cov-report=xml",
            "--cov-report=term-missing:skip-covered",
            "-q"
        ], cwd=self.base_dir)
        
        print(f"\nCoverage report generated:")
        print(f"  HTML: {self.base_dir / 'htmlcov' / 'index.html'}")
        print(f"  XML:  {self.base_dir / 'coverage.xml'}")
    
    def check_test_quality(self):
        """Check test quality and provide recommendations."""
        print("Analyzing test quality...")
        
        # Run with detailed output to analyze test distribution
        result = subprocess.run([
            "python", "-m", "pytest",
            str(self.test_dir),
            "--collect-only",
            "-q"
        ], capture_output=True, text=True, cwd=self.base_dir)
        
        lines = result.stdout.split('\n')
        test_files = [line for line in lines if 'test' in line and '.py' in line]
        
        print(f"\nTest Quality Report:")
        print(f"  Total test files: {len(test_files)}")
        
        # Count tests by category
        unit_tests = len([f for f in test_files if 'unit' in f or 'models' in f or 'api' in f])
        integration_tests = len([f for f in test_files if 'integration' in f or 'tasks' in f])
        performance_tests = len([f for f in test_files if 'performance' in f])
        
        print(f"  Unit tests: {unit_tests}")
        print(f"  Integration tests: {integration_tests}")
        print(f"  Performance tests: {performance_tests}")
        
        # Recommendations
        total_tests = unit_tests + integration_tests + performance_tests
        if total_tests > 0:
            unit_ratio = unit_tests / total_tests
            if unit_ratio < 0.7:
                print(f"  ⚠️  Recommendation: Increase unit test coverage (current: {unit_ratio:.1%})")
            else:
                print(f"  ✅ Good unit test coverage: {unit_ratio:.1%}")


def main():
    """Main entry point for test runner."""
    parser = argparse.ArgumentParser(description="Traffic Monitoring System Test Runner")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--coverage", "-c", action="store_true", help="Generate coverage report")
    parser.add_argument("--quality", "-q", action="store_true", help="Check test quality")
    
    subparsers = parser.add_subparsers(dest="command", help="Test commands")
    
    # Unit tests
    subparsers.add_parser("unit", help="Run unit tests only")
    
    # Integration tests
    subparsers.add_parser("integration", help="Run integration tests")
    
    # Performance tests  
    subparsers.add_parser("performance", help="Run performance tests")
    
    # All tests
    subparsers.add_parser("all", help="Run all tests")
    
    # Specific test
    specific_parser = subparsers.add_parser("test", help="Run specific test")
    specific_parser.add_argument("name", help="Test name or pattern")
    
    # Failed tests
    subparsers.add_parser("failed", help="Run previously failed tests")
    
    # Coverage report
    subparsers.add_parser("coverage", help="Generate coverage report")
    
    args = parser.parse_args()
    
    runner = TrafficTestRunner()
    
    if args.quality:
        runner.check_test_quality()
        return
    
    if args.coverage:
        runner.generate_coverage_report()
        return
    
    # Execute based on command
    if args.command == "unit":
        result = runner.run_unit_tests(args.verbose)
    elif args.command == "integration":
        result = runner.run_integration_tests(args.verbose)
    elif args.command == "performance":
        result = runner.run_performance_tests(args.verbose)
    elif args.command == "all":
        result = runner.run_all_tests(args.verbose, args.coverage)
    elif args.command == "test":
        result = runner.run_specific_test(args.name, args.verbose)
    elif args.command == "failed":
        result = runner.run_failed_tests(args.verbose)
    elif args.command == "coverage":
        runner.generate_coverage_report()
        return
    else:
        # Default: run all tests
        result = runner.run_all_tests(args.verbose, args.coverage)
    
    sys.exit(result.returncode)


if __name__ == "__main__":
    main()