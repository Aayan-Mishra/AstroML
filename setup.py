"""
Setup script for AstroML package installation.
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="astroml",
    version="1.0.0",
    author="AstroML Contributors",
    description="Multi-Agent Reinforcement Learning for Satellite Constellation Control",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/AstroML",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Science/Research",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Scientific/Engineering :: Astronomy",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.0",
            "pytest-cov>=4.0",
            "black>=23.0",
            "flake8>=6.0",
            "mypy>=1.0",
        ],
        "viz": [
            "pygame>=2.3.0",
            "pyvista>=0.38.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "astroml-train=train:main",
            "astroml-demo=simulation.demo:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)
