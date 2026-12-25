from django.contrib import admin
from django.urls import path, re_path
from desk import views as v
from django.views.decorators.cache import never_cache

urlpatterns = [
    path("favorite/<int:pk>/", v.favorite),
    path("chat/", never_cache(v.chat)),
    path("chat/<int:pk>/", never_cache(v.chat)),
    path("admin/", admin.site.urls),
    path("login/", v.login),
    path("leave/", v.leave),
    path("desk/", v.desk),
    path("desk/<int:pk>/", v.desk, name="order"),
    path("desk/<int:pk>/action/", v.act),
    path("submit/", v.submit),
    path("stripe/", v.webhook),
    path("", never_cache(v.page)),
    re_path(r"^(?P<name>[a-z-]+)\.html$", never_cache(v.page)),
    re_path(r"^(?P<path>(?:css/|js/|media/|cars/).*|[a-z]+\.(?:webp|svg))$", v.asset),
]

from django.conf import settings
from django.views.static import serve
from pathlib import Path

if settings.LOCAL:
    urlpatterns.append(
        re_path(
            r"^static/admin/(?P<path>.*)$",
            serve,
            {"document_root": Path(admin.__file__).parent / "static" / "admin"},
        )
    )
