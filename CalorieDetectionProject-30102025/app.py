from flask import Flask, render_template, request, jsonify, send_from_directory, session
from werkzeug.utils import secure_filename
import os
from pathlib import Path
from ultralytics import YOLO
import cv2
import numpy as np
from flask import Flask, request, render_template, jsonify
from cryptography.fernet import Fernet
import json, os

app = Flask(__name__)

# Path for encrypted users file
USERS_FILE = './dbs/users.json.enc'
# Path for encryption key
KEY_FILE = 'secret.key'

app = Flask(__name__)

# Konfigürasyon
UPLOAD_FOLDER = 'uploadsOfApp'
RESULT_FOLDER = 'resultsOfApp'
ALLOWED_EXTENIONS = {'png', 'jpg', 'jpeg'}
MODEL_PATH = "./runs/detect/train/weights/best.pt" 

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['RESULT_FOLDER'] = RESULT_FOLDER

# Klasörleri oluştur
Path(UPLOAD_FOLDER).mkdir(exist_ok=True)
Path(RESULT_FOLDER).mkdir(exist_ok=True)

# YOLO modelini yükle
model = YOLO(MODEL_PATH)

calorie_dict = {
    'pizza': 285,
    'burger': 250,
    'friedpatato': 365,
    'nugget': 300,
    'cola': 150,
    'hotdog': 150,
    'onionring': 200
}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENIONS

def predict_image(image_path):
    img = cv2.imread(image_path)
    results = model(img)
    
    detected_items = []
    total_calories = 0
    
    for r in results:
        boxes = r.boxes
        for box in boxes:
            c = box.cls
            class_name = model.names[int(c)]
            calories = calorie_dict.get(class_name, 0)
            detected_items.append({'name': class_name, 'calories': calories})
            total_calories += calories

            # Bounding box çizimi
            x1, y1, x2, y2 = box.xyxy[0]
            cv2.rectangle(img, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
            label = f'{class_name}: {calories} kcal'
            cv2.putText(img, label, (int(x1), int(y1)-10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

    result_path = os.path.join(app.config['RESULT_FOLDER'], 'result_' + os.path.basename(image_path))
    cv2.imwrite(result_path, img)
    
    return detected_items, total_calories, result_path

@app.route('/detect', methods=['GET', 'POST'])
def upload_file():
    if request.method == 'POST':
        if 'file' not in request.files:
            return jsonify({'error': 'No file part'})
        file = request.files['file']
        print(file)
        if file.filename == '':
            return jsonify({'error': 'No selected file'})
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            detected_items, total_calories, result_path = predict_image(filepath)
            return jsonify({
                'detected_items': detected_items,
                'total_calories': total_calories,
                'result_image': os.path.basename(result_path)
            })
    return render_template('index.html')

@app.route('/results/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['RESULT_FOLDER'], filename)

@app.route('/recalculate', methods=['POST'])
def recalculate_calories():
    data = request.json
    total_calories = 0
    for item in data:
        calories_per_100g = calorie_dict.get(item['name'], 0)
        total_calories += (calories_per_100g * item['grams']) / 100
    return jsonify({'total_calories': round(total_calories, 2)})

@app.route('/')
def index():
    return render_template('login.html')


# -------------------------------
# Helper Functions
# -------------------------------
def load_key():
    """Load or generate encryption key"""
    if not os.path.exists(KEY_FILE):
        key = Fernet.generate_key()
        with open(KEY_FILE, 'wb') as key_file:
            key_file.write(key)
    else:
        with open(KEY_FILE, 'rb') as key_file:
            key = key_file.read()
    return key


def encrypt_data(data):
    """Encrypt JSON data"""
    key = load_key()
    f = Fernet(key)
    return f.encrypt(json.dumps(data).encode())


def decrypt_data():
    """Decrypt and load JSON data"""
    if not os.path.exists(USERS_FILE):
        return []
    key = load_key()
    f = Fernet(key)
    with open(USERS_FILE, 'rb') as file:
        encrypted_data = file.read()
    if not encrypted_data:
        return []
    decrypted = f.decrypt(encrypted_data)
    print(decrypted)
    return json.loads(decrypted.decode())


def save_users(users):
    """Save encrypted user list"""
    encrypted = encrypt_data(users)
    with open(USERS_FILE, 'wb') as file:
        file.write(encrypted)


# -------------------------------
# Registration Route
# -------------------------------
@app.route('/api/registration', methods=['POST'])
def register():
    data = request.get_json()
    print(data)

    # Validate input
    userName = data.get('userName')
    passwordHash = data.get('passwordHash')
    email = data.get('email')

    if not userName or not passwordHash or not email:
        return jsonify({'error': 'Missing username, password, or email'}), 400

    users = decrypt_data()
    print(users)

    # Check if user already exists
    if any(u['userName'] == userName for u in users):
        return jsonify({'error': 'Username already exists'}), 409

    if any(u['email'] == email for u in users):
        return jsonify({'error': 'Email already registered'}), 409


    # Create new user entry
    new_user = {
        "userName": userName,
        "passwordHash": passwordHash,
        "email": email
    }

    # Save new user
    users.append(new_user)
    print(users)
    save_users(users)

    return jsonify({'message': 'User registered successfully', 'userName': userName}), 201


# -------------------------------
# Login Route
# -------------------------------
@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    print(data)

    userName = data.get('userName')
    passwordHash = data.get('passwordHash')

    if not userName or not passwordHash:
        return jsonify({'error': 'Missing username or password'}), 400

    users = decrypt_data()  # your own function
    print(users)

    user = next((u for u in users if u['userName'] == userName), None)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    if user['passwordHash'] != passwordHash:
        return jsonify({'error': 'Invalid password'}), 401

    # Return JSON instead of redirect (fetch() handles redirect client-side)
    return jsonify({
        'message': 'Login successful',
        'redirect': '/detect'
    }), 200


@app.route('/logout', methods=['POST'])
def logout():
    return jsonify({'message': 'Logged out successfully'}), 200



if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
