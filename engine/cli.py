"""Command line interface for the engine.

Examples (run on a capable machine, never on the dev laptop):
    python -m engine info clip.mp4
    python -m engine silence clip.mp4
    python -m engine scenes clip.mp4
    python -m engine captions clip.mp4 --srt out.srt
    python -m engine proxy clip.mp4
"""
from __future__ import annotations

import argparse
import json

from engine.ai.engine import get_engine
from engine.core import ffmpeg, proxy
from engine.tasks import captions, scenes, silence


def _info(path: str) -> dict:
    info = ffmpeg.probe(path)
    return {"duration": info.duration, "has_video": info.has_video, "has_audio": info.has_audio}


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="engine", description="AI video editor engine CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("info", help="show media information")
    p.add_argument("path")

    p = sub.add_parser("silence", help="detect silence and show keep ranges")
    p.add_argument("path")
    p.add_argument("--noise-db", type=float, default=-35.0)
    p.add_argument("--min-silence", type=float, default=0.5)

    p = sub.add_parser("scenes", help="detect scenes")
    p.add_argument("path")
    p.add_argument("--threshold", type=float, default=27.0)

    p = sub.add_parser("captions", help="transcribe and optionally write SRT")
    p.add_argument("path")
    p.add_argument("--model", default="base")
    p.add_argument("--language", default=None)
    p.add_argument("--srt", default=None)

    p = sub.add_parser("proxy", help="build a lightweight proxy for editing")
    p.add_argument("path")
    p.add_argument("--height", type=int, default=proxy.PROXY_HEIGHT)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.command == "info":
        print(json.dumps(_info(args.path), indent=2))

    elif args.command == "silence":
        silences = silence.detect_silence(
            args.path, noise_db=args.noise_db, min_silence=args.min_silence
        )
        keeps = silence.keep_intervals(ffmpeg.probe(args.path).duration, silences)
        print(json.dumps(
            {
                "silences": [[s.start, s.end] for s in silences],
                "keep": [[k.start, k.end] for k in keeps],
            },
            indent=2,
        ))

    elif args.command == "scenes":
        result = scenes.detect_scenes(args.path, threshold=args.threshold)
        print(json.dumps([[s.start, s.end] for s in result], indent=2))

    elif args.command == "captions":
        backend = get_engine().selected
        language, caps = captions.transcribe(
            args.path,
            model_size=args.model,
            language=args.language,
            device=backend.whisper_device(),
            compute_type=backend.whisper_compute_type(),
        )
        srt = captions.to_srt(caps)
        if args.srt:
            with open(args.srt, "w", encoding="utf-8") as fh:
                fh.write(srt)
            print(f"wrote {len(caps)} captions ({language}) to {args.srt}")
        else:
            print(srt)

    elif args.command == "proxy":
        print(str(proxy.make_proxy(args.path, height=args.height)))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
