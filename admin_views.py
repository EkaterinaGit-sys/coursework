from flask_admin.contrib.sqla import ModelView
from flask_admin import AdminIndexView, expose
from flask_login import current_user
from flask import redirect, url_for, request, flash
from models import User, RecyclingRequest, db
import string
import random


class SecureModelView(ModelView):
    def is_accessible(self):
        return current_user.is_authenticated and current_user.role == 'admin'

    def inaccessible_callback(self, name, **kwargs):
        return redirect(url_for('login', next=request.url))


class UserAdminView(SecureModelView):
    column_list = ('id', 'username', 'role', 'is_active_db')
    column_searchable_list = ('username',)
    column_filters = ('role', 'is_active_db')
    form_excluded_columns = ('password_hash', 'encrypted_phone', 'encrypted_fullname', 'requests')
    can_create = False
    can_edit = True
    can_delete = True
    list_template = 'admin/user_list.html'

    # Переименовываем заголовки на русский для удобства
    column_labels = {
        'id': 'ID',
        'username': 'Логин',
        'role': 'Роль',
        'is_active_db': 'Активен'
    }

    @expose('/reset_password/<int:user_id>', methods=['GET', 'POST'])
    def reset_password(self, user_id):
        user = User.query.get_or_404(user_id)
        if request.method == 'POST':
            new_password = request.form.get('new_password')
            if new_password and len(new_password) >= 6:
                user.set_password(new_password)
                db.session.commit()
                flash(f'Пароль пользователя {user.username} успешно сброшен на "{new_password}".', 'success')
                return redirect(url_for('.index_view'))
            else:
                flash('Пароль должен быть не менее 6 символов.', 'error')
        random_pass = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
        return self.render('admin/reset_password.html', user=user, suggested_pass=random_pass)

    @expose('/toggle_active/<int:user_id>')
    def toggle_active(self, user_id):
        user = User.query.get_or_404(user_id)
        if user.username == 'admin':
            flash('Нельзя заблокировать главного администратора.', 'error')
            return redirect(url_for('.index_view'))
        user.is_active_db = not user.is_active_db
        db.session.commit()
        status = 'разблокирован' if user.is_active_db else 'заблокирован'
        flash(f'Пользователь {user.username} {status}.', 'success')
        return redirect(url_for('.index_view'))


class RequestAdminView(SecureModelView):
    # Настраиваем колонки так же, как на странице сотрудника
    column_list = ('id', 'user', 'appliance_type', 'status', 'weight_kg', 'estimated_price', 'preferred_date')

    # Русские названия для колонок
    column_labels = {
        'id': 'ID',
        'user': 'Клиент (ФИО)',
        'appliance_type': 'Техника',
        'status': 'Статус',
        'weight_kg': 'Вес (кг)',
        'estimated_price': 'Оценка (₽)',
        'preferred_date': 'Дата вывоза',
        'encrypted_address': 'Адрес'
    }

    # По каким полям работает поиск
    column_searchable_list = ('appliance_type', 'status')

    # Удобные фильтры (Flask-Admin сам сгенерирует выпадающие списки)
    column_filters = ('status', 'appliance_type')

    # Настройка отображения связей (Клиент - это связь с таблицей User)
    column_formatters = {
        # Обрезаем длинные ФИО, если они есть
        'user': lambda v, c, m, p: m.user.get_fullname() if m.user.get_fullname() else m.user.username,
        # Обрезаем длинные адреса, чтобы таблица не расширялась
        'encrypted_address': lambda v, c, m, p: (m.get_address()[:20] + '...') if m.get_address() and len(
            m.get_address()) > 20 else m.get_address()
    }

    can_create = False
    can_edit = True
    can_delete = True
    page_size = 50


class MyAdminIndexView(AdminIndexView):
    @expose('/')
    def index(self):
        if not current_user.is_authenticated or current_user.role != 'admin':
            return redirect(url_for('login', next=request.url))
        users_count = User.query.count()
        requests_count = RecyclingRequest.query.count()
        return self.render('admin/index.html', users_count=users_count, requests_count=requests_count)