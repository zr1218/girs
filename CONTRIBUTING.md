# Contributing to GIRS

Thank you for your interest in contributing to the Geopolitical Impact Rating System!

## How to Contribute

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Make your changes**
4. **Run tests**: `pytest`
5. **Commit your changes**: `git commit -m 'Add amazing feature'`
6. **Push to the branch**: `git push origin feature/amazing-feature`
7. **Open a Pull Request**

## Development Setup

```bash
git clone https://github.com/z700/girs
cd girs
pip install -r requirements.txt
pip install -e .
```

## Code Style

We use:
- **Black** for code formatting
- **Flake8** for linting
- **MyPy** for type checking

Run before committing:
```bash
black .
flake8 .
mypy .
```

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
