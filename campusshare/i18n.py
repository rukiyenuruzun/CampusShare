"""Türkçe / İngilizce arayüz desteği.

Kaynak dil Türkçedir: kodda ve şablonlarda Türkçe metin ``_("...")`` içine
yazılır, İngilizcesi ``translations_en.py`` dosyasındaki sözlükten bulunur.
Veritabanında saklanan değerler (kategori, paylaşım türü, durum vb.) her zaman
Türkçe kalır; yalnızca ekrana yazılırken ``|translate`` ile çevrilir.
"""

import re

from flask import Blueprint, current_app, has_request_context, redirect, request

from .translations_en import EN, SYSTEM_PATTERNS_EN


LANGUAGES = ("tr", "en")
DEFAULT_LANGUAGE = "tr"
LANGUAGE_COOKIE = "campusshare_lang"
ONE_YEAR = 60 * 60 * 24 * 365

bp = Blueprint("i18n", __name__)

_COMPILED_PATTERNS = [
    (re.compile(pattern, re.DOTALL), template)
    for pattern, template in SYSTEM_PATTERNS_EN
]


def get_language():
    if not has_request_context():
        return DEFAULT_LANGUAGE
    language = request.cookies.get(LANGUAGE_COOKIE)
    return language if language in LANGUAGES else DEFAULT_LANGUAGE


def gettext(message, **values):
    """Metni seçili dile çevirir; çevirisi yoksa Türkçesini döndürür.

    İngilizce karşılık (tekil, çoğul) ikilisiyse ``n`` değerine göre seçilir.
    """
    text = message
    if get_language() == "en":
        text = EN.get(message, message)
        if isinstance(text, tuple):
            text = text[0] if values.get("n") == 1 else text[1]
    return text.format(**values) if values else text


def translate_system(text):
    """Türkçe kaydedilmiş sistem metinlerini (bildirim, talep, fiyat) çevirir.

    Kullanıcıların yazdığı metinler kalıplara uymadığı için aynen kalır.
    """
    if not text or get_language() != "en":
        return text
    for pattern, template in _COMPILED_PATTERNS:
        match = pattern.fullmatch(text)
        if match:
            values = {
                # "t_" ile başlayan gruplar sabit değerlerdir ve ayrıca çevrilir.
                name: (gettext(value) if name.startswith("t_") else value) if value else ""
                for name, value in match.groupdict().items()
            }
            return template.format(**values)
    return text


@bp.get("/dil/<language>")
def set_language(language):
    from .auth import safe_next_url

    next_url = request.args.get("next", "")
    if next_url[1:2] in ("/", "\\"):
        next_url = ""  # "//site.com" gibi dış adreslere yönlendirme yapılmaz
    response = redirect(safe_next_url(next_url))
    if language in LANGUAGES:
        response.set_cookie(
            LANGUAGE_COOKIE,
            language,
            max_age=ONE_YEAR,
            samesite="Lax",
            httponly=True,
            secure=current_app.config["SESSION_COOKIE_SECURE"],
        )
    return response


def init_app(app):
    app.register_blueprint(bp)
    app.jinja_env.globals["_"] = gettext
    app.jinja_env.filters["translate"] = gettext
    app.jinja_env.filters["translate_system"] = translate_system

    @app.context_processor
    def inject_language():
        # Yalnızca GET sayfaları adresiyle yeniden açılabilir.
        next_url = request.full_path.rstrip("?") if has_request_context() else "/"
        return {"lang": get_language(), "language_next_url": next_url}
