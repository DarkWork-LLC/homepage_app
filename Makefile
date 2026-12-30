PYTHON = /opt/alt/python313/bin/python3
VENV = venv
BIN = $(VENV)/bin

.PHONY: all venv install clean

all: venv install

venv:
	$(PYTHON) -m venv $(VENV)
	$(BIN)/python -m pip install --upgrade pip setuptools wheel

install: venv
	@if [ -f requirements.txt ]; then \
		echo "Installing from requirements.txt..."; \
		$(BIN)/pip install --prefer-binary -r requirements.txt; \
	else \
		echo "Installing default dependencies..."; \
		$(BIN)/pip install --prefer-binary flask werkzeug greenlet; \
	fi

clean:
	rm -rf $(VENV)
