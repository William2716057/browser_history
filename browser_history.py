
import sqlite3
import os
import shutil
import tempfile
import csv

from pathlib import Path
from datetime import datetime, timedelta, timezone

# Browser history database locations
browsers = {
    "Chrome": Path(os.environ["LOCALAPPDATA"]) /
              "Google/Chrome/User Data",

    "Edge": Path(os.environ["LOCALAPPDATA"]) /
            "Microsoft/Edge/User Data"
}

# Store extracted history
history = []

# Windows browsers use the WebKit timestamp format:
# Microseconds since 1601-01-01 UTC
epoch = datetime(1601, 1, 1, tzinfo=timezone.utc)

def convert_timestamp(timestamp):
    if timestamp == 0:
        return "Unknown"

    date = epoch + timedelta(microseconds=timestamp)
    return date.isoformat()


for browser, browser_path in browsers.items():

    if not browser_path.exists():
        continue

    # Find browser profiles
    profiles = [
        folder for folder in browser_path.iterdir()
        if folder.is_dir() and
        (folder.name == "Default" or
         folder.name.startswith("Profile"))
    ]

    for profile in profiles:

        database = profile / "History"

        if not database.exists():
            continue

        # Copy database because the browser may be using it
        with tempfile.NamedTemporaryFile(
            suffix=".db", delete=False
        ) as temp:

            temp_path = temp.name

        try:
            shutil.copy2(database, temp_path)

            connection = sqlite3.connect(temp_path)
            cursor = connection.cursor()

            cursor.execute("""
                SELECT
                    url,
                    title,
                    visit_count,
                    last_visit_time
                FROM urls
                ORDER BY last_visit_time DESC
            """)

            results = cursor.fetchall()

            for url, title, visits, timestamp in results:

                history.append({
                    "Browser": browser,
                    "Profile": profile.name,
                    "URL": url,
                    "Title": title,
                    "Visits": visits,
                    "Last Visited": convert_timestamp(timestamp)
                })

            connection.close()

        except sqlite3.Error as error:
            print(f"Database error: {error}")

        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)


# Export results
with open("browser_history.csv", "w",
          newline="", encoding="utf-8") as file:

    fields = [
        "Browser",
        "Profile",
        "URL",
        "Title",
        "Visits",
        "Last Visited"
    ]

    writer = csv.DictWriter(file, fieldnames=fields)
    writer.writeheader()
    writer.writerows(history)

print(f"Extracted {len(history)} URLs.")

for entry in history:
    print(entry["URL"])
