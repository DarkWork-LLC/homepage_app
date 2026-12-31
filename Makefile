PYTHON ?= $(shell if [ -x /opt/alt/python313/bin/python3 ]; then echo /opt/alt/python313/bin/python3; elif command -v python3.13 >/dev/null 2>&1; then command -v python3.13; else command -v python3; fi)
VENV = venv
BIN = $(VENV)/bin

.PHONY: all venv install clean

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

clean:
	rm -rf $(VENV)
