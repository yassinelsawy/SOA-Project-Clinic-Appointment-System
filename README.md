# MediBook-20: Clinic Appointment System

IS434 Service-Oriented Architecture, team project.

MediBook is a booking and billing system for a private clinic. Patients register, browse doctors, pick a free slot, see the price after the loyalty discount and insurance, book, get a confirmation message, and can cancel later.

The system is one **Java JSP web app** (UI + API gateway) and **five Python Flask microservices**. Each service owns its own tables and talks to the others only through REST + JSON.

> **Team number T = 20** (keep T = 20 in one constant in each service's `config.py` and in the JSP app's config)

---

## 1. Team

| # | Name | Student ID | Owns |
|---|------|-----------|------|
| 1 | Mohammed Hany Raafat | 20230581 | Doctor & Schedule Service, database, JSP: index + slots + error page, Postman |
| 2 | Abdelrahman Yasser | 20230220 | Patient Service, JSP: register + login + session + my-appointments |
| 3 | Yassin Elsawy | 20230465 | Billing Service, JSP: book + confirmation |
| 4 | Hatem Hussein Omar | 20231238 | Appointment Service (book, cancel, complete, compensation) |
| 5 | Eyad Tamer | 20230074 | Notification Service, F1 doctor dashboard, F2 reschedule, README + demo |

Team leader: Yassin Elsawy (20230465)

Every member must be able to explain **every** part of the system in the final discussion, not only their own.

---

## 2. Team parameters

| Parameter | Formula | Our value |
|-----------|---------|-----------|
| Clinic name | MediBook-T | **MediBook-20** |
| Booking fee (EGP, never covered by insurance) | 20 + T | **40.00** |
| Loyalty threshold (completed visits) | 3 + (T mod 3) | **5** (20 mod 3 = 2) |
| Loyalty discount | 10% | 10% |

Compute these from one `T` constant in each `config.py` and in the JSP app config. Never hard-code the numbers anywhere else. A submission that uses another team's values gets zero for the affected parts.

Expected Billing results with our values (use them to test):

- Dr. Mona Khaled (600.00), patient on GOLD with 5 completed visits: 600 - 60 = 540; 80% of 540 = 432 (under the 500 cap); 540 - 432 + 40 = **148.00 EGP**
- Dr. Hany Fawzy (350.00), patient on BASIC with 0 visits: no discount; 50% of 350 = 175 (under the 200 cap); 350 - 175 + 40 = **215.00 EGP**

---

## 3. Architecture and ports

| Part | Technology | Port | Owns tables |
|------|-----------|------|-------------|
| Web app (UI + gateway) | Java JSP + Jakarta Servlets, Tomcat 10.x, HttpClient, Gson | 8080 | none |
| Appointment Service | Python / Flask | 5001 | `appointments` |
| Doctor & Schedule Service | Python / Flask | 5002 | `doctors`, `slots` |
| Billing Service | Python / Flask | 5003 | `insurance_plans`, `invoices` |
| Patient Service | Python / Flask | 5004 | `patients` |
| Notification Service | Python / Flask | 5005 | `notification_log` |
| Database | MySQL 8.0, `clinic_system` | 3306 | |

Who calls whom:

- **JSP app** calls Patient, Doctor & Schedule, Billing, Appointment
- **Appointment** calls Patient, Doctor & Schedule, Billing, Notification
- **Billing** calls Doctor & Schedule, Patient
- **Patient** calls Billing (plan check), Appointment (history)
- **Notification** calls Appointment, Patient, Doctor & Schedule, Billing
- **Doctor & Schedule** calls nobody

**Database approach:** we use the official approach: `mysql-connector-python` with hand-written, parameterized SQL.

The Lab 08 tools (SQLAlchemy, Flask-Migrate, Flask-RESTful) are allowed but give no extra marks. If the team decides to switch, it must be **all five services together**, decided before Phase 1 work starts, and we follow the rules in section 3 of the project document (one `version_table` per service, `models.py` with only our own tables, the same error format, the atomic reserve, `models.py` + `migrations/` + `seed.py` as deliverables). Update this line if we switch.

---

## 4. Repository structure

```
README.md
database/
  schema.sql            Member 1
  sample_data.sql       Member 1
services/
  appointment/          app.py  config.py  requirements.txt   Member 4
  doctor/               app.py  config.py  requirements.txt   Member 1
  billing/              app.py  config.py  requirements.txt   Member 3
  patient/              app.py  config.py  requirements.txt   Member 2
  notification/         app.py  config.py  requirements.txt   Member 5
webapp/                 JSP/Servlet project (Tomcat 10.x)   Member 1 creates it
  config.properties (or a constants class)  service URLs + team number
  servlets + JSP pages                       Member 1 sets up the project
postman/
  medibook-20.postman_collection.json    Member 1 merges everyone's requests
```

---

## 5. Responsibilities

### Member 1 (Mohammed Hany Raafat): Doctor & Schedule Service + database + JSP browsing pages

