#!/usr/bin/env python3
"""Script to safely update public_html/.htaccess for Phusion Passenger on Namecheap hosting."""

import os
import re
import sys


def update_htaccess():
    """Update public_html/.htaccess preserving existing CloudLinux and custom configuration."""
    repo_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    repo_ht = os.path.join(repo_dir, '.htaccess')
    pub_dir = os.path.expanduser('~/public_html')
    pub_ht = os.path.join(pub_dir, '.htaccess')

    if not os.path.isdir(pub_dir):
        print("public_html directory does not exist. Skipping .htaccess update.")
        return

    if not os.path.exists(pub_ht):
        if os.path.exists(repo_ht):
            with open(repo_ht, 'r', encoding='utf-8') as f:
                content = f.read()
            with open(pub_ht, 'w', encoding='utf-8', newline='\n') as f:
                f.write(content)
            print("Copied repo .htaccess to public_html/.htaccess")
    else:
        with open(pub_ht, 'r', encoding='utf-8') as f:
            pub_content = f.read()

        if 'passenger_wsgi.py' not in pub_content:
            repo_content = ''
            if os.path.exists(repo_ht):
                with open(repo_ht, 'r', encoding='utf-8') as f:
                    repo_content = f.read()

            rewrite_match = re.search(r'<IfModule mod_rewrite\.c>.*?</IfModule>', repo_content, re.DOTALL)
            if rewrite_match:
                new_pub = pub_content.rstrip() + '\n\n' + rewrite_match.group(0) + '\n'
                with open(pub_ht, 'w', encoding='utf-8', newline='\n') as f:
                    f.write(new_pub)
                print("Appended Passenger mod_rewrite rules to existing public_html/.htaccess")
            else:
                print("No mod_rewrite rules found in repo .htaccess to append.")
        else:
            print("Existing public_html/.htaccess already contains Passenger rewrite rules. Preserved existing configuration.")


if __name__ == '__main__':
    update_htaccess()
