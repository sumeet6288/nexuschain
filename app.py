import os
import logging
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import uuid
import io
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Base class for SQLAlchemy models
class Base(DeclarativeBase):
    pass

# Initialize SQLAlchemy
db = SQLAlchemy(model_class=Base)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default_secret_key_for_development")

# Configure SQLAlchemy
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///blockchain.db")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Initialize the database with the app
db.init_app(app)

# Import modules after db initialization to avoid circular imports
from blockchain import Blockchain, Block, Transaction
from crypto import generate_key_pair, encrypt_file, decrypt_file
from p2p import broadcast_new_block, get_peers, register_with_peers
from mock_ipfs import IPFSMock
from models import User, Document, AccessLog

# Initialize blockchain and IPFS mock
blockchain = Blockchain()
ipfs_mock = IPFSMock()

# Register routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # Validate input
        if not username or not password:
            flash('Username and password are required')
            return redirect(url_for('register'))
            
        if password != confirm_password:
            flash('Passwords do not match')
            return redirect(url_for('register'))
            
        # Check if user already exists
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash('Username already exists')
            return redirect(url_for('register'))
            
        # Generate encryption keys for the user
        private_key, public_key = generate_key_pair()
        
        # Create new user
        new_user = User(
            username=username,
            password_hash=generate_password_hash(password),
            public_key=public_key,
            private_key_encrypted=encrypt_file(private_key.encode(), password.encode())
        )
        
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful! Please log in.')
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if not user or not check_password_hash(user.password_hash, password):
            flash('Invalid username or password')
            return redirect(url_for('login'))
            
        # Store user info in session
        session['user_id'] = user.id
        session['username'] = user.username
        
        flash('Login successful!')
        return redirect(url_for('dashboard'))
        
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out')
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash('Please log in to access the dashboard')
        return redirect(url_for('login'))
        
    user_id = session['user_id']
    
    # Get user's documents (both uploaded and shared)
    uploaded_docs = Document.query.filter_by(owner_id=user_id).all()
    
    # Get blockchain status
    blockchain_info = {
        'chain_length': len(blockchain.chain),
        'last_block_hash': blockchain.chain[-1].hash if blockchain.chain else 'No blocks yet',
        'difficulty': blockchain.difficulty
    }
    
    return render_template('dashboard.html', 
                         uploaded_docs=uploaded_docs, 
                         blockchain_info=blockchain_info)

@app.route('/upload', methods=['GET', 'POST'])
def upload_document():
    if 'user_id' not in session:
        flash('Please log in to upload documents')
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        # Check if file was uploaded
        if 'document' not in request.files:
            flash('No file selected')
            return redirect(request.url)
            
        file = request.files['document']
        
        if file.filename == '':
            flash('No file selected')
            return redirect(request.url)
            
        # Process file upload
        if file:
            filename = secure_filename(file.filename)
            file_data = file.read()
            
            # Get the user's private key (will be needed for encryption)
            user = User.query.get(session['user_id'])
            
            # Generate a document key for encryption
            document_key = os.urandom(32)  # 256 bits for AES-256
            
            # Encrypt the file with the document key
            encrypted_data = encrypt_file(file_data, document_key)
            
            # Store file in mock IPFS
            ipfs_hash = ipfs_mock.add(encrypted_data)
            
            # Create new document record
            new_doc = Document(
                filename=filename,
                ipfs_hash=ipfs_hash,
                document_key=document_key,
                owner_id=session['user_id'],
                upload_date=datetime.utcnow()
            )
            
            db.session.add(new_doc)
            db.session.commit()
            
            # Create blockchain transaction
            transaction = Transaction(
                sender=user.public_key,
                document_id=new_doc.id,
                document_hash=ipfs_hash,
                timestamp=datetime.utcnow()
            )
            
            # Add transaction to pending transactions and mine a new block
            blockchain.add_transaction(transaction)
            new_block = blockchain.mine_block(user.public_key)
            
            # Broadcast new block to peers
            broadcast_new_block(new_block)
            
            flash(f'Document "{filename}" uploaded successfully and added to blockchain')
            return redirect(url_for('dashboard'))
    
    return render_template('upload.html')

