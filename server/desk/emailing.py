from io import BytesIO

from PIL import Image, ImageOps
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string


def prepare_photos(files):
    if len(files) > 4 or sum(f.size for f in files) > 12 * 1024**2:
        raise ValidationError("Choose up to four photos, 12 MB total.")
    photos = []
    for upload in files:
        try:
            with Image.open(upload, formats=["JPEG", "PNG", "WEBP"]) as image:
                if image.width * image.height > 20000000:
                    raise ValidationError("Choose photos under 20 megapixels.")
                image.thumbnail((1400, 1050))
                clean = ImageOps.exif_transpose(image).convert("RGB")
                clean.info.clear()
                buf = BytesIO()
                clean.save(buf, "JPEG", quality=83)
                photos.append(buf.getvalue())
        except (OSError, ValueError, Image.DecompressionBombError) as exc:
            raise ValidationError("Use valid JPEG, PNG or WebP photos.") from exc
    return photos


def send_update(
    order, title, body, *, listing=None, photos=(), link="", recipient=None
):
    message = EmailMultiAlternatives(
        f"[FindCarsUSA sandbox] {order.number} · {title}",
        body,
        settings.DEFAULT_FROM_EMAIL,
        [recipient or order.client.email],
        reply_to=[settings.SUPPORT_EMAIL] if settings.SUPPORT_EMAIL else None,
    )
    html = render_to_string(
        "email.html",
        {
            "order": order,
            "title": title,
            "body": body,
            "listing": listing,
            "link": link,
            "count": len(photos),
            "support": settings.SUPPORT_EMAIL,
        },
    )
    message.attach_alternative(html, "text/html")
    for i, photo in enumerate(photos, 1):
        message.attach(f"{order.number}-{i}.jpg", photo, "image/jpeg")
    return message.send()
