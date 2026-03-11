from flask import Flask, render_template, request, redirect, session
from flask import send_from_directory
import pymysql
import os

UPLOAD_FOLDER = "uploads"
os.makedirs("uploads/photos", exist_ok=True)
os.makedirs("uploads/marksheets", exist_ok=True)

db = pymysql.connect(
    host="localhost",
    user="root",
    password="root123",
    database="admission_portal_db"
)

cursor = db.cursor()


app = Flask(__name__)
app.secret_key = "admission_portal_secret_key"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


@app.route("/")
def home():
    return render_template("index.html")

@app.route("/register", methods=["GET","POST"])
def register():

    if request.method == "POST":

        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        phone = request.form['phone']

        sql = """
        INSERT INTO students(full_name,email,password,phone)
        VALUES(%s,%s,%s,%s)
        """

        values = (name,email,password,phone)

        cursor.execute(sql,values)

        db.commit()

        return redirect("/login")

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        query = "SELECT * FROM students WHERE email=%s AND password=%s"
        cursor.execute(query, (email, password))

        user = cursor.fetchone()

        if user:
            session["student_id"] = user[0]
            return redirect("/dashboard")
        else:
            return "Invalid Email or Password"

    return render_template("login.html")

@app.route("/dashboard")
def dashboard():

    if "student_id" not in session:
        return redirect("/login")

    student_id = session["student_id"]

    # Check if student already applied
    cursor.execute(
        "SELECT status FROM applications WHERE student_id=%s",
        (student_id,)
    )

    application = cursor.fetchone()

    # If already applied
    if application:
        status = application[0]
        return render_template("dashboard.html",
                               applied=True,
                               status=status)

    # Otherwise load courses for application
    cursor.execute("SELECT id, course_name FROM courses")
    courses = cursor.fetchall()

    return render_template("dashboard.html",
                           applied=False,
                           courses=courses)

@app.route("/apply", methods=["POST"])
def apply():

    if "student_id" not in session:
        return redirect("/login")

    student_id = session["student_id"]

    # Check if already applied
    cursor.execute(
        "SELECT id FROM applications WHERE student_id=%s",
        (student_id,)
    )

    if cursor.fetchone():
        return "You have already applied."

    course_id = request.form["course"]

    photo = request.files["photo"]
    marksheet = request.files["marksheet"]

    photo_path = "uploads/photos/" + photo.filename
    marksheet_path = "uploads/marksheets/" + marksheet.filename

    photo.save(photo_path)
    marksheet.save(marksheet_path)

    cursor.execute("""
    INSERT INTO applications(student_id,course_id,photo,marksheet)
    VALUES(%s,%s,%s,%s)
    """,(student_id,course_id,photo_path,marksheet_path))

    db.commit()

    return "Application Submitted Successfully"

@app.route("/admin_login", methods=["GET","POST"])
def admin_login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        query = "SELECT * FROM admin WHERE username=%s AND password=%s"

        cursor.execute(query,(username,password))

        admin = cursor.fetchone()

        if admin:
            session["admin_id"] = admin[0]
            return redirect("/admin-dashboard")

        else:
            return "Invalid Admin Login"

    return render_template("admin_login.html")

@app.route("/admin-dashboard")
def admin_dashboard():

    if "admin_id" not in session:
        return redirect("/admin_login")

    query = """
    SELECT
    applications.id,
    students.full_name,
    courses.course_name,
    applications.status,
    applications.photo,
    applications.marksheet
    FROM applications
    JOIN students ON applications.student_id = students.id
    JOIN courses ON applications.course_id = courses.id
    """

    cursor.execute(query)

    applications = cursor.fetchall()

    return render_template("admin_dashboard.html", applications=applications)
@app.route("/update-status/<id>/<status>")
def update_status(id,status):

    if "admin_id" not in session:
        return redirect("/admin_login")

    cursor.execute(
        "UPDATE applications SET status=%s WHERE id=%s",
        (status,id)
    )

    db.commit()

    return redirect("/admin-dashboard")

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory('uploads', filename)

if __name__ == "__main__":
    app.run(debug=True)
