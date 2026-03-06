from setuptools import setup, find_packages

setup(
    name="girs",
    version="0.1.0",
    description="Geopolitical Impact Rating System",
    author="z700",
    author_email="36948830+zr1218@users.noreply.github.com",
    url="https://github.com/z700/girs",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=[
        "pandas>=1.3.0",
        "fastapi>=0.68.0",
        "uvicorn>=0.15.0",
        "requests>=2.26.0",
    ],
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
    ],
)
