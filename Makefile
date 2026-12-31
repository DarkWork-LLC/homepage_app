PYTHON = /opt/alt/python313/bin/python3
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
