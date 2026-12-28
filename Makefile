.PHONY: all build clean deploy deploy-namecheap help kill lint namecheap run test venv

# Configuration
PORT ?= 5000
VENV_DIR := .venv
VENV_PYTHON := $(VENV_DIR)/bin/python
VENV_PIP := $(VENV_DIR)/bin/pip
PYTHON ?= $(shell which python3.14 2>/dev/null || which python3.13 2>/dev/null || which python3 2>/dev/null || echo "python3")
PIP ?= $(PYTHON) -m pip
PYTHON_OVERRIDE := $(filter command line environment,$(origin PYTHON))

all: lint test build run

PYTHON_VERSION ?= $(shell $(PYTHON) -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || echo "3.14")

venv:
	@echo "Configuring Python virtual environment at $(VENV_DIR) using $(PYTHON)..."
	@unset VIRTUAL_ENV; \
	if [ ! -f "$(VENV_PYTHON)" ] || [ ! -f "$(VENV_DIR)/bin/activate" ]; then \
		echo "Creating virtualenv at $(VENV_DIR)..."; \
		rm -rf "$(VENV_DIR)"; \
		$(PYTHON) -m venv --clear "$(VENV_DIR)" 2>/dev/null || \
		python3.14 -m venv --clear "$(VENV_DIR)" 2>/dev/null || \
		python3.13 -m venv --clear "$(VENV_DIR)" 2>/dev/null || \
		python3 -m venv --clear "$(VENV_DIR)" 2>/dev/null || \
		virtualenv "$(VENV_DIR)" 2>/dev/null || true; \
	fi; \
	if [ -x "$(VENV_PYTHON)" ] && [ ! -f "$(VENV_PIP)" ]; then \
		echo "Bootstrapping pip in virtualenv..."; \
		"$(VENV_PYTHON)" -m ensurepip --upgrade 2>/dev/null || true; \
	fi; \
	if [ -x "$(VENV_PIP)" ]; then \
		echo "Installing Flask requirements into $(VENV_DIR) using $(VENV_PIP)..."; \
		"$(VENV_PIP)" install --upgrade pip wheel setuptools 2>/dev/null || true; \
		"$(VENV_PIP)" install wheel setuptools 2>/dev/null || true; \
		"$(VENV_PIP)" install -r requirements.txt; \
	elif [ -x "$(VENV_PYTHON)" ] && "$(VENV_PYTHON)" -m pip --version >/dev/null 2>&1; then \
		echo "Installing Flask requirements into $(VENV_DIR) using $(VENV_PYTHON) -m pip..."; \
		"$(VENV_PYTHON)" -m pip install --upgrade pip wheel setuptools 2>/dev/null || true; \
		"$(VENV_PYTHON)" -m pip install wheel setuptools 2>/dev/null || true; \
		"$(VENV_PYTHON)" -m pip install -r requirements.txt; \
	else \
		echo "Virtualenv pip unavailable; trying fallback pip install..."; \
		if $(PYTHON) -m pip --version >/dev/null 2>&1; then \
			$(PYTHON) -m pip install --upgrade pip wheel setuptools 2>/dev/null || true; \
			$(PYTHON) -m pip install wheel setuptools 2>/dev/null || true; \
			$(PYTHON) -m pip install -r requirements.txt --user 2>/dev/null || $(PYTHON) -m pip install -r requirements.txt --break-system-packages 2>/dev/null || $(PYTHON) -m pip install -r requirements.txt; \
		elif command -v pip3 >/dev/null 2>&1; then \
			pip3 install --upgrade pip wheel setuptools 2>/dev/null || true; \
			pip3 install wheel setuptools 2>/dev/null || true; \
			pip3 install -r requirements.txt --user 2>/dev/null || pip3 install -r requirements.txt --break-system-packages 2>/dev/null || pip3 install -r requirements.txt; \
		elif command -v pip >/dev/null 2>&1; then \
			pip install --upgrade pip wheel setuptools 2>/dev/null || true; \
			pip install wheel setuptools 2>/dev/null || true; \
			pip install -r requirements.txt --user 2>/dev/null || pip install -r requirements.txt --break-system-packages 2>/dev/null || pip install -r requirements.txt; \
		else \
			echo "Error: No pip or ensurepip found for $(PYTHON)." >&2; \
			echo "Install python3-venv and python3-pip (e.g. sudo apt install python3-venv python3-pip) and re-run." >&2; \
			exit 1; \
		fi; \
	fi
	@echo "Virtual environment configuration complete."
	@if [ -f "$(VENV_DIR)/bin/activate" ]; then \
		echo "Activation command:"; \
		echo "  source $(CURDIR)/$(VENV_DIR)/bin/activate"; \
	fi

