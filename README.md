# ♟️ py4swiss

[![CI](https://github.com/Moritz72/py4swiss/actions/workflows/ci.yml/badge.svg)](https://github.com/Moritz72/py4swiss/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/Moritz72/py4swiss/branch/main/graph/badge.svg)](https://codecov.io/gh/Moritz72/py4swiss)
[![Python 3.11](https://img.shields.io/badge/python-3.11+-blue)](https://img.shields.io/badge/python-3.11+-blue)
[![uv](https://img.shields.io/badge/dependency%20manager-uv-blue)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/badge/linting-ruff-blue)](https://github.com/astral-sh/ruff)
[![ty](https://img.shields.io/badge/type--checking-ty-blue)](https://github.com/astral-sh/ty)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

*py4swiss* is a python package for pairing Swiss-system chess tournaments.

The code is heavily inspired by [bbpPairings][bbpPairings] and also directly
utitlizes the maximum weight matching algorithm implemented there.

Supports Windows, Linux (Ubuntu), and macOS.

[bbpPairings]: https://github.com/BieremaBoyzProgramming/bbpPairings

## 📄 Tournament Report File

For generation of pairings, an input file containing the entire history of the
tournament up until this point is required.
This file needs to be a [TRF26][TRF26] or [TRF(x)][TRF(x)].

Note that unlike *javafo*, an initial color needs to be provided explicitly.

[TRF26]: https://handbook.fide.com/files/handbook/TRF26.pdf
[TRF(x)]: https://handbook.fide.com/files/handbook/TRF26.pdf

## 📦 Installation

You can install this package directly from PyPI using `pip` via

```bash
pip install py4swiss
```

If you prefer, you can also install the latest version from the source
repository via

```bash
git clone https://github.com/Moritz72/py4swiss.git
cd py4swiss
pip install .
```

Pre-built binary files for each supported OS are also available in the
[Releases section][Releases].

[Releases]: https://github.com/Moritz72/py4swiss/releases

## ⚙ Usage

To generate pairings for a given tournament, run

```bash
py4swiss -t <trf-file>
```

Additional arguments can be specified for more precise control.

| Argument         | Description                             | Default        |
|------------------|-----------------------------------------|----------------|
| `-e, --engine`   | Pairing engine                          | `dutch`        |
| `-p, --pairings` | Output file for pairings                | `pairings.txt` |

A returned status code of `1` signifies an error in the pairing process
whilst status code `2` signifies an error in the inputs.

## 🧩 Variants

### FIDE Dutch System

Pairing engine: `dutch`

This variant implements the [(Swiss) Dutch System][Dutch System] (from 2026)
rules by FIDE.
It was tested against and produces results identical to
[bbpPairings][bbpPairings] v6.0.0.

[Dutch System]: https://handbook.fide.com/chapter/C0403202602

### FIDE Dubov System

Pairing engine: `dubov`

This variant implements the [(Swiss) Dubov System][Dubov System] (from 2026)
rules by FIDE.
It was tested against and produces results that are at least as good as
[chesspairing][chesspairing] v0.6.0.

[Dubov System]: https://handbook.fide.com/chapter/C0403202602
[chesspairing]: https://github.com/gnutterts/chesspairing

### FIDE Burstein System

Pairing engine: `burstein`

This variant implements the
[(Swiss) Burstein System][Burstein System] (from 2026) rules by FIDE.
Note, however, that this implementation is not mature at this point in time.

[Burstein System]: https://handbook.fide.com/chapter/C040402202602

## 🧪 Tests

In order to run some tests, `bbpPairings` as well as `chesspairing` need to be
in the environment.
You can download `bbpPairings` directly from
[here](https://github.com/BieremaBoyzProgramming/bbpPairings/releases/tag/v6.0.0)
and `chesspairing` from
[here](https://github.com/gnutterts/chesspairing/releases/tag/v0.6.0).

After that you can run the tests using `pytest`.

## 📜 License

This project is licensed under the [MIT License](LICENSE).
The contents of `/cpp`, however, were copied from [bbpPairings][bbpPairings]
and are thus licensed under the [Apache License 2.0](licenses/Apache-2.0.txt).
