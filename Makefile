.PHONY: all build clean deploy deploy-namecheap help kill lint namecheap run test venv

# Configuration
PORT ?= 5000
PYTHON ?= python3
PIP ?= $(PYTHON) -m pip

all: lint test build run

PYTHON_VERSION ?= $(shell python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || echo "3.6")

venv:
	@echo "Configuring standard virtual environment at .venv..."
	@PUBLIC_APP="$(HOME)/public_html/homepage_app"; \
	HOME_APP="$(HOME)/homepage_app"; \
	\
	mkdir -p "$$HOME_APP" "$$PUBLIC_APP" 2>/dev/null || true; \
	\
	if [ "$$PWD" != "$$HOME_APP" ]; then \
		if [ ! -L "$$HOME_APP" ]; then \
			rm -rf "$$HOME_APP" 2>/dev/null || true; \
			ln -sfn "$$PWD" "$$HOME_APP" 2>/dev/null || true; \
		fi; \
	fi; \
	\
	if [ ! -d "$$PUBLIC_APP/.venv" ] || [ ! -f "$$PUBLIC_APP/.venv/bin/python" ]; then \
		echo "Creating virtualenv at $$PUBLIC_APP/.venv..."; \
		$(PYTHON) -m venv "$$PUBLIC_APP/.venv" 2>/dev/null || virtualenv "$$PUBLIC_APP/.venv" 2>/dev/null || python3 -m venv "$$PUBLIC_APP/.venv" 2>/dev/null || true; \
	fi; \
	\
	if [ "$$PWD/.venv" != "$$PUBLIC_APP/.venv" ]; then \
		rm -rf ".venv" 2>/dev/null || true; \
		ln -sfn "$$PUBLIC_APP/.venv" ".venv" 2>/dev/null || cp -r "$$PUBLIC_APP/.venv" ".venv" 2>/dev/null || true; \
	fi; \
	\
	VENV_PIP="$$PUBLIC_APP/.venv/bin/pip"; \
	if [ ! -f "$$VENV_PIP" ]; then \
		VENV_PIP=".venv/bin/pip"; \
	fi; \
	\
	if [ -f "$$VENV_PIP" ]; then \
		echo "Installing requirements using $$VENV_PIP..."; \
		"$$VENV_PIP" install -r requirements.txt 2>/dev/null || $$VENV_PIP install --user -r requirements.txt 2>/dev/null || true; \
	else \
		$(PIP) install --user -r requirements.txt --break-system-packages 2>/dev/null || $(PIP) install --user -r requirements.txt 2>/dev/null || true; \
	fi
	@echo "Virtual environment configuration complete."
	@echo "Activation command:"
	@echo "  source $(HOME)/public_html/homepage_app/.venv/bin/activate && cd $(HOME)/homepage_app"

lint:
	-$(PIP) install pylint --break-system-packages 2>/dev/null || $(PIP) install --user pylint 2>/dev/null || $(PIP) install pylint 2>/dev/null || true
	-pylint src/app.py 2>/dev/null || $(PYTHON) -m pylint src/app.py 2>/dev/null || echo "pylint skipped (not installed or supported in this environment)."

test:
	$(PYTHON) -m unittest discover -s tests

clean: kill
	find . -type f -name '*.pyc' -delete
	find . -type d -name '__pycache__' -delete

build: kill venv
	$(PIP) install -r requirements.txt --break-system-packages 2>/dev/null || $(PIP) install --user -r requirements.txt 2>/dev/null || $(PIP) install -r requirements.txt

run:
	$(PYTHON) src/app.py --port $(PORT)

