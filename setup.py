#!/usr/bin/env python3
"""
Bioinspired Lattice Studio Setup Script
"""

from setuptools import setup, find_packages

setup(
    name="lattice-studio",
    version="1.0.0",
    description="Bioinspired Lattice Structure Generation System",
    author="Lattice Studio Team",
    packages=find_packages(),
    install_requires=[
        "numpy>=1.20.0",
        "scipy>=1.7.0",
        "scikit-image>=0.18.0",
        "trimesh>=3.9.0",
    ],
    extras_require={
        "cadquery": ["cadquery>=2.0"],
        "blender": ["bpy"],
        "pyvista": ["pyvista>=0.32.0"],
        "all": [
            "cadquery>=2.0",
            "pyvista>=0.32.0",
        ]
    },
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "lattice-studio=lattice_studio.app:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Science/Research",
        "Intended Audience :: Manufacturing",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Topic :: Scientific/Engineering",
        "Topic :: Scientific/Engineering :: Medical Science Apps.",
    ],
)
