from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from cryptography.fernet import Fernet
from flask_login import UserMixin
import os

db = SQLAlchemy()
bcrypt = Bcrypt()
fernet = Fernet(os.getenv('FERNET_KEY').encode())

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default='client')
    is_active_db = db.Column(db.Boolean, default=True)  # Для блокировки

    encrypted_phone = db.Column(db.LargeBinary, nullable=True)
    encrypted_fullname = db.Column(db.LargeBinary, nullable=True)

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

    def set_phone(self, phone):
        self.encrypted_phone = fernet.encrypt(phone.encode())

    def get_phone(self):
        if self.encrypted_phone:
            return fernet.decrypt(self.encrypted_phone).decode()
        return None

    def set_fullname(self, fullname):
        self.encrypted_fullname = fernet.encrypt(fullname.encode())

    def get_fullname(self):
        if self.encrypted_fullname:
            return fernet.decrypt(self.encrypted_fullname).decode()
        return None

    # Свойство для Flask-Login
    @property
    def is_active(self):
        return self.is_active_db

class RecyclingRequest(db.Model):
    __tablename__ = 'recycling_requests'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    appliance_type = db.Column(db.String(100), nullable=False)
    encrypted_address = db.Column(db.LargeBinary, nullable=False)
    preferred_date = db.Column(db.Date, nullable=False)  # Теперь Date, а не String
    status = db.Column(db.String(20), default='new')
    weight_kg = db.Column(db.Float, nullable=True)
    estimated_price = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    user = db.relationship('User', backref='requests')

    def set_address(self, address):
        self.encrypted_address = fernet.encrypt(address.encode())

    def get_address(self):
        if self.encrypted_address:
            return fernet.decrypt(self.encrypted_address).decode()
        return None