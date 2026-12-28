#!/usr/bin/env python3
"""Log messages (or stdin lines) to the shared SQLite app_log table and echo to stdout."""
# pylint: disable=wrong-import-position, line-too-long, missing-function-docstring

import argparse
import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SRC_DIR = os.path.join(ROOT_DIR, 'src')
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from db_logging import write_log_entry  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description='Write log output to db.sqlite3 (app_log).')
    parser.add_argument('--logger', default='makefile', help='Logger name (default: makefile)')
    parser.add_argument('--level', default='INFO', help='Log level (default: INFO)')
    parser.add_argument('--db', default=None, help='Path to SQLite database')
    parser.add_argument('message', nargs='*', help='Message to log; reads stdin if omitted')
    args = parser.parse_args()

    if args.message:
        msg = ' '.join(args.message)
        print(msg, flush=True)
        write_log_entry(args.logger, args.level.upper(), msg, db_path=args.db, module='makefile')
    else:
        for line in sys.stdin:
            stripped = line.rstrip('\n')
            print(stripped, flush=True)
            if stripped:
                write_log_entry(args.logger, args.level.upper(), stripped, db_path=args.db, module='makefile')


if __name__ == '__main__':
    main()
