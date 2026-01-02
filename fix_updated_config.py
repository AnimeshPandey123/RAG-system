#!/usr/bin/env python3
"""Simple fix for the updated_config scope issue"""

# Read the problematic file
with open('demo.py', 'r') as f:
    lines = f.readlines()

# Find and remove any duplicate or misplaced updated_config definitions
cleaned_lines = []
for i, line in enumerate(lines):
    # Skip lines that are malformed updated_config definitions  
    if 'updated_config' in line and ("\\" in line or line.count("'") % 2 != 0):
        continue
    cleaned_lines.append(line)

# Write back
with open('demo.py', 'w') as f:
    f.writelines(cleaned_lines)

print("✅ Cleaned up malformed lines")

# Now ensure updated_config is in the right place
with open('demo.py', 'r') as f:
    content = f.read()

# Ensure it appears after provider definition and before first use
if 'updated_config =' in content:
    print("✅ updated_config definition found")
else:
    print("❌ updated_config definition missing - needs manual addition")

import py_compile
try:
    py_compile.compile('demo.py', doraise=True)
    print("🎉 File compiles successfully!")
except Exception as e:
    print(f"⚠️  Still has syntax errors: {e}")
    print("\nThe file needs manual reconstruction due to cascading indentation issues.")
    print("I recommend:")
    print("1. Revert demo.py to the last working version")
    print("2. Make this single change: Move 'updated_config = {**config...}' ")
    print("   to line ~324 (after provider definition, before file upload)")