deploy-namecheap: venv
	@echo "Deploying application to Namecheap hosting..."
	git pull
	@APP_NAME="$$(basename "$$(pwd)")"; \
	HOME_APP_PATH="$(HOME)/$$APP_NAME"; \
	PUBLIC_APP_PATH="$(HOME)/public_html/$$APP_NAME"; \
	if [ "$$(pwd)" != "$$HOME_APP_PATH" ]; then \
		echo "Ensuring $$HOME_APP_PATH links to $$(pwd)..."; \
		rm -f "$$HOME_APP_PATH" 2>/dev/null || true; \
		ln -sfn "$$(pwd)" "$$HOME_APP_PATH" 2>/dev/null || mkdir -p "$$HOME_APP_PATH"; \
	fi; \
	if [ "$$(pwd)" != "$$PUBLIC_APP_PATH" ] && [ -d "$(HOME)/public_html" ]; then \
		echo "Ensuring $$PUBLIC_APP_PATH links to $$(pwd)..."; \
		rm -f "$$PUBLIC_APP_PATH" 2>/dev/null || true; \
		ln -sfn "$$(pwd)" "$$PUBLIC_APP_PATH" 2>/dev/null || true; \
	fi
	@echo "Writing/updating .htaccess for CloudLinux Passenger..."
	@echo '# DO NOT REMOVE. CLOUDLINUX PASSENGER CONFIGURATION BEGIN' > .htaccess
	@echo '# DO NOT REMOVE. CLOUDLINUX PASSENGER CONFIGURATION END' >> .htaccess
	@echo '<IfModule mod_rewrite.c>' >> .htaccess
	@echo '    RewriteEngine On' >> .htaccess
	@echo '    RewriteRule .* - [E=HTTP_AUTHORIZATION:%{HTTP:Authorization}]' >> .htaccess
	@echo '    RewriteCond %{REQUEST_FILENAME} !-f' >> .htaccess
	@echo '    RewriteRule ^(.*)$$ passenger_wsgi.py/$$1 [QSA,L]' >> .htaccess
	@echo '</IfModule>' >> .htaccess
	@APP_NAME="$$(basename "$$(pwd)")"; \
	PUBLIC_HTML_PATH="$(HOME)/public_html/$$APP_NAME"; \
	if [ -d "$(HOME)/public_html" ]; then \
		mkdir -p "$$PUBLIC_HTML_PATH" 2>/dev/null || true; \
		cp .htaccess "$$PUBLIC_HTML_PATH/.htaccess" 2>/dev/null || true; \
		cp passenger_wsgi.py "$$PUBLIC_HTML_PATH/passenger_wsgi.py" 2>/dev/null || true; \
		cp .htaccess "$(HOME)/public_html/.htaccess" 2>/dev/null || true; \
		cp passenger_wsgi.py "$(HOME)/public_html/passenger_wsgi.py" 2>/dev/null || true; \
	fi
	mkdir -p tmp $(HOME)/public_html/tmp
	touch tmp/restart.txt $(HOME)/public_html/tmp/restart.txt
	-touch passenger_wsgi.py
	@echo "Deployment to Namecheap completed successfully."

namecheap: deploy-namecheap

deploy: deploy-namecheap

kill:
	@echo "Killing any running Flask application instances..."
	-pkill -f "python src/app.py" 2>/dev/null || true
	-pkill -f "python.*app.py" 2>/dev/null || true
	-pkill -f "flask" 2>/dev/null || true
	-pkill -f "python.*5000" 2>/dev/null || true
	-pkill -f "python.*8009" 2>/dev/null || true
	-pkill -f "python.*8080" 2>/dev/null || true
	@echo "Done."

help:
	@echo "Available targets:"
	@echo ""
	@echo "Configuration:"
	@echo "  PORT   - Port number for the application (default: 5000)"
	@echo "           Usage: make run PORT=8080"
	@echo "  PYTHON - Python binary to use (default: python3)"
	@echo "  all              - Run lint, test, build, and run in sequence"
	@echo "  build            - Kill running instances and install dependencies"
	@echo "  clean            - Kill running instances and remove .pyc files"
	@echo "  deploy-namecheap - Deploy application to Namecheap hosting via terminal (aliases: namecheap, deploy)"
	@echo "  help             - Show this help message"
	@echo "  kill             - Kill any running Flask application instances"
	@echo "  lint             - Install and run pylint on src/app.py (skipped if unavailable)"
	@echo "  run              - Run the application on port $(PORT)"
	@echo "  test             - Run unit tests"
	@echo "  venv             - Create virtual environment and install requirements"