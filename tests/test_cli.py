from supportops_lab.cli import main


def test_validate_command(data_dir, capsys):
    code = main(["validate", "--data-dir", str(data_dir)])
    output = capsys.readouterr()

    assert code == 0
    assert "Validated 8 tickets" in output.out


def test_analyze_command_writes_reports(data_dir, tmp_path):
    code = main(["analyze", "--data-dir", str(data_dir), "--output-dir", str(tmp_path)])

    assert code == 0
    assert (tmp_path / "support-report.json").exists()


def test_unknown_diagnostic_session_returns_error(data_dir, capsys):
    code = main(["diagnose", "DS-999", "--data-dir", str(data_dir)])
    output = capsys.readouterr()

    assert code == 2
    assert "Unknown diagnostic session" in output.err

