"""
Setup script for Fiji Automated Analysis Tool
"""

from setuptools import setup, find_packages
from pathlib import Path
from runpy import run_path

# Read the README file
def read_readme():
    with open("README.md", "r", encoding="utf-8") as fh:
        return fh.read()

# Read requirements
def read_requirements():
    with open("requirements.txt", "r", encoding="utf-8") as fh:
        return [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="fiji-automated-analysis",
    version=run_path(str(Path(__file__).parent / "fiji_automated_analysis" / "__init__.py"))["__version__"],
    author="Your Name",
    author_email="your.email@example.com",
    description="Universal Fiji Automated Analysis Tool for cross-platform image processing",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/fiji-automated-analysis",
    packages=find_packages(),
    include_package_data=True,
    package_data={
        "fiji_automated_analysis": ["assets/savvykit.png"],
        "fiji_automated_analysis.macros_lib": ["*.ijm", "*.md"],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Science/Research",
        "Topic :: Scientific/Engineering :: Image Processing",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: OS Independent",
        "Operating System :: Microsoft :: Windows",
        "Operating System :: MacOS",
        "Operating System :: POSIX :: Linux",
    ],
    python_requires=">=3.10",
    install_requires=read_requirements(),
    extras_require={
        "dev": [
            "pytest>=6.0",
            "pytest-cov>=2.0",
            "black>=21.0",
            "flake8>=3.8",
            "mypy>=0.800",
        ],
        "docs": [
            "sphinx>=4.0",
            "sphinx-rtd-theme>=0.5",
        ],
    },
    entry_points={
        "console_scripts": [
            "fiji-document-processor=fiji_automated_analysis.cli:main",
            "fiji-analysis-visualization=fiji_automated_analysis.visualization.cli:main",
        ],
    },
    keywords="fiji imagej image processing automation cross-platform bioimaging",
    project_urls={
        "Bug Reports": "https://github.com/yourusername/fiji-automated-analysis/issues",
        "Source": "https://github.com/yourusername/fiji-automated-analysis",
        "Documentation": "https://fiji-automated-analysis.readthedocs.io/",
    },
)
