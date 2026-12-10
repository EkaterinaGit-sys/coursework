from flask import Flask, render_template, redirect, url_for, flash, abort, request, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect, CSRFError
from flask_admin import Admin
from flask_admin.theme import Bootstrap4Theme
from config import Config
from models import db, bcrypt, User, RecyclingRequest
from forms import RegisterForm, LoginForm, RequestForm, ChangePasswordForm
from admin_views import UserAdminView, RequestAdminView, MyAdminIndexView
import functools
import logging
from logging.handlers import RotatingFileHandler
import random
from datetime import datetime, timedelta, date

app = Flask(__name__)
app.config.from_object(Config)

if not app.debug:
    handler = RotatingFileHandler('security.log', maxBytes=10240, backupCount=10)
    handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
    ))
    handler.setLevel(logging.INFO)
    app.logger.addHandler(handler)

db.init_app(app)
bcrypt.init_app(app)

csrf = CSRFProtect(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

admin = Admin(
    app,
    name='Утилизация',
    theme=Bootstrap4Theme(),
    index_view=MyAdminIndexView(name='Главная')
)
admin.add_view(UserAdminView(User, db, name='Пользователи'))
admin.add_view(RequestAdminView(RecyclingRequest, db, name='Заявки'))


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def role_required(*roles):
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role not in roles:
                app.logger.warning(
                    f'Попытка несанкционированного доступа: {current_user.username if current_user.is_authenticated else "Гость"} к {request.path}')
                abort(403)
            return f(*args, **kwargs)

        return decorated_function

    return decorator


@app.errorhandler(CSRFError)
def handle_csrf_error(e):
    app.logger.warning(f'CSRF-атака заблокирована: {e.description}. IP: {request.remote_addr}')
    return render_template('csrf_error.html', reason=e.description), 400


PRICE_PER_KG = {
    'refrigerator': 25,
    'washing_machine': 20,
    'tv': 15,
    'air_conditioner': 30,
    'other': 10
}


@app.context_processor
def inject_rates():
    return dict(PRICE_PER_KG=PRICE_PER_KG)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/catalog')
def catalog():
    items = [
        {'name': 'Холодильник', 'price': 'от 800 ₽',
         'desc': 'Вывоз и утилизация крупногабаритного холодильного оборудования.'},
        {'name': 'Стиральная машина', 'price': 'от 500 ₽', 'desc': 'Демонтаж, вывоз и переработка стиральных машин.'},
        {'name': 'Телевизор', 'price': 'от 300 ₽', 'desc': 'Утилизация телевизоров, включая ЭЛТ и ЖК-панели.'},
        {'name': 'Кондиционер', 'price': 'от 700 ₽', 'desc': 'Слив хладагента и вывоз кондиционеров.'},
        {'name': 'Другое', 'price': 'по запросу', 'desc': 'Прочая бытовая техника.'},
    ]
    return render_template('catalog.html', items=items)


@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash('Пользователь с таким логином уже существует')
            return redirect(url_for('register'))
        user = User(username=form.username.data, role='client')
        user.set_password(form.password.data)
        user.set_fullname(form.fullname.data)
        user.set_phone(form.phone.data)
        db.session.add(user)
        db.session.commit()
        app.logger.info(f'Зарегистрирован новый пользователь: {user.username}')
        flash('Регистрация успешна')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            if not user.is_active_db:
                flash('Ваш аккаунт заблокирован. Обратитесь к администратору.')
                return redirect(url_for('login'))
            login_user(user)
            app.logger.info(f'Успешный вход: {user.username}')
            flash('Вход выполнен')
            return redirect(url_for('dashboard'))
        app.logger.warning(f'Неудачная попытка входа: {form.username.data}. IP: {request.remote_addr}')
        flash('Неверный логин или пароль')
    return render_template('login.html', form=form)


@app.route('/logout')
@login_required
def logout():
    app.logger.info(f'Выход из системы: {current_user.username}')
    logout_user()
    return redirect(url_for('index'))


@app.route('/dashboard')
@login_required
def dashboard():
    requests = RecyclingRequest.query.filter_by(user_id=current_user.id).all()
    return render_template('dashboard.html', requests=requests)


@app.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.old_password.data):
            flash('Неверный текущий пароль. Попробуйте снова.', 'error')
            return render_template('change_password.html', form=form)

        if form.old_password.data == form.new_password.data:
            flash('Новый пароль должен отличаться от текущего.', 'error')
            return render_template('change_password.html', form=form)

        current_user.set_password(form.new_password.data)
        db.session.commit()

        app.logger.info(f'Пользователь {current_user.username} сменил пароль.')
        flash('Ваш пароль успешно изменен!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('change_password.html', form=form)


@app.route('/request/create', methods=['GET', 'POST'])
@login_required
def create_request():
    form = RequestForm()
    if form.validate_on_submit():
        if form.preferred_date.data < date.today():
            form.preferred_date.errors.append('Дата вывоза не может быть в прошлом')
            return render_template('create_request.html', form=form, rates=PRICE_PER_KG)

        rate = PRICE_PER_KG.get(form.appliance_type.data, 10)
        calculated_price = round(form.weight_kg.data * rate, 2)

        req = RecyclingRequest(
            user_id=current_user.id,
            appliance_type=form.appliance_type.data,
            preferred_date=form.preferred_date.data,
            weight_kg=form.weight_kg.data,
            estimated_price=calculated_price
        )
        req.set_address(form.address.data)

        db.session.add(req)
        db.session.commit()
        app.logger.info(f'Создана заявка ID {req.id} от пользователя {current_user.username}')
        flash(f'Заявка создана! Предварительная стоимость: {calculated_price} ₽')
        return redirect(url_for('dashboard'))
    return render_template('create_request.html', form=form, rates=PRICE_PER_KG)


@app.route('/employee/requests')
@login_required
@role_required('employee', 'admin')
def employee_requests():
    status_filter = request.args.get('status', '')
    appliance_filter = request.args.get('appliance_type', '')

    query = RecyclingRequest.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    if appliance_filter:
        query = query.filter_by(appliance_type=appliance_filter)

    requests = query.order_by(RecyclingRequest.created_at.desc()).all()

    statuses = [
        ('new', 'Новая'), ('assessed', 'Оценена'),
        ('scheduled', 'Запланирована'), ('completed', 'Выполнена')
    ]
    appliance_types = [
        ('refrigerator', 'Холодильник'), ('washing_machine', 'Стиральная машина'),
        ('tv', 'Телевизор'), ('air_conditioner', 'Кондиционер'), ('other', 'Другое')
    ]

    return render_template('employee_requests.html',
                           requests=requests,
                           status_filter=status_filter,
                           appliance_filter=appliance_filter,
                           statuses=statuses,
                           appliance_types=appliance_types)


@app.route('/employee/assess/<int:req_id>', methods=['GET', 'POST'])
@login_required
@role_required('employee', 'admin')
def assess_request(req_id):
    req = RecyclingRequest.query.get_or_404(req_id)

    if request.method == 'POST':
        weight = request.form.get('weight_kg')
        manual_price = request.form.get('estimated_price')
        status = request.form.get('status')

        if weight:
            req.weight_kg = float(weight)
            rate = PRICE_PER_KG.get(req.appliance_type, 10)
            req.estimated_price = round(req.weight_kg * rate, 2)
        elif manual_price:
            req.estimated_price = float(manual_price)

        if status:
            req.status = status

        db.session.commit()
        app.logger.info(f'Заявка ID {req.id} оценена сотрудником {current_user.username}')
        flash('Оценка сохранена')
        return redirect(url_for('employee_requests'))

    return render_template('assess_request.html', req=req, rates=PRICE_PER_KG)


@app.route('/api/datalens/stats')
def datalens_stats():
    total_requests = RecyclingRequest.query.count()
    total_users = User.query.count()
    statuses = db.session.query(RecyclingRequest.status, db.func.count(RecyclingRequest.id)).group_by(
        RecyclingRequest.status).all()
    status_dict = {status: count for status, count in statuses}
    avg_price = db.session.query(db.func.avg(RecyclingRequest.estimated_price)).scalar() or 0
    return jsonify({
        'total_requests': total_requests,
        'total_users': total_users,
        'status_distribution': status_dict,
        'average_price': round(float(avg_price), 2)
    })


@app.cli.command('seed-db')
def seed_db():
    if RecyclingRequest.query.count() >= 5000:
        print('База уже содержит достаточно данных.')
        return
    test_user = User.query.filter_by(username='testclient').first()
    if not test_user:
        test_user = User(username='testclient', role='client')
        test_user.set_password('test123')
        test_user.set_fullname('Тестовый Клиент')
        test_user.set_phone('+79998887766')
        db.session.add(test_user)
        db.session.commit()
    appliance_types = ['refrigerator', 'washing_machine', 'tv', 'air_conditioner', 'other']
    statuses = ['new', 'assessed', 'scheduled', 'completed']
    print('Генерация 5000 заявок...')
    requests = []
    for i in range(5000):
        random_days = random.randint(0, 365)
        created_date = datetime.now() - timedelta(days=random_days)
        req = RecyclingRequest(
            user_id=test_user.id,
            appliance_type=random.choice(appliance_types),
            preferred_date=created_date.date(),
            status=random.choice(statuses),
            estimated_price=random.randint(100, 5000) if random.random() > 0.3 else None,
            created_at=created_date
        )
        req.set_address(f'г. Москва, ул. Тестовая, д. {random.randint(1, 100)}')
        requests.append(req)
        if len(requests) >= 500:
            db.session.bulk_save_objects(requests)
            db.session.commit()
            requests = []
            print(f'Добавлено {i + 1} заявок...')
    if requests:
        db.session.bulk_save_objects(requests)
        db.session.commit()
    print('Готово! База заполнена 5000 заявками.')


@app.cli.command('init-db')
def init_db():
    db.create_all()
    if not User.query.filter_by(username='admin').first():
        admin_user = User(username='admin', role='admin')
        admin_user.set_password('admin123')
        admin_user.set_fullname('Администратор Системы')
        admin_user.set_phone('+70000000000')
        db.session.add(admin_user)
    if not User.query.filter_by(username='employee1').first():
        emp = User(username='employee1', role='employee')
        emp.set_password('emp123')
        emp.set_fullname('Сотрудник Оценки')
        emp.set_phone('+71111111111')
        db.session.add(emp)
    db.session.commit()
    print('БД инициализирована. admin/admin123, employee1/emp123')


if __name__ == '__main__':
    app.run(debug=True)