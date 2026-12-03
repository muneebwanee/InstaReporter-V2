from setuptools import setup, find_packages

setup(
    name="instareporter",
    version="2",
    author="muneebwanee",
    author_email="",
    description="Advanced Instagram Mass Reporting Engine",
    url="https://github.com/muneebwanee/InstaReporter-V2",
    packages=find_packages(),
    install_requires=[
        "aiohttp>=3.9.0",
        "rich>=13.7.0",
        "pyfiglet>=1.0.2",
        "aiofiles>=23.2.1",
    ],
    python_requires=">=3.10",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
)
