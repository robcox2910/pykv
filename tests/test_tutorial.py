"""Test the build-along tutorial page -- its code must really work.

The tutorial in ``docs/tutorial.md`` has readers write a small key-value
store themselves. These tests pull the code out of the page and run it,
so the page can never show an output its own program doesn't print.
"""

import re
import runpy
from pathlib import Path

import pytest

TUTORIAL = Path(__file__).parent.parent / "docs" / "tutorial.md"
PROGRAM_MARKERS = ("<!-- tutorial:program:start -->", "<!-- tutorial:program:end -->")
OUTPUT_MARKERS = ("<!-- tutorial:output:start -->", "<!-- tutorial:output:end -->")
DEFINITION_STARTS = ("import ", "def ", "class ", "    def ")
PROGRAM_FILE = "kv_store.py"
LOG_FILE = "pets.log"
CALL = re.compile(r"^store\.(set|delete)\((.*)\)$")


def _page() -> str:
    """Return the tutorial page's markdown."""
    return TUTORIAL.read_text(encoding="utf-8")


def _between(text: str, markers: tuple[str, str]) -> str:
    """Return the body of the single fenced block between two HTML-comment markers."""
    start, end = markers
    section = text.split(start, 1)[1].split(end, 1)[0]
    return section.split("\n", 2)[2].rsplit("```", 1)[0]


def _python_blocks(text: str) -> list[str]:
    """Return every fenced Python block on the page, in order."""
    return re.findall(r"```python\n(.*?)```", text, re.DOTALL)


def _write_program(folder: Path) -> Path:
    """Save the page's finished program to a file, as a reader would."""
    path = folder / PROGRAM_FILE
    path.write_text(_between(_page(), PROGRAM_MARKERS), encoding="utf-8")
    return path


class TestFinishedProgram:
    """The whole program at the end of the page."""

    def test_prints_exactly_what_the_page_shows(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Verify running the program prints the output block shown under it."""
        monkeypatch.chdir(tmp_path)
        runpy.run_path(str(_write_program(tmp_path)), run_name="__main__")
        assert capsys.readouterr().out == _between(_page(), OUTPUT_MARKERS)

    def test_every_step_appears_in_the_finished_program(self) -> None:
        """Verify each step's code is copied word for word into the whole program."""
        page = _page()
        program = _between(page, PROGRAM_MARKERS)
        steps = [block for block in _python_blocks(page) if block.startswith(DEFINITION_STARTS)]
        assert steps
        for step in steps:
            if step != program:
                assert step in program


class TestStepOutputs:
    """The log file shown after the four example changes."""

    def test_log_after_four_changes_matches_the_page(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify the log the page shows is the one those four calls really write."""
        monkeypatch.chdir(tmp_path)
        program = runpy.run_path(str(_write_program(tmp_path)))
        store = program["KVStore"](LOG_FILE)
        example = next(b for b in _python_blocks(_page()) if b.startswith("store = KVStore("))
        for line in example.splitlines():
            match = CALL.match(line)
            if match:
                method, arguments = match.groups()
                getattr(store, method)(*re.findall(r'"([^"]*)"', arguments))
        log = (tmp_path / LOG_FILE).read_text(encoding="utf-8")
        assert f"```text\n{log}```" in _page()
