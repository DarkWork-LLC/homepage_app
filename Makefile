PYTHON ?= $(shell if [ -x /opt/alt/python313/bin/python3 ]; then echo /opt/alt/python313/bin/python3; elif command -v python3.13 >/dev/null 2>&1; then command -v python3.13; else command -v python3; fi)
VENV = venv
BIN = $(VENV)/bin

.PHONY: all venv install run clean help

all: venv install

venv:
	unset PYTHONHOME PYTHONPATH; $(PYTHON) -m venv $(VENV)
	unset PYTHONHOME PYTHONPATH; $(BIN)/python -m pip install --upgrade pip setuptools wheel

install: venv
	@if [ -f requirements.txt ]; then \
		echo "Installing from requirements.txt..."; \
		unset PYTHONHOME PYTHONPATH; $(BIN)/pip install --prefer-binary -r requirements.txt; \
	else \
		echo "Installing default dependencies..."; \
		unset PYTHONHOME PYTHONPATH; $(BIN)/pip install --prefer-binary flask werkzeug greenlet; \
	fi

run:
	unset PYTHONHOME PYTHONPATH; $(BIN)/python src/app.py

clean:
	rm -rf $(VENV)

help:
	@echo "Available targets:"
	@echo "  all      - Create virtual environment and install dependencies"
	@echo "  venv     - Create virtual environment and upgrade pip/setuptools/wheel"
	@echo "  install  - Install dependencies from requirements.txt (or defaults)"
	@echo "  run      - Run the Flask application (src/app.py)"
	@echo "  clean    - Remove the virtual environment"
	@echo "  help     - Show this help message"
