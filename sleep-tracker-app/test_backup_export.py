import datetime
import io
import json
import unittest
import zipfile

from backup_export import create_full_backup
from postgrest.exceptions import APIError


class FakeResult:
    def __init__(self, data):
        self.data = data


class FakeQuery:
    def __init__(self, rows):
        self.rows = rows
        self.order_columns = []
        self.start = 0
        self.end = None

    def select(self, columns):
        return self

    def order(self, column):
        self.order_columns.append(column)
        return self

    def range(self, start, end):
        self.start = start
        self.end = end
        return self

    def execute(self):
        rows = sorted(
            self.rows,
            key=lambda row: tuple(row[column] for column in self.order_columns),
        )
        return FakeResult(rows[self.start : self.end + 1])


class FakeSupabase:
    def __init__(self, rows_by_table):
        self.rows_by_table = rows_by_table

    def table(self, name):
        return FakeQuery(self.rows_by_table.get(name, []))


class SupabaseWithMissingTable(FakeSupabase):
    def table(self, name):
        if name == "energy_checkins":
            raise APIError(
                {
                    "code": "PGRST205",
                    "message": "Table not found",
                }
            )
        return super().table(name)


class BackupExportTests(unittest.TestCase):
    def test_backup_contains_all_configured_table_data_and_manifest(self):
        supabase = FakeSupabase(
            {
                "sleep_logs": [
                    {"id": 3, "log_date": "2026-12-03"},
                    {"id": 1, "log_date": "2026-12-01"},
                    {"id": 2, "log_date": "2026-12-02"},
                ],
                "gym_workout_drafts": [
                    {"id": 1, "draft_data": {"sets": [1, 2]}, "updated_at": None}
                ],
            }
        )
        created_at = datetime.datetime(
            2026,
            12,
            12,
            tzinfo=datetime.timezone.utc,
        )

        data, manifest = create_full_backup(
            supabase,
            page_size=2,
            created_at=created_at,
        )

        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            sleep_rows = json.loads(archive.read("sleep_logs.json"))
            draft_rows = json.loads(archive.read("gym_workout_drafts.json"))
            archived_manifest = json.loads(
                archive.read("backup-manifest.json")
            )
        self.assertEqual([row["id"] for row in sleep_rows], [1, 2, 3])
        self.assertEqual(draft_rows[0]["draft_data"], {"sets": [1, 2]})
        self.assertEqual(draft_rows[0]["updated_at"], None)
        self.assertEqual(manifest, archived_manifest)
        self.assertEqual(manifest["created_at"], created_at.isoformat())
        self.assertEqual(manifest["tables"]["sleep_logs"]["rows"], 3)
        self.assertEqual(
            manifest["tables"]["energy_checkins"]["status"],
            "exported",
        )

    def test_backup_manifest_marks_unconfigured_tables(self):
        _, manifest = create_full_backup(SupabaseWithMissingTable({}))
        self.assertEqual(
            manifest["tables"]["energy_checkins"],
            {"status": "not_configured"},
        )

    def test_backup_rejects_an_invalid_page_size(self):
        with self.assertRaises(ValueError):
            create_full_backup(FakeSupabase({}), page_size=0)


if __name__ == "__main__":
    unittest.main()
