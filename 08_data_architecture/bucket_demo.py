# bucket_demo.py
# Put one file in a private Supabase Storage bucket, list the bucket, and share the file by a signed link
# Pairs with bucket_demo.R
# Course kit, module 22
#
# Topic: Tables and buckets on Supabase
#
# A bucket is a named folder of files in object storage. This script uploads one small file
# that ships with the kit (saved/hourly_day-001.csv), lists what the bucket holds, then makes
# a signed link: a web address for that one file that stops working after ten minutes.
#
# If you haven't already, install the package...
# pip install supabase
#
# Run it from anywhere:
#   python3 08_data_architecture/bucket_demo.py
#
# It reads two settings from the environment, never from this file:
#   SUPABASE_URL   your project's address
#   SUPABASE_KEY   the project's SECRET key (sb_secret_...). Server-side only.
# No project yet? Leave them unset and the script runs in STUB mode: it prints every request
# it would make, sends nothing, and exits 0.

# 0. SETUP ###################################

## 0.1 Load Packages #################################

import os  # for reading settings from the environment
import sys  # for exiting with a plain message
from pathlib import Path  # for file paths that work on every computer

## 0.2 Configuration #################################

HERE = Path(__file__).resolve().parent
BUCKET = "team-files"
FILE = HERE / "saved" / "hourly_day-001.csv"
NAME = "hourly/day-001.csv"  # the file's name inside the bucket
EXPIRES_IN = 600  # seconds a signed link keeps working: ten minutes

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")

# No address or no key means STUB mode: say so loudly, and send nothing.
STUB = not (SUPABASE_URL and SUPABASE_KEY)
if STUB:
    print("=" * 60)
    print("STUB MODE: SUPABASE_URL and SUPABASE_KEY are not set.")
    print("Nothing is sent to Supabase. This prints what the script would do.")
    print("=" * 60)

if not FILE.exists():
    sys.exit(f"No {FILE.name} next to this script. Run it from the course repo.")
print(f"{NAME}: {FILE.stat().st_size} bytes")

# 1. MAKE SURE THE BUCKET IS PRIVATE ###################################

# A public bucket serves every file to anyone who guesses the name. Ours is private.
if STUB:
    print(f"STUB: would create bucket {BUCKET} with public = False, if it does not exist yet.")
else:
    from supabase import create_client  # for the Supabase client (only needed for a real run)

    server = create_client(SUPABASE_URL, SUPABASE_KEY)
    if BUCKET not in [b.name for b in server.storage.list_buckets()]:
        server.storage.create_bucket(BUCKET, options={"public": False})
        print(f"Created private bucket {BUCKET}.")
    else:
        print(f"Bucket {BUCKET} already exists.")

# 2. UPLOAD THE FILE ###################################

# The file goes in whole. Nobody asks questions about its rows here; they read it or hand it over.
# upsert = "true" replaces a file of the same name, so a second run does not fail.
if STUB:
    print(f"STUB: would POST {FILE.name} to /storage/v1/object/{BUCKET}/{NAME}")
else:
    server.storage.from_(BUCKET).upload(NAME, FILE, {"content-type": "text/csv", "upsert": "true"})
    print(f"Uploaded {NAME}.")

# 3. LIST WHAT THE BUCKET HOLDS ###################################

if STUB:
    print(f"STUB: would POST to /storage/v1/object/list/{BUCKET} with prefix = hourly")
    print(f"      and print one line per file, here: {NAME}")
else:
    for f in server.storage.from_(BUCKET).list("hourly"):
        print(f"In the bucket: hourly/{f['name']}")

# 4. MAKE A SIGNED LINK ###################################

# A signed link lets one person fetch one file without a key, until it expires.
# Send the link, never the key.
if STUB:
    print(f"STUB: would POST to /storage/v1/object/sign/{BUCKET}/{NAME}")
    print(f"      with expiresIn = {EXPIRES_IN}, and print the link it returns.")
else:
    signed = server.storage.from_(BUCKET).create_signed_url(NAME, EXPIRES_IN)
    print(f"Signed link, good for {EXPIRES_IN // 60} minutes:")
    print(signed["signedURL"])
