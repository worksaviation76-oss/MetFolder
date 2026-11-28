"""Shared list behaviour: latest N rows, From/To filter, Older/Newer paging, Excel/CSV of exactly what is shown."""
import csv
from datetime import datetime, time, timedelta
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.utils import timezone

FMT = "%Y-%m-%dT%H:%M"


def _parse(v, default):
    try:
        return timezone.make_aware(datetime.strptime(v, FMT))
    except (TypeError, ValueError):
        return default


def listing(request, qs, field, columns, filename):
    today = timezone.localdate()
    d_from = _parse(request.GET.get("from"), timezone.make_aware(datetime.combine(today - timedelta(days=1), time.min)))
    d_to = _parse(request.GET.get("to"), timezone.make_aware(datetime.combine(today, time(23, 59))))
    try:
        rows = max(1, min(100, int(request.GET.get("rows", 50))))
    except ValueError:
        rows = 50
    filtered = request.GET.get("f") == "1"
    qs = qs.order_by("-" + field, "-pk")
    if filtered:
        qs = qs.filter(**{field + "__range": (d_from, d_to)})
    page = Paginator(qs, rows).get_page(request.GET.get("page", 1))
    ctx = {"page": page, "rows": rows, "filtered": filtered,
           "d_from": timezone.localtime(d_from).strftime(FMT), "d_to": timezone.localtime(d_to).strftime(FMT)}
    fmt = request.GET.get("export")
    if fmt in ("csv", "xlsx"):
        items = qs if filtered else page.object_list
        data = [[h for h, _ in columns]] + [[fn(o) for _, fn in columns] for o in items]
        return ctx, export(data, fmt, filename)
    return ctx, None


def export(data, fmt, filename):
    if fmt == "csv":
        r = HttpResponse(content_type="text/csv")
        r["Content-Disposition"] = f'attachment; filename="{filename}.csv"'
        csv.writer(r).writerows(data)
        return r
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    for row in data:
        ws.append([str(c) if c is not None else "" for c in row])
    r = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    r["Content-Disposition"] = f'attachment; filename="{filename}.xlsx"'
    wb.save(r)
    return r
