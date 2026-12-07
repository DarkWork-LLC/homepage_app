# Dark Work, LLC Homepage (`homepage_app`)

## Overview

Python-based Flask web application serving as the homepage and software portal for Dark Work, LLC, a computer software and services company.

## Features

- Modern, sleek, minimal design
- Home page with company description and product list
- Individual product pages with dynamic document links (README, User Guide, License, Privacy Policy, Architecture, Changelog, Security, Release Notes)
- Dynamic rendering of markdown documents

## Project Structure

- `src/app.py`: Main Flask application.
- `src/templates/`: HTML templates for home and product/document pages.
- `src/static/`: CSS styling and static assets (logos, etc.).
- `passenger_wsgi.py`: WSGI entry point for Phusion Passenger (Namecheap hosting).
- `.htaccess`: Apache/Passenger rewrite rules.
- `requirements.txt`: Python package dependencies (Flask, etc.).
- `Makefile`: Automation for testing, building, and deployment.

## Local Development & Testing

1. **Install dependencies**:
   ```bash
   make venv
   ```
2. **Run the application locally**:
   ```bash
   make run
   ```
   Open your browser at `http://127.0.0.1:5000/`.
3. **Run unit tests**:
   ```bash
   make test
   ```
## License

MIT License
