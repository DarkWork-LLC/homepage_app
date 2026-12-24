.PHONY: all build clean deploy deploy-namecheap help kill lint namecheap run test venv

# Configuration
PORT ?= 5000
PYTHON ?= $(shell which python3.14 2>/dev/null || which python3.13 2>/dev/null || which python3 2>/dev/null || echo "python3")
PIP ?= $(PYTHON) -m pip

all: lint test build run

PYTHON_VERSION ?= $(shell $(PYTHON) -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || echo "3.14")

venv:
	@echo "Configuring Python virtual environment at .venv using $(PYTHON)..."
	@unset VIRTUAL_ENV; \
	HOME_APP="$(HOME)/homepage_app"; \
	mkdir -p "$$HOME_APP" 2>/dev/null || true; \
	if [ ! -f ".venv/bin/python" ]; then \
		echo "Creating virtualenv at .venv..."; \
		rm -rf .venv; \
		python3.14 -m venv --system-site-packages --clear ".venv" 2>/dev/null || python3.13 -m venv --system-site-packages --clear ".venv" 2>/dev/null || python3 -m venv --system-site-packages --clear ".venv" 2>/dev/null || virtualenv --system-site-packages .venv 2>/dev/null || true; \
	fi; \
	if [ ! -f ".venv/bin/pip" ]; then \
		echo "Bootstrapping pip in virtualenv..."; \
		.venv/bin/python -m ensurepip --upgrade 2>/dev/null || true; \
	fi; \
	VENV_PIP=".venv/bin/pip"; \
	if [ -f "$$VENV_PIP" ]; then \
		echo "Installing Flask requirements into .venv using $$VENV_PIP..."; \
		"$$VENV_PIP" install --upgrade pip 2>/dev/null || true; \
		"$$VENV_PIP" install -r requirements.txt || "$$VENV_PIP" install --user -r requirements.txt || true; \
	else \
		echo "Fallback pip install..."; \
		$(PYTHON) -m pip install -r requirements.txt --user 2>/dev/null || $(PYTHON) -m pip install -r requirements.txt --break-system-packages 2>/dev/null || $(PYTHON) -m pip install -r requirements.txt || true; \
	fi
	@echo "Virtual environment configuration complete."
	@echo "Activation command:"
	@echo "  source $(HOME)/homepage_app/.venv/bin/activate && cd $(HOME)/homepage_app"

lint:
	-$(PIP) install pylint --break-system-packages 2>/dev/null || $(PIP) install --user pylint 2>/dev/null || $(PIP) install --user pylint 2>/dev/null || true
	-$(PYTHON) -m pylint src/ tests/ 2>/dev/null || true

test:
	$(PYTHON) -m unittest discover -s tests

clean: kill
	find . -type f -name '*.pyc' -delete
	find . -type d -name '__pycache__' -delete

build: kill venv
	@$(PYTHON) scripts/patch_main_dart.py
	$(PIP) install -r requirements.txt --break-system-packages 2>/dev/null || $(PIP) install --user -r requirements.txt 2>/dev/null || $(PIP) install --user -r requirements.txt

run:
	@$(PYTHON) scripts/patch_main_dart.py
	$(PYTHON) src/app.py --port $(PORT)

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
		"$$VENV_PIP" install -r requirements.txt; \
	else \
		echo "Attempting standard pip install..."; \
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
	@echo "Killing any running Flask application instances..."
	-pkill -f "python src/app.py" 2>/dev/null || true
	-pkill -f "python.*app.py" 2>/dev/null || true
	-pkill -f "flask" 2>/dev/null || true
	@echo "Done."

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
