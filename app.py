from flask import Flask, request, g
from flask_login import current_user
from flask_caching import Cache
from config import Config
from extensions import db, login_manager, csrf
from models import RequestLog
import time
import os

def create_app():
    # 初始化应用
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # 初始化缓存
    cache = Cache(app)
    
    # 配置安全设置（从配置文件读取）
    app.config.update(
        SESSION_COOKIE_SECURE=app.config.get('SESSION_COOKIE_SECURE', True),
        SESSION_COOKIE_HTTPONLY=app.config.get('SESSION_COOKIE_HTTPONLY', True),
        SESSION_COOKIE_SAMESITE=app.config.get('SESSION_COOKIE_SAMESITE', 'Lax')
    )
    
    # 初始化扩展
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = 'main.login'
    login_manager.login_message = '请先登录以访问此页面。'
    
    # 用户加载回调
    @login_manager.user_loader
    def load_user(user_id):
        from models import User
        return User.query.get(int(user_id))
    
    # 请求开始前记录时间
    @app.before_request
    def before_request():
        g.start_time = time.time()
        
        # 极端扩展日志记录（仅在调试模式下）
        if app.config.get('DEBUG_EXTREME_LOGGING', False):
            print(f"[EXTREME LOG] 请求开始: {request.method} {request.url}")
            print(f"[EXTREME LOG] 请求头: {dict(request.headers)}")
            if request.is_json:
                print(f"[EXTREME LOG] JSON数据: {request.get_json()}")
            elif request.form:
                print(f"[EXTREME LOG] 表单数据: {dict(request.form)}")
            elif request.args:
                print(f"[EXTREME LOG] 查询参数: {dict(request.args)}")
    
    # 请求结束后记录日志和添加安全头
    @app.after_request
    def after_request(response):
        # 添加安全头
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        
        # 记录请求日志（仅在非调试模式下记录，避免影响性能）
        if not app.config.get('DEBUG', False) and hasattr(g, 'start_time'):
            response_time = (time.time() - g.start_time) * 1000  # 转换为毫秒
            
            # 获取用户ID（如果已登录）
            user_id = None
            if current_user.is_authenticated:
                user_id = current_user.id
            
            # 创建请求日志记录
            log_entry = RequestLog(
                ip_address=request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr),
                user_agent=request.headers.get('User-Agent', ''),
                method=request.method,
                url=request.url,
                status_code=response.status_code,
                response_time=response_time,
                user_id=user_id,
                referrer=request.headers.get('Referer', ''),
                content_length=request.content_length or 0
            )
            
            try:
                # 在单独的线程中记录日志，避免阻塞响应
                import threading
                def log_request_async():
                    try:
                        # 创建新的数据库会话用于日志记录
                        from extensions import db as db_ext
                        from models import RequestLog
                        from flask import g, request
                        import time
                        
                        # 创建新的应用上下文用于日志记录
                        with app.app_context():
                            db_ext.session.add(log_entry)
                            db_ext.session.commit()
                    except Exception as e:
                        # 如果日志记录失败，简单打印错误，不影响主请求
                        print(f"异步日志记录失败: {str(e)}")
                
                # 启动异步日志记录线程
                log_thread = threading.Thread(target=log_request_async)
                log_thread.daemon = True
                log_thread.start()
            except Exception as e:
                print(f"启动日志记录线程失败: {str(e)}")
        
        # 极端扩展日志记录（仅在调试模式下）
        if app.config.get('DEBUG_EXTREME_LOGGING', False):
            response_time = (time.time() - g.start_time) * 1000 if hasattr(g, 'start_time') else 0
            print(f"[EXTREME LOG] 响应状态: {response.status_code}")
            print(f"[EXTREME LOG] 响应时间: {response_time:.2f}ms")
            print(f"[EXTREME LOG] 响应头: {dict(response.headers)}")
            print("=" * 80)
        
        return response
    
    # 注册路由
    from routes import bp as main_bp
    app.register_blueprint(main_bp)
    
    # 将cache实例添加到蓝图
    main_bp.cache = cache

    # 注册高级功能路由
    from routes_advanced import bp as advanced_bp
    app.register_blueprint(advanced_bp)
    advanced_bp.cache = cache
    
    return app

if __name__ == '__main__':
    app = create_app()
    # 在生产环境中应该使用WSGI服务器
    app.run(debug=True, ssl_context='adhoc')  # 临时启用HTTPS以支持安全cookie