| Phase | Tasks |
|-------|-------|
| 1 | `database/schema.sql` and `database/sample_data.sql` exactly as in section 4 of the spec; the `clinic_user` DB user; help everyone set up MySQL |
| 1 | Doctor & Schedule Service: `GET /api/doctors?specialty=`, `GET /api/doctors/{id}`, `GET /api/doctors/{id}/slots?date=`, `GET /api/slots/{id}`, `PUT /api/slots/{id}/reserve` (one atomic UPDATE + `rowcount`), `PUT /api/slots/{id}/release` |
| 1 | Create the `webapp` JSP/Servlet project (Tomcat 10.x), `config.properties`, and one shared HTTP helper class (HttpClient + Gson + status check + "service temporarily unavailable" on connection refused) that every servlet uses; `index.jsp` + `DoctorServlet` (filter by specialty); `slots.jsp` + `SlotServlet` (grouped by date) |
| 3 | `error.jsp` (friendly message from `errorMessage`) |
| 2, 3 | Collect every member's Postman requests (success + error cases) into `postman/medibook-20.postman_collection.json` |

### Member 2 (Abdelrahman Yasser): Patient Service + account pages

| Phase | Tasks |
|-------|-------|
| 1 | Patient Service: `POST /register` (validation: name, email with `@`, phone 11 digits starting `01`, password 6+ chars; plan checked through Billing; werkzeug hash; `409 EMAIL_EXISTS`), `POST /login` (`401 INVALID_CREDENTIALS`), `GET /api/patients/{id}`, `PUT /api/patients/{id}/visits`. Never return `password_hash` |
| 1 | `register.jsp` + `RegisterServlet` (plan dropdown: none, BASIC, GOLD, STAFF); `login.jsp` + `LoginServlet` (store `patient_id` in `HttpSession`); `AuthFilter` that redirects to `login.jsp` when there is no session; logout |
| 1 | Register the 3 test patients through the API (no insurance, BASIC, GOLD) |
| 3 | `GET /api/patients/{id}/appointments` (profile + list from the Appointment Service, 503 if down) |
| 3 | `my-appointments.jsp` + `MyAppointmentsServlet` + `CancelServlet` (Cancel button on CONFIRMED rows) |

### Member 3 (Yassin Elsawy): Billing Service + booking pages

| Phase | Tasks |
|-------|-------|
| 1 | `GET /api/billing/plans/{plan_code}` (Member 2 depends on it, so finish it first) |
| 2 | `POST /api/billing/quote` and `POST /api/billing/invoices` with the 6-step calculation using `Decimal`, rounded to 2 decimals; `409` if the appointment already has an invoice; `GET /api/billing/invoices/{appointment_id}`; `PUT .../cancel` |
| 2 | Test with our values: the expected totals are 148.00 and 215.00 EGP (section 2 of this README) |
| 2 | `book.jsp` + `QuoteServlet` (price breakdown + reason field); `confirmation.jsp` + `BookServlet` (appointment no., doctor, room, date, time, total as `135.00 EGP`, notification status) |

### Member 4 (Hatem Hussein Omar): Appointment Service

| Phase | Tasks |
|-------|-------|
| 2 | `POST /api/appointments/book`, steps 1 to 8 of section 6.1 exactly |
| 2 | `GET /api/appointments/{id}`, `GET /api/appointments?patient_id=` (newest first, 400 if missing) |
| 3 | `PUT .../cancel` (6.2) and `PUT .../complete` (6.3) |
| 3 | Compensation: if Billing fails, release the slot, set the appointment to CANCELLED, return 503. If Notification fails, still succeed with `"notification": "FAILED"` |
| 3 | `GET /api/appointments?doctor_id=&date=` for F1 (date comes from the Doctor & Schedule Service) |
| 3 | Lead the "stop one service" test: every service still answers with a clean 503 |

### Member 5 (Eyad Tamer): Notification Service + F1 + F2 + README

| Phase | Tasks |
|-------|-------|
| 2 | `POST /api/notifications/send`: calls Appointment, Patient, Doctor & Schedule (doctor + slot), Billing (CONFIRMED only); prints EMAIL + SMS with `MediBook-20`; inserts 2 rows. `GET /api/notifications?patient_id=` |
| 3 | F1: `doctor.jsp` + `DoctorDashboardServlet` (pick doctor + date, list with patient names, "Mark completed") |
| 3 | F2 (optional, up to +5 bonus marks): `PUT /api/appointments/{id}/reschedule` in the Appointment Service (coordinate with Member 4) + Reschedule button on `my-appointments.jsp` (coordinate with Member 2) |
| 3 | Final README (how to run, screenshots), the demo laptop with all 5 services, Tomcat and MySQL running |

### Everyone

- In your own service: `config.py` (T, DB settings, service URLs), `GET /health`, the one error format `{"error": {"code", "message"}}`, `timeout=3` on every call to another service and 503 when it is down
- Parameterized SQL only, `conn.commit()` after every INSERT/UPDATE
- Money as numbers with 2 decimals, dates `YYYY-MM-DD`, times `HH:MM`
- Convert `Decimal` with `float()`, `TIME` (timedelta) with `(datetime.min + t).strftime('%H:%M')`, `DATE` with `.isoformat()`
- Add your Postman requests (one per endpoint, including error cases) and send them to Member 1
- Commit your own work from your own GitHub account

