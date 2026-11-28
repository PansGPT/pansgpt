#!/usr/bin/env python3
# UTF-8 without a BOM keeps the shebang at byte zero. [PRELAUNCH FIX]
"""
Automated Cloudflare R2 CORS Configuration Script (Roadmap 5.1).
Sets CORS rules on the R2 bucket to allow web frontend direct PUT/GET uploads.
"""

import argparse
import asyncio
import os
import sys

# Ensure apps/api is on sys.path
sys.path.insert(  # [PRELAUNCH FIX]
    0,  # [PRELAUNCH FIX]
    os.path.abspath(  # [PRELAUNCH FIX]
        os.path.join(os.path.dirname(__file__), "..", "apps", "api")  # [PRELAUNCH FIX]
    ),  # [PRELAUNCH FIX]
)  # [PRELAUNCH FIX]

from app.core.config import settings
from app.engines.storage import storage_engine


async def main():
    parser = argparse.ArgumentParser(
        description="Apply approved R2 browser CORS origins."
    )
    parser.add_argument("--origin", action="append", required=True)
    parser.add_argument("--apply", action="store_true", required=True)
    args = parser.parse_args()
    if not storage_engine.is_configured:
        raise SystemExit("Cloudflare R2 is not configured.")

    print(f"Applying CORS to {settings.r2_bucket_name} for {args.origin}")
    success = await storage_engine.put_bucket_cors(args.origin)
    if success:
        print("CORS rules applied successfully to R2 bucket.")
    else:
        raise SystemExit(
            "Failed to apply R2 CORS rules. Check bucket settings permissions."
        )


if __name__ == "__main__":
    asyncio.run(main())
