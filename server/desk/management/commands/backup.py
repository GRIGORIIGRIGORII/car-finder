import sqlite3
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone


class Command(BaseCommand):
    help = "Snapshot and verify the SQLite database outside the web root"

    def handle(self, **kwargs):
        src = settings.DATABASES["default"]["NAME"]
        if not src.is_file() or not src.stat().st_size:
            raise CommandError("Missing or empty database")
        folder = src.parent / "backups"
        folder.mkdir(mode=0o700, exist_ok=True)
        dest = folder / timezone.now().strftime("%Y%m%d-%H%M%S-%f.sqlite3")
        dest.touch(mode=0o600, exist_ok=False)
        with sqlite3.connect(src) as db, sqlite3.connect(dest) as target:
            db.backup(target)
            if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise CommandError("Snapshot failed verification")
        self.stdout.write(str(dest))
