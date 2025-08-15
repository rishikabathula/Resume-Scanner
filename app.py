from flask import Flask, render_template, request, redirect, url_for, send_file, make_response
from flask_mysqldb import MySQL
from io import BytesIO
import pdfkit

app = Flask(__name__)

app.config['MYSQL_HOST'] = 'LAPTOP-2SJEHF6B'
app.config['MYSQL_USER'] = 'project'
app.config['MYSQL_PASSWORD'] = 'rishika5'
app.config['MYSQL_DB'] = 'resume_scanner'

mysql = MySQL(app)

path_wkhtmltopdf = r'C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe'
config = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf)

@app.route('/')
def index():
    return render_template('resumeform.html', success=None)

@app.route('/submit', methods=['POST'])
def submit():
    # Extract form data
    name = request.form['name']
    phone = request.form['phone']
    email = request.form['email']
    address = request.form['address']
    objective = request.form['objective']
    institutions = request.form['institutions']
    year = request.form['year']
    cgpa = request.form['cgpa']
    softskills = request.form['softskills'].split(',')
    languages = request.form['languages'].split(',')
    experience = request.form['experience']
    achievements = request.form['achievements']

    try:
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO resumes (name, phone, email, address, objective, institutions, year, cgpa, experience, achievements) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)", (name, phone, email, address, objective, institutions, year, cgpa, experience, achievements))
        resume_id = cur.lastrowid

        for skill in softskills:
            cur.execute("INSERT INTO softskills (resume_id, skill) VALUES (%s, %s)", (resume_id, skill.strip()))

        for language in languages:
            cur.execute("INSERT INTO languages (resume_id, language) VALUES (%s, %s)", (resume_id, language.strip()))

        mysql.connection.commit()
        cur.close()
        success = True
    except Exception as e:
        success = False
        print(e)

    return render_template('resumeform.html', success=success, resume_id=resume_id if success else None)

@app.route('/download_resume/<int:resume_id>')
def download_resume(resume_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM resumes WHERE id = %s", (resume_id,))
    resume = cur.fetchone()

    cur.execute("SELECT skill FROM softskills WHERE resume_id = %s", (resume_id,))
    softskills = cur.fetchall()

    cur.execute("SELECT language FROM languages WHERE resume_id = %s", (resume_id,))
    languages = cur.fetchall()

    cur.close()

    rendered = render_template('resumetemplate.html', resume=resume, softskills=softskills, languages=languages)
    pdf = pdfkit.from_string(rendered, False, configuration=config)

    response = make_response(pdf)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = 'attachment; filename=resume.pdf'

    return response

@app.route('/filter', methods=['GET', 'POST'])
def filter_candidates():
    if request.method == 'POST':
        languages = request.form.get('languages', '').split(',')
        min_cgpa = request.form.get('min_cgpa')

        query = "SELECT r.name, r.phone, r.email, r.address, r.objective, r.institutions, r.year, r.cgpa, r.experience, r.achievements FROM resumes r"
        joins = []
        conditions = []
        params = []

        if languages:
            joins.append("INNER JOIN languages l ON r.id = l.resume_id")
            conditions.append("l.language IN (" + ",".join(["%s"] * len(languages)) + ")")
            params.extend(languages)

        if min_cgpa:
            conditions.append("r.cgpa >= %s")
            params.append(min_cgpa)

        if joins:
            query += " " + " ".join(joins)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " GROUP BY r.id"

        print("Generated SQL Query:", query)

        cur = mysql.connection.cursor()
        cur.execute(query, params)
        results = cur.fetchall()
        cur.close()

        print("Fetched Results:", results)

        return render_template('filterresults.html', candidates=results)

    return render_template('filterform.html')


if __name__ == '__main__':
    app.run(debug=True)