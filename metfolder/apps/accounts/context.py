from django.conf import settings


def org(request):
    unread = 0
    if request.user.is_authenticated:
        unread = request.user.notifications.filter(is_read=False).count()
    return {"ORG_HEADER": settings.ORG_HEADER, "ORG_FOOTER": settings.ORG_FOOTER, "unread_count": unread}
