from flask import Flask, render_template, request, redirect, url_for, flash, session
import os
import csv
import face_recognition
import base64

app = Flask(__name__)
app.secret_key = "supersecretkey"
app.config['UPLOAD_FOLDER'] = 'static/uploads'

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# CSV File Paths
USERS_CSV = 'users.csv'
EXAMS_CSV = 'exams.csv'

# Helper Functions
def save_to_csv(file_path, data):
    """Save data to a CSV file."""
    with open(file_path, mode='a', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(data)

def read_from_csv(file_path):
    """Read data from a CSV file."""
    if not os.path.exists(file_path):
        return []
    with open(file_path, mode='r') as file:
        reader = csv.reader(file)
        return list(reader)
# CSV File Paths
EXAMS_CSV = 'exams.csv'

# Helper Function to Save Exam Details
def save_exam(course_name, exam_date, exam_time, credit_unit, location):
    """Save exam details to the CSV file."""
    with open(EXAMS_CSV, mode='a', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([course_name, exam_date, exam_time, credit_unit, location])

# Helper Function to Read Exam Details
def read_exams():
    """Read all exam details from the CSV file."""
    if not os.path.exists(EXAMS_CSV):
        return []
    with open(EXAMS_CSV, mode='r') as file:
        reader = csv.reader(file)
        return list(reader)

# Admin Route to Add Exam Details
@app.route('/admin/add_exam', methods=['GET', 'POST'])
def add_exam():
    courses = read_courses()
    if request.method == 'POST':
        course_name = request.form['course_name']
        exam_date = request.form['exam_date']
        exam_time = request.form['exam_time']
        credit_unit = request.form['credit_unit']
        location = request.form['location']

        if not course_name or not exam_date or not exam_time or not credit_unit or not location:
            flash("All fields are required!", "danger")
            return redirect(url_for('add_exam'))

        # Save exam details
        save_exam(course_name, exam_date, exam_time, credit_unit, location)
        flash("Exam details added successfully!", "success")
        return redirect(url_for('admin'))

    return render_template('add_exam.html', courses=courses)
def verify_face(image_path, known_image_path):
    """Verify if the face in the uploaded image matches the known image."""
    try:
        # Load images
        unknown_image = face_recognition.load_image_file(image_path)
        known_image = face_recognition.load_image_file(known_image_path)

        # Extract face encodings
        unknown_encodings = face_recognition.face_encodings(unknown_image)
        known_encodings = face_recognition.face_encodings(known_image)

        # Ensure exactly one face is detected in both images
        if len(unknown_encodings) != 1 or len(known_encodings) != 1:
            print("Error: Detected multiple or no faces in one of the images.")
            return False

        unknown_encoding = unknown_encodings[0]
        known_encoding = known_encodings[0]

        # Calculate face distance
        face_distances = face_recognition.face_distance([known_encoding], unknown_encoding)
        face_distance = face_distances[0]  # Get the single distance value
        print(f"Face distance: {face_distance}")

        # Use a stricter threshold (e.g., 0.4 instead of 0.6)
        threshold = 0.4
        if face_distance <= threshold:
            print("Face verification successful.")
            return True
        else:
            print("Face verification failed due to high distance.")
            return False
    except Exception as e:
        print(f"Face verification error: {e}")
        return False

# CSV File Paths
COURSES_CSV = 'courses.csv'

# Helper Function to Save Courses
def save_course(course_name):
    """Save a course to the CSV file."""
    with open(COURSES_CSV, mode='a', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([course_name])

# Helper Function to Read Courses
def read_courses():
    """Read all courses from the CSV file."""
    if not os.path.exists(COURSES_CSV):
        return []
    with open(COURSES_CSV, mode='r') as file:
        reader = csv.reader(file)
        return [row[0] for row in reader]

# Admin Route to Add Courses
@app.route('/admin/add_course', methods=['GET', 'POST'])
def add_course():
    if request.method == 'POST':
        course_name = request.form['course_name']
        if course_name:
            save_course(course_name)
            flash("Course added successfully!", "success")
            return redirect(url_for('admin'))
        else:
            flash("Course name is required!", "danger")

    return render_template('add_course.html')

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    courses = read_courses()

    if request.method == 'POST':
        first_name = request.form.get('firstName')  
        last_name = request.form.get('lastName')
        full_name = f"{first_name} {last_name}".strip()
        email = request.form.get('email')
        password = request.form.get('password')
        photo_data = request.form.get('photoData')   
        selected_course = request.form.get('course')

        # Use full_name instead of name
        if not full_name or not email or not password or not photo_data or not selected_course:
            flash("All fields are required!", "danger")
            return redirect(url_for('register'))

        # Decode and save the captured photo
        photo_data = photo_data.split(",")[1]
        filename = f"{email.replace('@', '_').replace('.', '_')}.jpg"
        photo_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        with open(photo_path, "wb") as f:
            f.write(base64.b64decode(photo_data))

        # Save user data with full_name
        save_to_csv(USERS_CSV, [full_name, email, password, photo_path, selected_course])
        flash("Registration successful!", "success")
        return redirect(url_for('login'))

    return render_template('register.html', courses=courses)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        photo_data = request.form['photoData']

        # Validate credentials
        users = read_from_csv(USERS_CSV)
        user = next((u for u in users if u[1] == email and u[2] == password), None)

        if not user:
            flash("Invalid email or password!", "danger")
            return redirect(url_for('login'))

        # Decode and save the captured photo
        photo_data = photo_data.split(",")[1]  # Remove the "data:image/jpeg;base64," prefix
        uploaded_photo_path = os.path.join(app.config['UPLOAD_FOLDER'], "captured_photo.jpg")
        with open(uploaded_photo_path, "wb") as f:
            f.write(base64.b64decode(photo_data))

        # Verify face
        if not verify_face(uploaded_photo_path, user[3]):
            flash("Face verification failed! Please try again.", "danger")
            return redirect(url_for('login'))

        # Login successful
        session['user'] = user[0]  # Store user's name in session
        flash("Login successful!", "success")
        return redirect(url_for('dashboard'))

    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))

    # Find the user's details, including their selected course
    email = next((u[1] for u in read_from_csv(USERS_CSV) if u[0] == session['user']), None)
    user = next((u for u in read_from_csv(USERS_CSV) if u[1] == email), None)
    selected_course = user[4] if user else "No course selected"

    # Find exams for the selected course
    exams = [exam for exam in read_exams() if exam[0] == selected_course]
    return render_template('dashboard.html', user=session['user'], selected_course=selected_course, exams=exams)

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST':
        exam_name = request.form['exam_name']
        date = request.form['date']
        time = request.form['time']

        save_to_csv(EXAMS_CSV, [exam_name, date, time])
        flash("Exam details added successfully!", "success")

    users = read_from_csv(USERS_CSV)
    exams = read_from_csv(EXAMS_CSV)
    return render_template('admin.html', users=users, exams=exams)

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