@app.route('/document/<int:doc_id>')
def view_document(doc_id):
    if 'user_id' not in session:
        flash('Please log in to view documents')
        return redirect(url_for('login'))
        
    document = Document.query.get_or_404(doc_id)
    user_id = session['user_id']
    
    # Check if user is authorized to view the document
    if document.owner_id != user_id:
        flash('You do not have permission to view this document')
        return redirect(url_for('dashboard'))
    
    # Log access
    log_entry = AccessLog(
        document_id=doc_id,
        user_id=user_id,
        access_time=datetime.utcnow(),
        action='view'
    )
    db.session.add(log_entry)
    db.session.commit()
    
    # Get blockchain transaction for this document
    transaction = None
    for block in blockchain.chain:
        for tx in block.transactions:
            if hasattr(tx, 'document_id') and tx.document_id == doc_id:
                transaction = tx
                break
        if transaction:
            break
    
    return render_template('view_document.html', document=document, transaction=transaction)

@app.route('/document/download/<int:doc_id>')
def download_document(doc_id):
    if 'user_id' not in session:
        flash('Please log in to download documents')
        return redirect(url_for('login'))
        
    document = Document.query.get_or_404(doc_id)
    user_id = session['user_id']
    
    # Check if user is authorized to download the document
    if document.owner_id != user_id:
        flash('You do not have permission to download this document')
        return redirect(url_for('dashboard'))
    
    # Log access
    log_entry = AccessLog(
        document_id=doc_id,
        user_id=user_id,
        access_time=datetime.utcnow(),
        action='download'
    )
    db.session.add(log_entry)
    db.session.commit()
    
    # Retrieve encrypted data from IPFS
    encrypted_data = ipfs_mock.get(document.ipfs_hash)
    
    # Decrypt the data
    decrypted_data = decrypt_file(encrypted_data, document.document_key)
    
    # Send file to client
    return send_file(
        io.BytesIO(decrypted_data),
        download_name=document.filename,
        as_attachment=True
    )

# API endpoints for P2P network
@app.route('/api/chain', methods=['GET'])
def get_chain():
    chain_data = []
    for block in blockchain.chain:
        chain_data.append(block.to_dict())
    return jsonify(chain_data)

@app.route('/api/nodes/register', methods=['POST'])
def register_nodes():
    values = request.get_json()
    
    if not values or 'nodes' not in values:
        return jsonify({'message': 'Error: Please supply a valid list of nodes'}), 400
    
    for node in values['nodes']:
        blockchain.register_node(node)
    
    response = {
        'message': 'New nodes have been added',
        'total_nodes': list(blockchain.nodes)
    }
    return jsonify(response), 201

@app.route('/api/nodes/resolve', methods=['GET'])
def consensus():
    replaced = blockchain.resolve_conflicts()
    
    if replaced:
        response = {
            'message': 'Our chain was replaced',
            'new_chain': [block.to_dict() for block in blockchain.chain]
        }
    else:
        response = {
            'message': 'Our chain is authoritative',
            'chain': [block.to_dict() for block in blockchain.chain]
        }
    
    return jsonify(response), 200

@app.route('/api/transaction/new', methods=['POST'])
def new_transaction():
    values = request.get_json()
    
    required = ['sender', 'document_id', 'document_hash']
    if not all(k in values for k in required):
        return jsonify({'message': 'Missing values'}), 400
    
    transaction = Transaction(
        sender=values['sender'],
        document_id=values['document_id'],
        document_hash=values['document_hash'],
        timestamp=datetime.utcnow()
    )
    
    blockchain.add_transaction(transaction)
    
    response = {'message': f'Transaction will be added to Block {len(blockchain.chain) + 1}'}
    return jsonify(response), 201

@app.route('/api/mine', methods=['GET'])
def mine():
    if 'user_id' not in session:
        return jsonify({'message': 'User not authenticated'}), 401
    
    user = User.query.get(session['user_id'])
    new_block = blockchain.mine_block(user.public_key)
    
    response = {
        'message': 'New Block Forged',
        'index': new_block.index,
        'transactions': [tx.__dict__ for tx in new_block.transactions],
        'proof': new_block.proof,
        'previous_hash': new_block.previous_hash
    }
    return jsonify(response), 200

# Create tables in the database
with app.app_context():
    db.create_all()
    
    # Initialize the blockchain with genesis block if empty
    if len(blockchain.chain) == 0:
        blockchain.create_genesis_block()