lint:
	@PY="$(VENV_PYTHON)"; \
	if [ -n "$(PYTHON_OVERRIDE)" ] || [ ! -x "$$PY" ]; then PY="$(PYTHON)"; fi; \
	"$$PY" scripts/log_to_db.py --logger makefile --level INFO "=== make lint started ==="; \
	if ! "$$PY" -m pylint --version >/dev/null 2>&1; then \
		"$$PY" -m pip install pylint 2>&1 | "$$PY" scripts/log_to_db.py --logger makefile --level INFO || true; \
	fi; \
	"$$PY" -m pylint src/app.py src/db_logging.py src/snes/routes.py src/snes/models.py src/darknesses/routes.py src/darknesses/flask_models.py tests/ scripts/log_to_db.py 2>&1 | "$$PY" scripts/log_to_db.py --logger makefile --level INFO || true; \
	"$$PY" scripts/log_to_db.py --logger makefile --level INFO "=== make lint finished ==="

test:
	@PY="$(VENV_PYTHON)"; \
	if [ -n "$(PYTHON_OVERRIDE)" ] || [ ! -x "$$PY" ]; then PY="$(PYTHON)"; fi; \
	"$$PY" -m unittest discover -s tests

clean: kill
	@PY="$(VENV_PYTHON)"; \
	if [ -n "$(PYTHON_OVERRIDE)" ] || [ ! -x "$$PY" ]; then PY="$(PYTHON)"; fi; \
	"$$PY" scripts/log_to_db.py --logger makefile --level INFO "=== make clean started ==="; \
	find . -path './.venv' -prune -o -type f -name '*.pyc' -print -exec rm -f {} + 2>&1 | "$$PY" scripts/log_to_db.py --logger makefile --level INFO; \
	find . -path './.venv' -prune -o -type d -name '__pycache__' -print -exec rm -rf {} + 2>&1 | "$$PY" scripts/log_to_db.py --logger makefile --level INFO; \
	"$$PY" scripts/log_to_db.py --logger makefile --level INFO "=== make clean finished ==="

build: kill venv
	@PY="$(VENV_PYTHON)"; \
	if [ -n "$(PYTHON_OVERRIDE)" ] || [ ! -x "$$PY" ]; then PY="$(PYTHON)"; fi; \
	"$$PY" scripts/patch_main_dart.py

run:
	@PY="$(VENV_PYTHON)"; \
	if [ -n "$(PYTHON_OVERRIDE)" ] || [ ! -x "$$PY" ]; then PY="$(PYTHON)"; fi; \
	"$$PY" scripts/patch_main_dart.py && \
	"$$PY" src/app.py --port $(PORT)

