import datetime
import io
import json
import zipfile


BACKUP_TABLES = (
    ("sleep_logs", ("id",)),
    ("energy_checkins", ("id",)),
    ("gym_logs", ("id",)),
    ("oral_health_logs", ("routine_date", "action")),
    ("oral_health_preferences", ("id",)),
    ("skincare_products", ("id",)),
    ("skincare_logs", ("id",)),
    ("app_goals", ("goal_key",)),
    ("step_logs", ("log_date",)),
    ("supplements", ("id",)),
    ("supplement_logs", ("id",)),
    ("nutrition_logs", ("log_date",)),
    ("personal_goals", ("id",)),
    ("weekly_workout_schedule", ("day_of_week",)),
    ("gym_workout_drafts", ("id",)),
    ("streak_achievements", ("achievement_key",)),
)
MISSING_TABLE_CODES = {"42P01", "PGRST205"}


def _read_table(supabase, table, order_columns, page_size):
    rows = []
    start = 0
    while True:
        query = supabase.table(table).select("*")
        for column in order_columns:
            query = query.order(column)
        page = query.range(start, start + page_size - 1).execute().data
        rows.extend(page)
        if len(page) < page_size:
            return rows
        start += page_size


def create_full_backup(supabase, page_size=1000, created_at=None):
    """Return a ZIP archive of app tables and a table-by-table manifest."""
    from postgrest.exceptions import APIError

    if page_size < 1:
        raise ValueError("page_size must be greater than zero")
    if created_at is None:
        created_at = datetime.datetime.now(datetime.timezone.utc)
    if created_at.tzinfo is None:
        raise ValueError("created_at must include a timezone")

    manifest = {
        "format_version": 1,
        "created_at": created_at.isoformat(),
        "tables": {},
    }
    archive_buffer = io.BytesIO()
    with zipfile.ZipFile(archive_buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "README.txt",
            (
                "Personal wellness app data backup.\n"
                "This archive contains sensitive personal information; store it "
                "securely.\n"
                "Each configured database table is exported as a JSON array.\n"
                "Tables not installed in Supabase are listed in backup-manifest.json.\n"
                "Restoration is manual: use the Supabase SQL Editor or API to "
                "reinsert each table's JSON array in dependency order.\n"
            ),
        )
        for table, order_columns in BACKUP_TABLES:
            try:
                rows = _read_table(
                    supabase,
                    table,
                    order_columns,
                    page_size,
                )
            except APIError as exc:
                if exc.code not in MISSING_TABLE_CODES:
                    raise
                manifest["tables"][table] = {"status": "not_configured"}
                continue

            archive.writestr(
                f"{table}.json",
                json.dumps(rows, indent=2, sort_keys=True, default=str) + "\n",
            )
            manifest["tables"][table] = {
                "status": "exported",
                "rows": len(rows),
            }

        archive.writestr(
            "backup-manifest.json",
            json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        )

    return archive_buffer.getvalue(), manifest
