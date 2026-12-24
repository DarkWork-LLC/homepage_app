#!/usr/bin/env python3
"""Remove Django {% load ... %} tags from Flask Jinja2 templates in src/templates/."""

import os

templates_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src', 'templates'))

for root, dirs, files in os.walk(templates_dir):
    for file in files:
        if file.endswith('.html'):
            filepath = os.path.join(root, file)
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            new_lines = [line for line in lines if '{% load ' not in line]

            if len(new_lines) != len(lines):
                with open(filepath, 'w', encoding='utf-8', newline='\n') as f:
                    f.writelines(new_lines)
                print(f"Cleaned template: {filepath}")

print("Template cleaning complete.")
