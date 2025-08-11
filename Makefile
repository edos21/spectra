# Spectra Backend - Development Makefile

.PHONY: help install dev test lint format clean

# Default target
help:
	@echo "Spectra Backend - Available commands:"
	@echo "  install    - Install dependencies"
	@echo "  dev        - Run development server"
	@echo "  test       - Run tests"
	@echo "  lint       - Run linting (flake8)"
	@echo "  format     - Format code (black + isort)"
	@echo "  clean      - Clean cache files"

# Install dependencies
install:
	pip install -r requirements.txt

# Run development server
dev:
	python run_dev.py

# Run tests
test:
	pytest -v

# Run linting
lint:
	flake8 app/ tests/

# Format code
format:
	black app/ tests/
	isort app/ tests/

# Clean cache files
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +

# Setup development environment
setup-dev: install
	@echo "Development environment ready!"
	@echo "Run 'make dev' to start the server"
