#!/usr/bin/env python3
"""Validate QuickStatements V1 syntax before pasting into QS.

QS V1 parser (quickstatements3 src/core/parsers/v1.py) does NOT support
line-leading # comments. They parse as "Invalid entity" errors.
Only end-of-line /* */ comments are supported.

Usage: python3 qs_validate.py <batch-file.txt>
Exit 1 on any error.
"""

import re
import sys

def validate(path: str) -> list[str]:
    errors = []
    for i, line in enumerate(open(path).read().split('\n'), 1):
        l = line.strip()
        if not l:
            continue
        if l.startswith('#'):
            errors.append(f'line {i}: line-leading # comment is NOT supported by QS V1: {l[:60]}')
            continue
        if l.startswith('/*'):
            errors.append(f'line {i}: standalone /* */ comment is NOT supported: {l[:60]}')
            continue
        if l.startswith('-STATEMENT'):
            # -STATEMENT|Qxx$guid — statement-ID removal (QS 3.0)
            rest = l[len('-STATEMENT|'):]
            if not rest.count('|') == 0:
                errors.append(f'line {i}: -STATEMENT must have exactly 2 fields: {l[:60]}')
            elif not re.match(r'^Q\d+\$[0-9a-fA-F-]+$', rest):
                errors.append(f'line {i}: bad statement GUID: {l[:60]}')
            continue
        parts = l.split('|')
        if len(parts) < 3:
            errors.append(f'line {i}: too few fields (need QID|P|value): {l[:60]}')
            continue
        qid, prop, val = parts[0], parts[1], parts[2]
        if not re.match(r'^-?Q\d+$', qid):
            errors.append(f'line {i}: bad QID: {qid}')
        if not re.match(r'^P\d+$', prop):
            errors.append(f'line {i}: bad property: {prop}')
        if prop in ('P17', 'P31', 'P131', 'P279') and not re.match(r'^Q\d+$', val):
            errors.append(f'line {i}: bad item value for {prop}: {val}')
        if prop in ('P571', 'P576', 'P582', 'P813'):
            if not re.match(r'^[+-]\d{4}(-\d{2}-\d{2})?T00:00:00Z/\d+$', val):
                errors.append(f'line {i}: bad time value for {prop}: {val}')
        if val.startswith('"') and not val.endswith('"'):
            errors.append(f'line {i}: unbalanced quotes: {val[:60]}')
    return errors

if __name__ == '__main__':
    errs = validate(sys.argv[1])
    if errs:
        for e in errs:
            print('ERROR', e)
        sys.exit(1)
    print('OK: no syntax errors')
