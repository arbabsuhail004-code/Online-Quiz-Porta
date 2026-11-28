ONLINE QUIZ PORTAL - FLASK PROJECT

Features:
- Student and teacher login
- Blocks a user after 3 incorrect password attempts
- Login session and logout
- Quiz list with Attempted status
- One attempt per quiz per student
- Requires every question to be answered before submission
- Scoring: correct +4, wrong -1
- Grade: A >= 80%, B >= 60%, C >= 40%, otherwise Fail
- Student dashboard and teacher dashboard
- SQLite database

REQUIREMENTS
Python 3.10 or newer
Flask

RUN IN VS CODE
1. Extract this ZIP file.
2. Open the OnlineQuizPortal folder in VS Code.
3. Open Terminal in that folder.
4. Install Flask:
   pip install flask
5. Run:
   python app.py
6. Open this address in your browser:
   http://127.0.0.1:5000

DEMO LOGIN
Student:
Username: arbab
Password: 12345

Teacher:
Username: teacher
Password: teacher123

NOTE
Demo passwords are for classroom demonstration. Change the secret key and demo credentials before real deployment.
The database is created automatically when app.py starts.
