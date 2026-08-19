import json
import shutil

import pytest

from supportops_lab.loader import load_workspace


def _copy_data(data_dir, tmp_path):
    target = tmp_path / "data"
    shutil.copytree(data_dir, target)
    return target


def test_loads_complete_workspace(workspace):
    assert len(workspace.tickets) == 8
    assert len(workspace.articles) == 7
    assert len(workspace.playbooks) == 6
    assert len(workspace.diagnostic_sessions) == 6


def test_rejects_duplicate_ticket_ids(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    tickets = json.loads((target / "tickets.json").read_text())
    tickets.append(tickets[0])
    (target / "tickets.json").write_text(json.dumps(tickets))

    with pytest.raises(ValueError, match="Duplicate ticket IDs"):
        load_workspace(target)


def test_rejects_unknown_diagnostic_ticket(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    sessions = json.loads((target / "diagnostic_sessions.json").read_text())
    sessions[0]["ticket_id"] = "SUP-999"
    (target / "diagnostic_sessions.json").write_text(json.dumps(sessions))

    with pytest.raises(ValueError, match="references unknown ticket"):
        load_workspace(target)


def test_rejects_incomplete_priority_matrix(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    policy = json.loads((target / "policy.json").read_text())
    del policy["priority_matrix"]["team"]["critical"]
    (target / "policy.json").write_text(json.dumps(policy))

    with pytest.raises(ValueError, match="Invalid priority for team/critical"):
        load_workspace(target)


def test_rejects_event_before_ticket_creation(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    tickets = json.loads((target / "tickets.json").read_text())
    tickets[0]["events"][0]["at"] = "2026-08-19T07:59:00Z"
    (target / "tickets.json").write_text(json.dumps(tickets))

    with pytest.raises(ValueError, match="event before ticket creation"):
        load_workspace(target)

