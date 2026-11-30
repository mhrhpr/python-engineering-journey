# Project 01 — Sales Analyzer

A beginner Python project that reads sales amounts from a file and calculates basic business metrics.

## Business question
Given a list of order amounts, what are total sales, number of orders, average order value, highest order, and lowest order?

## Original implementation
The first version is preserved in [original_main.py](original_main.py). It used `open()`, `split("\\n")`, `int()`, `sum`, `len`, `max`, and `min`.

Its limitations were:
- a trailing newline can create an empty value and make `int("")` fail;
- the relative file path depends on the current working directory;
- it does not validate negative values or malformed rows;
- integer arithmetic is not suitable for decimal currency;
- reading, calculation, and output are mixed in one script.

## Refactored implementation
[main.py](main.py) keeps the same outcome and adds:
- `pathlib.Path` so the input path is anchored to the script;
- `Decimal` for exact decimal arithmetic;
- input validation with line-specific error messages;
- `load_sales()` and `summarize_sales()` to separate responsibilities;
- type hints and docstrings for maintainability.

## Input and run
The synthetic input is [data/sales.csv](data/sales.csv), with one amount per line.

From this directory:
```bash
python main.py
```

Expected results: total 2,245; 7 orders; average 320.71; highest 910; lowest 85.

## What this project teaches
File I/O, loops, numeric types, input validation, functions, type hints, exceptions, and basic business metrics.
