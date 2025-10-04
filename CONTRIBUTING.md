# Contributing to AstroML

Thank you for your interest in contributing to AstroML! This document provides guidelines and instructions for contributing.

## 🌟 How to Contribute

### Reporting Bugs

If you find a bug, please create an issue with:
- Clear description of the problem
- Steps to reproduce
- Expected vs actual behavior
- System information (OS, Python version, PyTorch version)
- Relevant code snippets or error messages

### Suggesting Features

Feature requests are welcome! Please include:
- Clear description of the feature
- Use case and motivation
- Potential implementation approach
- Any relevant research papers or references

### Pull Requests

1. **Fork the repository**
   ```bash
   git clone https://github.com/yourusername/AstroML.git
   cd AstroML
   ```

2. **Create a branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make your changes**
   - Follow the code style guidelines below
   - Add tests for new functionality
   - Update documentation as needed

4. **Run tests**
   ```bash
   make verify
   make test
   ```

5. **Commit your changes**
   ```bash
   git commit -m "Add: Brief description of your changes"
   ```

6. **Push and create PR**
   ```bash
   git push origin feature/your-feature-name
   ```

## 📝 Code Style Guidelines

### Python Style
- Follow PEP 8 guidelines
- Use type hints for function signatures
- Maximum line length: 100 characters
- Use meaningful variable names

### Documentation
- Add docstrings to all classes and functions
- Use Google-style docstring format
- Include examples in docstrings when helpful

Example:
```python
def compute_orbital_velocity(altitude: float, body_mass: float) -> float:
    """
    Compute circular orbital velocity at given altitude.
    
    Args:
        altitude: Altitude above surface in meters
        body_mass: Mass of central body in kg
        
    Returns:
        Orbital velocity in m/s
        
    Example:
        >>> v = compute_orbital_velocity(400e3, 5.972e24)
        >>> print(f"Velocity: {v:.2f} m/s")
        Velocity: 7672.83 m/s
    """
    # Implementation here
    pass
```

### Testing
- Write unit tests for all new functionality
- Aim for >80% code coverage
- Test edge cases and error conditions
- Use descriptive test names

Example:
```python
def test_orbital_propagation_conserves_energy():
    """Test that orbital propagation conserves total energy."""
    mechanics = OrbitalMechanics()
    # Test implementation
    assert energy_error < 0.01, "Energy conservation violated"
```

## 🏗️ Project Structure

```
AstroML/
├── agents/          # RL agent implementations
├── config/          # Configuration files
├── orchestration/   # Global orchestration layer
├── simulation/      # Environment and visualization
├── utils/           # Physics, rewards, safety, logging
├── tests/           # Unit tests
└── docs/            # Documentation
```

## 🔧 Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/AstroML.git
   cd AstroML
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install development dependencies**
   ```bash
   make dev-install
   ```

4. **Run verification**
   ```bash
   make verify
   ```

## 🧪 Testing Guidelines

### Running Tests
```bash
# Run all tests
make test

# Run specific test file
pytest tests/test_astroml.py -v

# Run with coverage
pytest --cov=. --cov-report=html
```

### Writing Tests
- Place tests in `tests/` directory
- Name test files as `test_*.py`
- Name test functions as `test_*`
- Use fixtures for common setup

## 📚 Documentation

### Updating Documentation
- Update README.md for major features
- Update QUICKSTART.md for new examples
- Add architecture docs for system changes
- Keep docstrings up to date

### Building Documentation (if using Sphinx)
```bash
cd docs
make html
```

## 🎯 Priority Areas for Contribution

### High Priority
- Additional RL algorithms (TD3, SAC, MADDPG)
- Advanced orbital mechanics (atmospheric drag models, solar radiation pressure)
- Real satellite data integration
- Multi-objective optimization improvements

### Medium Priority
- Enhanced visualization (Plotly, PyVista)
- Performance optimizations
- Additional test coverage
- Documentation improvements

### Nice to Have
- Web-based dashboard
- Real-time monitoring tools
- Integration with satellite tracking APIs
- Educational tutorials

## 🤝 Code Review Process

Pull requests will be reviewed for:
- Code quality and style
- Test coverage
- Documentation completeness
- Performance implications
- Breaking changes

## 📜 License

By contributing, you agree that your contributions will be licensed under the MIT License.

## 🙏 Questions?

Feel free to:
- Open an issue for discussion
- Reach out to maintainers
- Join our community discussions

---

Thank you for contributing to AstroML! 🚀✨