---

## 6. Timeline

| Phase | Work period | Deadline (11:59 PM) | Main load |
|-------|------------|---------------------|-----------|
| 1. Foundations | 22 Nov to 6 Dec | **Sun 2026-12-06** | Members 1, 2 (Members 3, 4, 5 start Phase 2 code now) |
| 2. Booking | 7 to 14 Dec | **Mon 2026-12-14** | Members 3, 4, 5 |
| 3. Full system | 15 to 18 Dec | **Fri 2026-12-18** (final) | Members 4, 5, 2 |
| Discussion | 19 to 24 Dec | our slot | everyone |

Late phases are not accepted. Each phase: submit the GitHub link + `medibook-20-phaseN.zip` (for example `medibook-20-phase1.zip`) on Google Classroom.

---

## 7. How to run

### Database

```sql
-- run database/schema.sql, then database/sample_data.sql, then:
CREATE USER 'clinic_user'@'localhost' IDENTIFIED BY 'choose_a_password';
GRANT SELECT, INSERT, UPDATE ON clinic_system.* TO 'clinic_user'@'localhost';
FLUSH PRIVILEGES;
```

Set the password for the services (Windows PowerShell):

```powershell
setx CLINIC_DB_PASSWORD "choose_a_password"
```

### Flask services (one terminal each)

```bash
cd services/doctor
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
python app.py
```

Repeat for `patient`, `billing`, `appointment`, `notification`. Check each with `GET http://localhost:<port>/health`.

### Web app

Open `webapp/` in NetBeans, IntelliJ or Eclipse, add Tomcat 10.x as the server, run, and open the app on port 8080.

---

## 8. Git workflow and branching rules

### Rule 1: all work happens in branches

- **Nobody pushes directly to `master`.** `master` always holds working code that we can submit.
- Every task gets its own branch, created from the latest `master`.
- When the task is done, push the branch and open a **Pull Request (PR) to `master`**.
- The team leader (Yassin) reviews and merges the PR. Merge only when your service starts and its endpoints work in Postman.
- After the merge, delete the branch (GitHub shows a "Delete branch" button).

### Rule 2: branch naming

Format:

```
<type>/<area>-<short-description>
```

- **All lowercase**, words separated by **hyphens** (`-`), no spaces, no underscores, no names of people.
- Keep the description short: 2 to 4 words.

**`<type>`** (what kind of work):

| Type | Use it for |
|------|-----------|
| `feature` | new endpoint, page or functionality |
| `fix` | fixing a bug |
| `test` | Postman requests and test data |
| `docs` | README and documentation |
| `setup` | project setup, config files, database scripts |

**`<area>`** (which part of the system):

| Area | Owner |
|------|-------|
| `doctor` | Member 1 |
| `database` | Member 1 |
| `postman` | Member 1 |
| `patient` | Member 2 |
| `billing` | Member 3 |
| `appointment` | Member 4 |
| `notification` | Member 5 |
| `webapp` | the owner of the page (see section 5) |

**Examples:**

| Good | Bad (why) |
|------|-----------|
| `setup/database-schema` | `Database` (no type, capital letter) |
| `feature/doctor-reserve-slot` | `feature/doctor_reserve_slot` (underscores) |
| `feature/patient-register` | `yassin-branch` (person name, no task) |
| `feature/billing-quote` | `feature/billing` (no description) |
| `feature/appointment-book` | `feature/appointment-book-cancel-complete-and-compensation` (too long, split it) |
| `feature/webapp-login-page` | `new stuff` (spaces, unclear) |
| `fix/billing-insurance-cap` | `fix` (no area, no description) |
| `feature/notification-send` | `master2` (copy of master) |
| `docs/readme-run-steps` | |

### Rule 3: commit messages

Format: `<Area>: <what you did>`, in the present tense.

```
Billing: add quote endpoint
Patient: validate phone number on register
Webapp: show price breakdown on book page
Fix Doctor: return 409 when slot already booked
```

Commit small and often. Every member commits from **their own GitHub account** (the commit history shows who built what).

### Daily steps

```bash
# 1. Clone once
git clone https://github.com/yassinelsawy/SOA-Project-Clinic-Appointment-System.git

# 2. Before starting a task: get the latest master
git checkout master
git pull origin master

# 3. Create your task branch
git checkout -b feature/billing-quote

# 4. Work, then commit
git add .
git commit -m "Billing: add quote endpoint"

# 5. Push the branch and open a Pull Request on GitHub
git push -u origin feature/billing-quote

# 6. If master changed while you worked, update your branch
git checkout master
git pull origin master
git checkout feature/billing-quote
git merge master
```

### Other rules

- Only change files you own. If you need a change in someone else's service or page, ask them or open an issue.
- Never commit passwords, `venv/`, `target/` or IDE files (see `.gitignore`).
- Before each phase deadline, everything for that phase must be merged into `master` at least **one day early**, so we can test the full system and make the zip from `master`.
