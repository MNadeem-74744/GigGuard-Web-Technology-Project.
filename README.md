# GigGuard

**An Intelligent Freelance Deal Risk and Protection Platform**

GigGuard helps freelancers check a job offer before they accept it. It scores the offer, explains every warning sign in plain language and gives a checklist of what to confirm first.

University project (BSCS, Web Technologies). Built with Flask and MySQL.

## Features

- Free quick check on the home page (no account needed, nothing is saved)
- Register, login and logout (passwords are stored as hashes, never as plain text)
- Offer and payment analysis with two scores: **Offer risk** and **Deal readiness**
- Explainable results: each warning sign comes with a reason, plus what looks reassuring, what could not be checked, and a safe-deal checklist
- Risk rules stored in MySQL and managed by an admin (add, edit, turn on/off, delete)
- Users can report suspicious patterns; the admin approves or rejects them and can turn an approved report into a new risk rule
- Saved reports and a risk-history dashboard with charts; each report has its own page with the scores, warning signs, linked evidence and the original offer
- Personalized safe-deal checklist for every deal: tick items (saved in MySQL), add your own items
- Evidence vault to upload and keep contracts, chat screenshots and invoices for each deal
- Contract check, scope creep detector, payment exposure calculator and client check (all calculated in Python; contract and client checks are saved to the dashboard)

GigGuard gives guidance only. It cannot guarantee that a job is safe.

## Tech

Python, Flask, MySQL (PyMySQL), HTML, CSS, JavaScript, Chart.js.

## Run it on your computer

1. Install Python and MySQL.
2. Create the database: run `database/schema.sql` in MySQL Workbench.
3. Copy `config.example.py` to `config.py` and enter your MySQL user and password.
4. Install the libraries:
   ```
   pip install -r requirements.txt
   ```
5. Start the app:
   ```
   python app.py
   ```
6. Open http://127.0.0.1:5000

To make an admin, register an account and then run:
```sql
UPDATE users SET role = 'admin' WHERE email = 'your-email@example.com';
```

## Folder structure

```
GigGuard/
├── app.py              Flask routes (login, analysis, dashboard, admin, vault)
├── engine.py           Risk engine that scores an offer using the rules in MySQL
├── config.example.py   Example database settings
├── requirements.txt
├── database/schema.sql MySQL tables and starter rules
├── templates/          HTML pages
└── static/             CSS and JavaScript
```
