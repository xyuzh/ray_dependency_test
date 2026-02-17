"""Install this as 'mylib' into site-packages to simulate the Docker image version.

Usage:
    pip install -e mylib_v1/

This installs the OLD version (v1, without _cleanup_cuda) as the 'mylib' package.
The test then checks whether working_dir's v2 correctly overrides this.
"""

from setuptools import setup, find_packages

setup(
    name="mylib",
    version="1.0.0",
    packages=["mylib"],
    package_dir={"mylib": "."},
)
