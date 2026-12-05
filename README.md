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

## 7. Tasks by phase

Each phase builds on the one before. A task is **done** only when it works in Postman, including its error cases, and is merged into `master`.

### Phase 1: Foundations (due Sun 2026-12-06, 20 marks)

| # | Task | Owner | Marks |
|---|------|-------|-------|
| 1.1 | `database/schema.sql` + `database/sample_data.sql` (5 doctors, 20 slots, 3 plans) and the `clinic_user` DB user | Mohammed | 3 |
| 1.2 | Doctor & Schedule Service: `GET /api/doctors?specialty=`, `GET /api/doctors/{id}`, `GET /api/doctors/{id}/slots?date=`, `GET /api/slots/{id}`, `PUT /api/slots/{id}/reserve` (atomic), `PUT /api/slots/{id}/release` | Mohammed | 6 |
| 1.3 | Patient Service: `POST /register` (validation, hashed password, plan check through Billing), `POST /login`, `GET /api/patients/{id}`, `PUT /api/patients/{id}/visits` | Abdelrahman | 6 |
| 1.4 | 3 test patients registered through the API: no insurance, BASIC, GOLD | Abdelrahman | (in 1.3) |
| 1.5 | Billing `GET /api/billing/plans/{plan_code}` (Abdelrahman's `register` depends on it) | Yassin | |
| 1.6 | `GET /health` + the one error format in **every** service (Appointment and Notification: `/health` only for now) | Each service owner | 2 |
| 1.7 | JSP project setup + shared HTTP helper class; `index.jsp` + `DoctorServlet`; `slots.jsp` + `SlotServlet` | Mohammed | 3 (shared) |
| 1.8 | `register.jsp` + `RegisterServlet`; `login.jsp` + `LoginServlet`; session check (`AuthFilter`) | Abdelrahman | (in 1.7) |
| 1.9 | Postman requests for every Phase 1 endpoint, error cases included | Each owner, merged by Mohammed | |
| 1.10 | README up to date; submit GitHub link + `medibook-20-phase1.zip` | Yassin | |

**Done when:** every Phase 1 endpoint answers correctly in Postman (with its errors), and in the browser a patient can **register, log in, browse doctors and see free slots**.

### Phase 2: Booking (due Mon 2026-12-14, 40 marks)

| # | Task | Owner | Marks |
|---|------|-------|-------|
| 2.1 | Billing: `POST /quote`, `POST /invoices` (409 on duplicate), `GET /invoices/{appointment_id}`, `PUT /invoices/{appointment_id}/cancel`; totals checked against 148.00 and 215.00 | Yassin | 11 |
| 2.2 | Appointment: `POST /api/appointments/book` (steps 1 to 8 of section 6.1 of the spec) | Hatem | 12 |
| 2.3 | Appointment: `GET /api/appointments/{id}`, `GET /api/appointments?patient_id=` (newest first, 400 if missing) | Hatem | (in 2.2) |
| 2.4 | Notification: `POST /api/notifications/send` (calls Appointment, Patient, Doctor twice, Billing for CONFIRMED), console EMAIL + SMS with `MediBook-20`, 2 log rows; `GET /api/notifications?patient_id=` | Eyad | 9 |
| 2.5 | `book.jsp` + `QuoteServlet` (price breakdown + reason field) | Yassin | 5 |
| 2.6 | `confirmation.jsp` + `BookServlet` (appointment no., doctor, room, date, time, total as `148.00 EGP`, notification status) | Yassin | (in 2.5) |
| 2.7 | Postman collection `postman/medibook-20.postman_collection.json`: one request per endpoint, error cases included | Mohammed (everyone sends theirs) | 3 |
| 2.8 | Submit GitHub link + `medibook-20-phase2.zip` | Yassin | |

**Done when:** a logged-in patient books a slot **from the browser** and sees the correct price; the invoice and the 2 `notification_log` rows exist in MySQL; the EMAIL and SMS appear in the Notification console.

### Phase 3: Full system (due Fri 2026-12-18, final, 20 marks)

| # | Task | Owner | Marks |
|---|------|-------|-------|
| 3.1 | Appointment: `PUT /{id}/cancel` (section 6.2) and `PUT /{id}/complete` (section 6.3) | Hatem | 4 |
| 3.2 | Compensation in `book` (Billing fails: release slot, cancel appointment, 503; Notification fails: `"notification": "FAILED"`) and clean 503s in every service when another one is down | Hatem leads, every owner checks their service | 5 |
| 3.3 | Patient: `GET /api/patients/{id}/appointments` (profile + list from Appointment, 503 if down) | Abdelrahman | (in 3.4) |
| 3.4 | `my-appointments.jsp` + `MyAppointmentsServlet` + `CancelServlet` | Abdelrahman | 4 |
| 3.5 | `error.jsp` (friendly message from the service's `error.message`) | Mohammed | (in 3.4) |
| 3.6 | F1: `GET /api/appointments?doctor_id=&date=` | Hatem | 4 |
| 3.7 | F1: `doctor.jsp` + `DoctorDashboardServlet` with "Mark completed" | Eyad | (in 3.6) |
| 3.8 | F2 (optional, up to +5 bonus): `PUT /api/appointments/{id}/reschedule` + Reschedule button | Eyad (with Hatem and Abdelrahman) | +5 |
| 3.9 | Final README (how to run, approach, screenshots) + demo laptop ready | Eyad, checked by Yassin | 3 |
| 3.10 | Submit GitHub link + `medibook-20-phase3.zip` | Yassin | |

**Done when:** the whole system works end to end, including the doctor dashboard; **stop any one service and the rest still answer with clean 503 errors**; a cancelled slot can be booked again.

### Discussion (19 to 24 Dec, 20 marks)

Live demo on one laptop with all 5 services, Tomcat and MySQL running before our slot. Every member is examined individually and must be able to explain **any** part of the system, not only their own.

---

## 8. How to run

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

## 9. Git workflow and branching rules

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
