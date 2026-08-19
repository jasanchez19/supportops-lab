from __future__ import annotations

import hashlib
import json
from pathlib import Path


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    manifest_path = Path("docs/images/visual-manifest.json")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SystemExit("visual manifest is missing; run scripts/visual_qa.mjs") from exc

    errors = []
    report = Path(manifest["report"])
    if not report.is_file() or _sha256(report) != manifest["reportSha256"]:
        errors.append(f"{report} does not match the reviewed visual manifest")

    for name, expected in manifest["images"].items():
        image = Path(name)
        if not image.is_file():
            errors.append(f"missing reviewed image: {image}")
        elif _sha256(image) != expected:
            errors.append(f"reviewed image changed: {image}")

    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Visual manifest verified for {len(manifest['images'])} images and {report}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
