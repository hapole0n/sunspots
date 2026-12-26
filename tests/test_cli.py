import subprocess
import sys

import pytest

from sunspots import cli


@pytest.mark.parametrize(
    ("command", "words"),
    [
        (["cycles"], ["1958-03", "285.0", "running"]),
        (["forecast", "--method", "mean_cycle", "--months", "12"], ["2027-04", "Mean cycle"]),
    ],
)
def test_commands_print_their_tables(capsys, command, words):
    cli.main(command)
    text = capsys.readouterr().out
    assert [w for w in words if w not in text] == []


def test_a_reader_may_stop_early():
    """Like `sunspots cycles | head -1`: the pipe is closed before the table comes, and there is no traceback."""
    command = [sys.executable, "-m", "sunspots", "cycles"]
    run = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    run.stdout.close()
    assert run.stderr.read() == ""
    run.wait()
