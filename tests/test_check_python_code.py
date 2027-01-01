"""check_python_code: static checks, without running the code."""

import textwrap

import pytest


def check(tools, source):
    return tools.check_python_code(textwrap.dedent(source))


def test_clean_code_has_no_issues(tools):
    result = check(tools, '''
        class Player:
            """A player."""

        def move(x: int) -> int:
            """Move one step."""
            return x + 1
    ''')
    assert result["syntax_ok"] is True
    assert result["issues"] == []
    assert result["stats"]["functions"] == 1
    assert result["stats"]["classes"] == 1


def test_syntax_error_reports_line(tools):
    result = tools.check_python_code("x = 1\ndef broken(:\n    pass\n")
    assert result["syntax_ok"] is False
    assert len(result["issues"]) == 1
    assert "2" in result["issues"][0]
    assert "stats" not in result


def test_empty_code_is_valid(tools):
    result = tools.check_python_code("")
    assert result["syntax_ok"] is True
    assert result["stats"] == {"lines": 0, "functions": 0, "classes": 0}


def test_missing_docstring_is_reported(tools):
    result = check(tools, """
        def jump():
            return 1
    """)
    assert any("jump" in issue and "docstring" in issue for issue in result["issues"])


def test_async_functions_are_checked_too(tools):
    result = check(tools, """
        async def load():
            return 1
    """)
    assert result["stats"]["functions"] == 1
    assert any("load" in issue for issue in result["issues"])


@pytest.mark.parametrize("body_lines, flagged", [(58, False), (59, True)])
def test_long_function_threshold(tools, body_lines, flagged):
    # def line + docstring line + body: 58 body lines -> 60 lines, 59 -> 61.
    body = "\n".join(f"    x{i} = {i}" for i in range(body_lines))
    source = f'def big():\n    """Doc."""\n{body}\n'
    issues = tools.check_python_code(source)["issues"]
    assert any("big" in issue and "طويلة" in issue for issue in issues) is flagged


def test_bare_except_is_reported_with_line(tools):
    result = check(tools, """
        try:
            pass
        except:
            pass
    """)
    assert any("except" in issue and "4" in issue for issue in result["issues"])


def test_typed_except_is_fine(tools):
    result = check(tools, """
        try:
            pass
        except ValueError:
            pass
    """)
    assert result["issues"] == []


@pytest.mark.parametrize("call", ["eval('1')", "exec('x = 1')", "os.system('ls')"])
def test_risky_calls_are_reported(tools, call):
    issues = tools.check_python_code(f"import os\n{call}\n")["issues"]
    assert any(call.split("(")[0] in issue for issue in issues)


@pytest.mark.parametrize(
    "line",
    ["import subprocess", "import pickle", "from subprocess import run", "import subprocess as sp"],
)
def test_risky_imports_are_reported(tools, line):
    assert tools.check_python_code(line)["issues"], line


def test_safe_imports_are_fine(tools):
    assert tools.check_python_code("import math\nfrom os import path\n")["issues"] == []


@pytest.mark.xfail(
    strict=True,
    reason="Known gap: a risky function imported by name (from os import system) "
    "is called as system(...), which is not in the risky list.",
)
def test_risky_call_imported_by_name(tools):
    issues = tools.check_python_code("from os import system\nsystem('ls')\n")["issues"]
    assert any("system" in issue for issue in issues)


def test_code_is_not_executed(tools, tmp_path):
    marker = tmp_path / "ran.txt"
    tools.check_python_code(f"open({str(marker)!r}, 'w').write('x')\n")
    assert not marker.exists()
