"""
b402 SDK - Trust-Minimized Atomic Payment for Autonomous HTTP Commerce
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="b402-sdk",
    version="1.0.0",
    author="Tan Huy",
    author_email="huybui.31241025366@st.ueh.edu.vn",
    description="Trust-Minimized Atomic Payment SDK for Autonomous HTTP Commerce",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/hyuse/b402-sdk",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Office/Business :: Financial",
        "Topic :: Security :: Cryptography",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.10",
    install_requires=[
        "aiohttp>=3.9.0",
        "ecdsa>=0.18.0",
        "pydantic>=2.0.0",
    ],
    extras_require={
        "web3": [
            "web3>=7.0.0",
        ],
        "dev": [
            "pytest>=8.0.0",
            "pytest-asyncio>=0.23.0",
            "pytest-cov>=4.1.0",
            "black>=24.0.0",
            "isort>=5.13.0",
            "mypy>=1.8.0",
        ],
        "all": [
            "web3>=7.0.0",
            "pytest>=8.0.0",
            "pytest-asyncio>=0.23.0",
            "pytest-cov>=4.1.0",
            "black>=24.0.0",
            "isort>=5.13.0",
            "mypy>=1.8.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "b402=b402_sdk.cli:main",
        ],
    },
)
