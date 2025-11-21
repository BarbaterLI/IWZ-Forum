import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'you-will-never-guess'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///forum.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = None
    # 安全配置
    SESSION_COOKIE_SECURE = True  # 在生产环境中使用HTTPS时启用
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    # 调试模式配置
    DEBUG = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    DEBUG_EXTREME_LOGGING = os.environ.get('DEBUG_EXTREME_LOGGING', 'False').lower() == 'true'
    # 缓存配置
    CACHE_TYPE = "SimpleCache"  # 使用简单内存缓存
    CACHE_DEFAULT_TIMEOUT = 300  # 默认缓存5分钟
