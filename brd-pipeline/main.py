"""BRD pipeline entry point.

Usage:
    python main.py --transcript sample_transcript.json   # local file (works today)
    python main.py --discussion <discussion-id>          # STUB until fetch is wired
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from fetch_conversation import fetch_conversation, load_local_transcript, transcript_to_text
from generate_docx import generate_docx
from structure import save_brd, structure_transcript


def run(transcript_path: str | None, discussion_id: str | None) -> None:
    # 1. Get the conversation
    conv_id = discussion_id
    if discussion_id:
        turns = fetch_conversation(discussion_id)  # STUB — raises until wired
    elif transcript_path:
        turns = load_local_transcript(transcript_path)
        # Pick up the real conversation id if the transcript file carries one
        if conv_id is None:
            try:
                import json as _json

                data = _json.loads(Path(transcript_path).read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    conv_id = data.get("conversation_id")
            except Exception:
                pass
    else:
        sys.exit("Provide --transcript <file> or --discussion <id>")

    transcript = transcript_to_text(turns)
    if not transcript.strip():
        sys.exit("Transcript is empty — nothing to structure.")

    print(f"[1/3] Loaded transcript: {len(turns)} turns")

    # 2. Structure into BRD JSON (gpt-4o-1)
    print(f"[2/3] Structuring with gpt-4o-1 ...")
    brd = structure_transcript(transcript, discussion_id=conv_id)
    project = brd.get("project_name") or "Untitled_Project"
    json_path = save_brd(brd, project)
    print(f"       -> {json_path}")

    # 3. Generate .docx
    print(f"[3/3] Generating Word document ...")
    safe_project = "".join(c if c.isalnum() or c in "-_" else "_" for c in project)
    docx_path = generate_docx(brd, f"BRD_{safe_project}")
    print(f"       -> {docx_path}")
    print("Done.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Transcript -> BRD .docx pipeline")
    parser.add_argument("--transcript", help="Path to local transcript JSON")
    parser.add_argument("--discussion", help="Foundry discussion id (STUB)")
    args = parser.parse_args()
    run(args.transcript, args.discussion)
