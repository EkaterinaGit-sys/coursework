import re
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, SubmitField, FloatField, DateField
from wtforms.validators import DataRequired, Length, NumberRange, ValidationError, EqualTo

def validate_phone(form, field):
    pattern = r'^(\+7|8)\d{10}$'
    if not re.match(pattern, field.data):
        raise ValidationError('Телефон должен быть в формате +7XXXXXXXXXX или 8XXXXXXXXXX (например, +79161234567)')

def validate_fullname(form, field):
    parts = field.data.strip().split()
    if len(parts) < 2:
        raise ValidationError('ФИО должно содержать минимум 2 слова (например, Иванов Иван)')
    for part in parts:
        if not re.match(r'^[А-Яа-яЁё\-]+$', part):
            raise ValidationError('ФИО может содержать только русские буквы и дефисы')

class RegisterForm(FlaskForm):
    username = StringField('Логин', validators=[
        DataRequired(message='Введите логин'),
        Length(min=3, max=80, message='Логин должен быть от 3 до 80 символов')
    ])
    password = PasswordField('Пароль', validators=[
        DataRequired(message='Введите пароль'),
        Length(min=6, message='Пароль должен быть не менее 6 символов')
    ])
    fullname = StringField('ФИО', validators=[
        DataRequired(message='Введите ФИО'),
        Length(max=100, message='ФИО не должно превышать 100 символов'),
        validate_fullname
    ])
    phone = StringField('Телефон', validators=[
        DataRequired(message='Введите телефон'),
        validate_phone
    ])
    submit = SubmitField('Зарегистрироваться')

class LoginForm(FlaskForm):
    username = StringField('Логин', validators=[DataRequired(message='Введите логин')])
    password = PasswordField('Пароль', validators=[DataRequired(message='Введите пароль')])
    submit = SubmitField('Войти')

class RequestForm(FlaskForm):
    appliance_type = SelectField('Тип техники', choices=[
        ('refrigerator', 'Холодильник'),
        ('washing_machine', 'Стиральная машина'),
        ('tv', 'Телевизор'),
        ('air_conditioner', 'Кондиционер'),
        ('other', 'Другое')
    ], validators=[DataRequired(message='Выберите тип техники')])

    address = StringField('Адрес вывоза', validators=[
        DataRequired(message='Введите адрес'),
        Length(max=40, message='Адрес не должен превышать 40 символов (например: г. Москва, ул. Ленина, д. 1)')
    ])

    preferred_date = DateField('Желаемая дата', validators=[
        DataRequired(message='Выберите дату')
    ], format='%Y-%m-%d')

    weight_kg = FloatField('Примерный вес (кг)', validators=[
        DataRequired(message='Введите вес'),
        NumberRange(min=1, max=1000, message='Вес должен быть от 1 до 1000 кг')
    ])

    submit = SubmitField('Отправить заявку')

class ChangePasswordForm(FlaskForm):
    old_password = PasswordField('Текущий пароль', validators=[
        DataRequired(message='Введите текущий пароль')
    ])
    new_password = PasswordField('Новый пароль', validators=[
        DataRequired(message='Введите новый пароль'),
        Length(min=6, message='Пароль должен быть не менее 6 символов')
    ])
    confirm_password = PasswordField('Повторите новый пароль', validators=[
        DataRequired(message='Повторите пароль'),
        EqualTo('new_password', message='Пароли не совпадают')
    ])
    submit = SubmitField('Сменить пароль')