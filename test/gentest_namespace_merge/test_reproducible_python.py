#
# Copyright (C) OpenCyphal Development Team  <opencyphal.org>
# SPDX-License-Identifier: MIT
#
"""Regression tests for reproducible Python generation (issue #412)."""

import ast
import base64
import gzip
import pickle
import time
from pathlib import Path

import nunavut
from nunavut.lang.py import filter_pickle


def test_pickle_has_no_timestamp() -> None:
    """Embedded models must not contain volatile gzip timestamps."""
    value = {"test": 123}
    encoded = "".join(ast.literal_eval(line) for line in filter_pickle(value).splitlines())
    compressed = base64.b85decode(encoded)
    assert compressed[4:8] == bytes(4)
    assert pickle.loads(gzip.decompress(compressed)) == value


def test_python_output_is_reproducible(tmp_path: Path) -> None:
    """Identical inputs produce identical Python output trees by default."""
    root = Path(__file__).parent / "dsdl" / "mg"
    targets = sorted((root / "ns").glob("*.dsdl"))
    first, second, audited = (tmp_path / name for name in ("first", "second", "audited"))

    def generate(output: Path, audit: bool = False) -> None:
        nunavut.generate_all(
            "py",
            targets,
            [root],
            output,
            include_experimental_languages=True,
            embed_auditing_info=audit,
            jobs=1,
        )

    def snapshot(output: Path) -> dict[Path, bytes]:
        return {path.relative_to(output): path.read_bytes() for path in output.rglob("*.py")}

    generate(first)
    time.sleep(1.1)
    generate(second)
    assert snapshot(first) == snapshot(second)
    namespace_path = Path("mg", "ns", "__init__.py")
    assert b"Generated at:" not in (first / namespace_path).read_bytes()
    generate(audited, audit=True)
    assert b"Generated at:" in (audited / namespace_path).read_bytes()
