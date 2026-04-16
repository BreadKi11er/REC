from __future__ import annotations

import argparse
import json
import os

from content_service import ACGContentService


def main():
    parser = argparse.ArgumentParser(
        description="Pre-translate recommendation text pool and persist to translation cache."
    )
    parser.add_argument(
        "--type",
        dest="content_type",
        default="all",
        choices=["all", "game", "anime", "manga"],
        help="content type scope",
    )
    parser.add_argument(
        "--limit",
        dest="per_type_limit",
        type=int,
        default=1200,
        help="max items scanned per content type",
    )
    args = parser.parse_args()

    content = ACGContentService()
    result = content.warmup_translation_cache(
        content_type=args.content_type,
        per_type_limit=max(50, int(args.per_type_limit or 1200)),
    )
    runtime = content.translation.get_runtime_stats()
    payload = {
        "warmup": result,
        "runtime": runtime,
        "cache_path": os.path.abspath(str(runtime.get("cache_path") or "")),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
