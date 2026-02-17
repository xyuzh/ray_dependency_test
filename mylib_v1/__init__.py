"""Dummy package — Version 1 (old code baked into Docker image).

This version does NOT have MyActor._cleanup_cuda.
To simulate the Docker image conflict, install this version into site-packages:
    pip install -e mylib_v1/
"""

VERSION = 1
