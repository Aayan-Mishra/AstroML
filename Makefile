# Makefile for AstroML Project
# Convenience commands for development and testing

.PHONY: help install verify test train demo clean lint format

# Default target
help:
	@echo "AstroML Project - Available Commands:"
	@echo ""
	@echo "  make install    - Install AstroML package and dependencies"
	@echo "  make verify     - Run system verification checks"
	@echo "  make test       - Run unit tests with pytest"
	@echo "  make train      - Start training with default settings"
	@echo "  make demo       - Run interactive demo with visualization"
	@echo "  make lint       - Run code quality checks"
	@echo "  make format     - Format code with black"
	@echo "  make clean      - Remove generated files and caches"
	@echo ""

# Install package and dependencies
install:
	pip install -r requirements.txt
	pip install -e .
	@echo "✓ AstroML installed successfully!"

# Run verification
verify:
	python verify.py

# Run tests
test:
	pytest tests/ -v --cov=. --cov-report=html
	@echo "✓ Tests completed! Open htmlcov/index.html for coverage report."

# Training
train:
	python train.py --algorithm ppo --satellites 10 --episodes 1000

train-ddpg:
	python train.py --algorithm ddpg --satellites 10 --episodes 1000

# Demo
demo:
	python simulation/demo.py --satellites 5 --episodes 5 --visualize

demo-no-viz:
	python simulation/demo.py --satellites 10 --episodes 10

# Code quality
lint:
	flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
	flake8 . --count --exit-zero --max-complexity=10 --max-line-length=100 --statistics

format:
	black . --line-length 100
	@echo "✓ Code formatted!"

# Cleanup
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	rm -rf build/ dist/ .pytest_cache/ .coverage htmlcov/
	rm -rf logs/ checkpoints/ runs/
	@echo "✓ Cleaned up generated files!"

# Development
dev-install:
	pip install -r requirements.txt
	pip install -e ".[dev,viz]"
	@echo "✓ Development environment ready!"

# Run examples
examples:
	python examples.py

# Generate documentation
docs:
	@echo "Documentation files:"
	@echo "  - README.md"
	@echo "  - QUICKSTART.md"
	@echo "  - PROJECT_SUMMARY.md"
	@echo "  - docs/ARCHITECTURE.md"

# Quick check (verify + test)
check: verify test
	@echo "✓ All checks passed!"
