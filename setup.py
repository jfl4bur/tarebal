"""
Setup para el cliente CLI de Tarebal.
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

# Usar requirements_local.txt para desarrollo
try:
    with open("requirements_local.txt", "r", encoding="utf-8") as fh:
        requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]
except FileNotFoundError:
    # Fallback a requirements.txt si no existe requirements_local.txt
    with open("requirements.txt", "r", encoding="utf-8") as fh:
        requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="tarebal-cli",
    version="1.0.0",
    author="Tarebal Team",
    author_email="team@tarebal.com",
    description="Cliente CLI para Tarebal - Gestión de tareas y proyectos autoalojable",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/tarebal/tarebal",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Office/Business",
        "Topic :: Software Development",
        "Topic :: Utilities",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "tarebal=cli.main:cli",
        ],
    },
    include_package_data=True,
    zip_safe=False,
    keywords="task-management, project-management, productivity, cli, django",
    project_urls={
        "Bug Reports": "https://github.com/tarebal/tarebal/issues",
        "Source": "https://github.com/tarebal/tarebal",
        "Documentation": "https://docs.tarebal.com",
    },
) 