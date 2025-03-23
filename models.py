from app import db
from datetime import datetime

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    public_key = db.Column(db.Text, nullable=False)
    private_key_encrypted = db.Column(db.LargeBinary, nullable=False)  # Encrypted private key
    registration_date = db.Column(db.DateTime, default=datetime.utcnow)
    is_admin = db.Column(db.Boolean, default=False)  # Admin flag
    is_active = db.Column(db.Boolean, default=True)  # Account status
    last_login = db.Column(db.DateTime, nullable=True)  # Track last login
    documents = db.relationship('Document', backref='owner', lazy=True)
    access_logs = db.relationship('AccessLog', backref='user', lazy=True)

class Document(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    ipfs_hash = db.Column(db.String(64), nullable=False)  # Hash of the document in IPFS
    document_key = db.Column(db.LargeBinary, nullable=False)  # AES key for document encryption
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    access_logs = db.relationship('AccessLog', backref='document', lazy=True)

class AccessLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey('document.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    access_time = db.Column(db.DateTime, default=datetime.utcnow)
    action = db.Column(db.String(50), nullable=False)  # 'view', 'download', etc.
