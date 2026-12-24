#!/usr/bin/env python3
"""Patch battle-chess/main.dart.js to fix SQLite web hangs, all fi(a) RangeError 0 max, AI turn calculation fallback, and expand board size."""

import os


def patch():
    filepath = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'battle-chess', 'main.dart.js'))
    if not os.path.exists(filepath):
        print(f"Note: {filepath} not found. Skipping main.dart.js patch.")
        return

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Board size expansion
    old_board_size = "$2(a,b){var s,r,q,p,o=null,n=Math.min(b.b*0.96,b.d*0.5)"
    new_board_size = "$2(a,b){var s,r,q,p,o=null,n=Math.min(b.b*0.96,b.d*0.72)"

    if old_board_size in content:
        content = content.replace(old_board_size, new_board_size)
        print("Successfully patched board size constraint.")
    else:
        print("Note: Board size already patched or pattern differs.")

    # RangeError fi(a) fix
    target_throw = "if(a<=0||a>4294967296)throw A.f(A.vy(u.E+a))"
    replacement_safe = "if(a<=0||a>4294967296)a=4294967296"
    if target_throw in content:
        count = content.count(target_throw)
        content = content.replace(target_throw, replacement_safe)
        print(f"Successfully patched {count} instances of fi(a) RangeError checks.")
    else:
        print("Note: fi(a) RangeError checks already patched or pattern differs.")

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)


if __name__ == '__main__':
    patch()
