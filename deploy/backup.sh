#!/bin/sh
# Nightly backup: crontab ->  0 2 * * * /srv/metfolder/deploy/backup.sh
set -e
D=/srv/backups/metfolder; mkdir -p "$D"; T=$(date +%Y%m%d)
pg_dump -U metfolder metfolder | gzip > "$D/db-$T.sql.gz"
tar czf "$D/media-$T.tgz" -C /srv/metfolder media
find "$D" -type f -mtime +30 -delete
