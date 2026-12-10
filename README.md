# GigGuard

**An Intelligent Freelance Deal Risk and Protection Platform**

GigGuard helps freelancers check a job offer before they accept it. It scores the offer, explains every warning sign in plain language and gives a checklist of what to confirm first.

University project (BSCS, Web Technologies). Built with Flask and MySQL.

## Pages

Home, Features, How it works, Why GigGuard, About, Blog (6 articles), FAQ, Contact (messages go to the admin), Privacy, Terms, plus the signed-in tools: Analyze a deal, My reports, Evidence vault, Report a pattern and the Admin area (risk rules, reported patterns, messages).

## Features

- Free quick check on the home page (no account needed, nothing is saved)
- Register, login and logout (passwords are stored as hashes, never as plain text)
- Offer and payment analysis with two scores: **Offer risk** and **Deal readiness**
- Offer intelligence: finds the known scam pattern type, pulls out amounts, payment methods, contact channels, links and emails, and writes a one-line summary. It is rule-based, so every result can be explained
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
├── app.py                Flask routes: public pages, login, analysis tools, reports, vault, admin
├── engine.py             Risk engine: rules from MySQL, plus contract, scope creep,
│                         payment exposure and client checks
├── blog_posts.py         Blog articles
├── config.example.py     Example database settings (copy to config.py)
├── requirements.txt
├── .gitignore
├── database/
│   ├── schema.sql        MySQL tables and starter risk rules
│   └── add_contact_messages.sql   Extra table for the contact form (already inside schema.sql)
├── templates/            HTML pages (public pages extend _marketing.html, signed-in pages extend _app.html)
└── static/
    ├── css/              style.css (shared), home.css (landing), marketing.css (public pages),
    │                     login.css (sign in), app.css (sidebar and dashboard)
    └── js/app.js         Results panel, checklist ticks, quick check, menus
```

## Security notes

- Passwords are hashed with Werkzeug and never stored in plain text.
- Users can only open their own reports, checklists and evidence files.
- Uploads are limited to PDF, PNG, JPG, DOCX and TXT (10 MB) and saved under random names.
- `config.py` (database password) and the `uploads/` folder are listed in `.gitignore` and are not uploaded to GitHub.