deploy-namecheap: venv
	@echo "Deploying Python Flask application to Namecheap hosting..."
	git pull
	@echo "Patching Battle Chess web application for browser stability..."
	@$(PYTHON) scripts/patch_main_dart.py
	@echo "Updating .htaccess for Phusion Passenger on Namecheap hosting..."
	@$(PYTHON) scripts/update_htaccess.py
	@echo "Installing Flask requirements into Python virtual environment..."
	@VENV_PIP=""; \
	for p in .venv/bin/pip $(HOME)/virtualenv/homepage_app/*/bin/pip $(HOME)/virtualenv/homepage_app/3.14/bin/pip $(HOME)/virtualenv/homepage_app/3.13/bin/pip; do \
		if [ -f "$$p" ]; then \
			VENV_PIP="$$p"; \
			break; \
		fi; \
	done; \
	if [ -n "$$VENV_PIP" ]; then \
		echo "Using virtualenv pip at $$VENV_PIP"; \
		"$$VENV_PIP" install --upgrade pip wheel setuptools 2>/dev/null || true; \
		"$$VENV_PIP" install wheel setuptools 2>/dev/null || true; \
		"$$VENV_PIP" install -r requirements.txt; \
	else \
		echo "Attempting standard pip install..."; \
		$(PIP) install --upgrade pip wheel setuptools 2>/dev/null || true; \
		$(PIP) install wheel setuptools 2>/dev/null || true; \
		$(PIP) install -r requirements.txt --user 2>/dev/null || $(PIP) install -r requirements.txt --break-system-packages 2>/dev/null || $(PIP) install -r requirements.txt || true; \
	fi
	@echo "Updating passenger_wsgi.py with virtualenv python shebang..."
	@PYTHON_INTERP=""; \
	for p in .venv/bin/python $(HOME)/virtualenv/homepage_app/*/bin/python $(HOME)/virtualenv/homepage_app/3.14/bin/python $(HOME)/virtualenv/homepage_app/3.13/bin/python; do \
		if [ -x "$$p" ]; then \
			PYTHON_INTERP="$$p"; \
			break; \
		fi; \
	done; \
	if [ -z "$$PYTHON_INTERP" ]; then \
		PYTHON_INTERP="$$(which python3.14 || which python3.13 || which python3 || echo "/usr/bin/python3")"; \
	fi; \
	{ printf '#!%s\n' "$$PYTHON_INTERP"; grep -v '^#!' passenger_wsgi.py; } > passenger_wsgi.py.tmp && mv passenger_wsgi.py.tmp passenger_wsgi.py
	@if [ -d "$(HOME)/public_html" ]; then \
		cp passenger_wsgi.py "$(HOME)/public_html/passenger_wsgi.py" 2>/dev/null || true; \
		mkdir -p "$(HOME)/public_html/battle-chess"; \
		cp -r battle-chess/* "$(HOME)/public_html/battle-chess/" 2>/dev/null || true; \
	fi
	mkdir -p tmp $(HOME)/public_html/tmp
	touch tmp/restart.txt $(HOME)/public_html/tmp/restart.txt
	@echo "Deployment to Namecheap completed successfully."

namecheap: deploy-namecheap

deploy: deploy-namecheap

kill:
	@PY="$(VENV_PYTHON)"; \
	if [ -n "$(PYTHON_OVERRIDE)" ] || [ ! -x "$$PY" ]; then PY="$(PYTHON)"; fi; \
	echo "Killing any running Flask application instances..."; \
	(pkill -A -e -f "[p]ython src/app.py" 2>&1 || true; pkill -A -e -f "[p]ython.*src/app.py" 2>&1 || true; pkill -A -e -f "[f]lask" 2>&1 || true) | "$$PY" scripts/log_to_db.py --logger makefile --level INFO; \
	echo "Done."

help:
	@echo "Available targets:"
	@echo ""
	@echo "Configuration:"
	@echo "  PORT   - Port number for the application (default: 5000)"
	@echo "           Usage: make venv && make run PORT=8080"
	@echo "  PYTHON - Python binary to use"
	@echo "  all              - Run lint, test, build, and run in sequence"
	@echo "  build            - Kill running instances and install dependencies"
	@echo "  clean            - Kill running instances and remove .pyc files"
	@echo "  deploy-namecheap - Deploy application to Namecheap hosting via terminal (aliases: namecheap, deploy)"
	@echo "  help             - Show this help message"
	@echo "  kill             - Kill running Flask application instances"
	@echo "  lint             - Lint application code with pylint"
	@echo "  run              - Run the application on port $(PORT)"
	@echo "  test             - Run unit tests"
	@echo "  venv             - Create virtual environment and install requirements"
