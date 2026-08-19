from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Sequence

from .analysis import analyze_workspace
from .diagnostics import run_diagnostic_session
from .loader import load_workspace
from .reporting import write_reports


def _timestamp(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("use an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise argparse.ArgumentTypeError("timestamp must include a timezone")
    return parsed.astimezone(timezone.utc)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="supportops", description="Analyze a synthetic service desk.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="Validate every public data contract.")
    validate.add_argument("--data-dir", type=Path, default=Path("data"))

    analyze = subparsers.add_parser("analyze", help="Generate JSON, Markdown, and HTML reports.")
    analyze.add_argument("--data-dir", type=Path, default=Path("data"))
    analyze.add_argument("--output-dir", type=Path, default=Path("reports"))
    analyze.add_argument("--as-of", type=_timestamp)

    diagnose = subparsers.add_parser("diagnose", help="Run one recorded diagnostic session.")
    diagnose.add_argument("session_id")
    diagnose.add_argument("--data-dir", type=Path, default=Path("data"))
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        workspace = load_workspace(args.data_dir)
        if args.command == "validate":
            print(
                f"Validated {len(workspace.tickets)} tickets, {len(workspace.articles)} articles, "
                f"{len(workspace.playbooks)} playbooks, and {len(workspace.diagnostic_sessions)} diagnostic sessions."
            )
            return 0
        if args.command == "analyze":
            report = analyze_workspace(workspace, as_of=args.as_of)
            write_reports(report, args.output_dir)
            print(f"Wrote support-report.json, .md, and .html to {args.output_dir}.")
            return 0
        if args.command == "diagnose":
            sessions = {item.id: item for item in workspace.diagnostic_sessions}
            if args.session_id not in sessions:
                raise ValueError(f"Unknown diagnostic session: {args.session_id}")
            session = sessions[args.session_id]
            result = run_diagnostic_session(session, workspace.playbook_index()[session.playbook_id])
            print(json.dumps(result.__dict__, indent=2, default=list))
            return 0
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

