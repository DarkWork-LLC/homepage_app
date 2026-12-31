PYTHON ?= $(shell if [ -x /opt/alt/python313/bin/python3 ]; then echo /opt/alt/python313/bin/python3; elif command -v python3.13 >/dev/null 2>&1; then command -v python3.13; else command -v python3; fi)
VENV = venv
BIN = $(VENV)/bin

.PHONY: all venv install run lint test clean help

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

lint:
	@PYLINT="$(BIN)/pylint"; \
	if [ ! -x "$$PYLINT" ] && [ -x ".venv/bin/pylint" ]; then PYLINT=".venv/bin/pylint"; fi; \
	if [ ! -x "$$PYLINT" ]; then unset PYTHONHOME PYTHONPATH; $(BIN)/pip install pylint; PYLINT="$(BIN)/pylint"; fi; \
	unset PYTHONHOME PYTHONPATH; PYTHONPATH=src "$$PYLINT" --disable=cyclic-import \
		passenger_wsgi.py src/app.py src/db_logging.py \
		src/snes/routes.py src/snes/models.py \
		src/darknesses/routes.py src/darknesses/flask_models.py \
		tests/ scripts/log_to_db.py

test:
	@if [ ! -x "$(BIN)/python" ]; then $(MAKE) install; fi
	unset PYTHONHOME PYTHONPATH; $(BIN)/python -m unittest discover -s tests -v

clean:
	rm -rf $(VENV)

help:
	@echo "Available targets:"
	@echo "  all      - Create virtual environment and install dependencies"
	@echo "  venv     - Create virtual environment and upgrade pip/setuptools/wheel"
	@echo "  install  - Install dependencies from requirements.txt (or defaults)"
	@echo "  run      - Run the Flask application (src/app.py)"
	@echo "  lint     - Lint application code with pylint"
	@echo "  test     - Run the unit and WSGI regression test suite"
	@echo "  clean    - Remove the virtual environment"
	@echo "  help     - Show this help message"
