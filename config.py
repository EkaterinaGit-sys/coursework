import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- Настройки безопасности Cookies ---
    SESSION_COOKIE_HTTPONLY = True   # Запрещает доступ к куки через JavaScript (защита от XSS)
    SESSION_COOKIE_SAMESITE = 'Lax'  # Защищает от CSRF-атак через сторонние сайты
    SESSION_COOKIE_SECURE = False    # ВНИМАНИЕ: True только если у вас настроен HTTPS!
                                     # На локальном сервере (http://) должно быть False, иначе куки не передаются.

    # --- CSRF ---
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600 # Токен живет 1 час