# MediBook-20: Clinic Appointment System

IS434 Service-Oriented Architecture, team project.

MediBook-20 is a booking and billing system for a private clinic. Patients register, log in, browse doctors, pick an available time slot, preview the price breakdown after loyalty discount and insurance coverage, book, receive simulated EMAIL and SMS notifications, view or cancel/reschedule appointments, and doctors can view daily schedules and mark visits completed.

The system is built as one **Java JSP/Jakarta Servlet web app** (UI + API gateway) and **five Python Flask microservices**. Each service owns only its own database tables and communicates with other services strictly via **REST + JSON** (`timeout=3`, unified JSON errors `{"error": {"code", "message"}}`).

> **Team number T = 20** (stored in one `T = 20` constant in `appointment`, `billing`, and `notification` `config.py` files and as `team.number=20` in `webapp/src/main/resources/config.properties`).

---

## 1. Team

| # | Name | Student ID | Owns |
|---|------|-----------|------|
| 1 | Mohammed Hany Raafat | 20230581 | Doctor & Schedule Service, database, JSP: index + slots + error page, Postman |
| 2 | Abdelrahman Yasser | 20230220 | Patient Service, JSP: register + login + session + my-appointments + reschedule UI |
| 3 | Yassin Elsawy | 20230465 | Billing Service, JSP: book + confirmation, README + submissions (Phases 1, 2, 3) |
| 4 | Hatem Hussein Omar | 20231238 | Appointment Service (book, cancel, complete, compensation, F1 endpoint) |
| 5 | Eyad Tamer | 20230074 | Notification Service, F1 doctor dashboard page, F2 reschedule endpoint, final README + demo |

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

All derived values are computed at runtime from one `T` constant in `appointment`, `billing`, and `notification` `config.py` files and in `AppConfig.java` (`team.number=20` in `config.properties`).

Expected Billing results with our values:

- Dr. Mona Khaled (`600.00`), patient on `GOLD` with `5` completed visits: `600 - 60 = 540`; `80%` of `540 = 432` (under the `500` cap); `540 - 432 + 40 =` **`148.00 EGP`**
- Dr. Hany Fawzy (`350.00`), patient on `BASIC` with `0` visits: no discount; `50%` of `350 = 175` (under the `200` cap); `350 - 175 + 40 =` **`215.00 EGP`**

---

## 3. Architecture, ports, and database approach

| Part | Technology | Port | Owns tables |
|------|-----------|------|-------------|
| Web app (UI + gateway) | Java 17, JSP + Jakarta Servlets, Tomcat 10.1, `HttpClient`, Gson | `8080` | none |
| Appointment Service | Python / Flask | `5001` | `appointments` |
| Doctor & Schedule Service | Python / Flask | `5002` | `doctors`, `slots` |
| Billing Service | Python / Flask | `5003` | `insurance_plans`, `invoices` |
| Patient Service | Python / Flask | `5004` | `patients` |
| Notification Service | Python / Flask | `5005` | `notification_log` |
| Database | MySQL 8.0 / MariaDB, `clinic_system` | `3306` | — |

### Service call graph

- **JSP Web App (`8080`)** calls Patient, Doctor & Schedule, Billing, Appointment
- **Appointment (`5001`)** calls Patient, Doctor & Schedule, Billing, Notification
- **Billing (`5003`)** calls Doctor & Schedule, Patient
- **Patient (`5004`)** calls Billing (plan validation), Appointment (appointment history)
- **Notification (`5005`)** calls Appointment, Patient, Doctor & Schedule, Billing
- **Doctor & Schedule (`5002`)** calls nobody

### Database approach and reliability choices

- **Official SQL approach:** Every microservice uses `mysql-connector-python` with hand-written, parameterized SQL (`%s`) and explicit `conn.commit()` / `conn.rollback()`.
- **Strict data ownership:** Cross-service foreign keys were intentionally omitted in `database/schema.sql` (only `slots -> doctors` inside Doctor & Schedule remains). Each service reads/writes only its own tables and fetches external data over REST.
- **Atomic concurrency control:** Slot reservation (`UPDATE slots SET status = 'BOOKED' WHERE slot_id = %s AND status = 'AVAILABLE'`) and appointment state transitions (`UPDATE appointments SET status = %s WHERE appointment_id = %s AND status = %s`) rely on `cursor.rowcount` to prevent double-booking or duplicate cancellations.
- **Compensation & 503 resilience:** Failed downstream steps in `book`, `cancel`, `complete`, and `reschedule` roll back prior slot/appointment/invoice changes; notification delivery is best-effort (`"notification": "SENT"` or `"FAILED"`). Downstream calls use `127.0.0.1` with `timeout=3` (avoiding the ~2-second Windows IPv6 `localhost` lookup delay) and return clean `503 SERVICE_UNAVAILABLE` JSON errors if any dependency or database is down.

---

## 4. API endpoints and web pages

### Microservice endpoints

| Service | Port | Endpoints |
|---------|------|-----------|
| **Appointment** | `5001` | `GET /health`, `POST /api/appointments/book`, `GET /api/appointments/{id}`, `GET /api/appointments?patient_id=`, `GET /api/appointments?doctor_id=&date=` (F1), `PUT /api/appointments/{id}/cancel`, `PUT /api/appointments/{id}/complete`, `PUT /api/appointments/{id}/reschedule` (F2) |
| **Doctor & Schedule** | `5002` | `GET /health`, `GET /api/doctors?specialty=`, `GET /api/doctors/{id}`, `GET /api/doctors/{id}/slots?date=`, `GET /api/slots/{id}`, `PUT /api/slots/{id}/reserve`, `PUT /api/slots/{id}/release` |
| **Billing** | `5003` | `GET /health`, `GET /api/billing/plans/{plan_code}`, `POST /api/billing/quote`, `POST /api/billing/invoices`, `GET /api/billing/invoices/{appointment_id}`, `PUT /api/billing/invoices/{appointment_id}/cancel` |
| **Patient** | `5004` | `GET /health`, `POST /api/patients/register`, `POST /api/patients/login`, `GET /api/patients/{id}`, `PUT /api/patients/{id}/visits`, `GET /api/patients/{id}/appointments` |
| **Notification** | `5005` | `GET /health`, `POST /api/notifications/send`, `GET /api/notifications?patient_id=` |

### Web application pages (`http://127.0.0.1:8080/medibook`)

| Page | Servlet / Route | Purpose |
|------|-----------------|---------|
| `register.jsp` | `RegisterServlet` (`/register`) | Register patient with insurance plan dropdown (`none`, `BASIC`, `GOLD`, `STAFF`) |
| `login.jsp` | `LoginServlet` (`/login`), `LogoutServlet` (`/logout`) | Authenticate patient and store `patient_id` in `HttpSession` (`AuthFilter` protects all non-auth routes) |
| `index.jsp` | `DoctorServlet` (`/doctors`) | Browse doctors, filter by specialty, navigate to My Appointments or Log out |
| `slots.jsp` | `SlotServlet` (`/slots`) | View doctor slots grouped by date (`Book` link shown for `AVAILABLE` slots) |
| `book.jsp` | `QuoteServlet` (`/quote`) | Preview 6-step price breakdown (`fee`, loyalty discount, insurance, `40.00 EGP` booking fee, total) and enter reason |
| `confirmation.jsp` | `BookServlet` (`/book`), `ConfirmationServlet` (`/confirmation`) | Confirm booking via Post/Redirect/Get and display appointment details, total, and notification status |
| `my-appointments.jsp` | `MyAppointmentsServlet` (`/my-appointments`), `CancelServlet` (`/cancel`) | View appointment history with Cancel and Reschedule (F2) actions on `CONFIRMED` appointments |
| `reschedule.jsp` | `RescheduleServlet` (`/reschedule`) | Pick a new available slot of the same doctor for a `CONFIRMED` appointment (F2) |
| `doctor.jsp` | `DoctorDashboardServlet` (`/doctor`) | F1 Doctor Dashboard: pick doctor + date, view day's appointments with patient names, click **Mark completed** |
| `error.jsp` | Forwarded by all servlets | Friendly error view showing service `error.message` or unavailable message (no stack traces) |

---

## 5. Repository structure

```text
README.md
database/
  schema.sql                          Database schema (7 tables, clinic_system)
  sample_data.sql                     5 doctors, 20 slots, 3 insurance plans
docs/
  screenshots/                        System & console screenshots referenced in README
postman/
  medibook-20.postman_collection.json Full merged collection (175 requests: 00-07 + 99 outage tests)
services/
  appointment/                        app.py  config.py  requirements.txt  *.postman_collection.json (5001)
  doctor/                             app.py  config.py  requirements.txt  doctor.postman_collection.json (5002)
  billing/                            app.py  config.py  requirements.txt  billing.postman_collection.json (5003)
  patient/                            app.py  config.py  requirements.txt  postman_service/ (5004)
  notification/                       app.py  config.py  requirements.txt  notification.postman_collection.json (5005)
webapp/
  pom.xml                             Maven WAR project (Java 17, Jakarta Servlet 6.0, Gson, JSTL 3.0)
  src/main/resources/config.properties
  src/main/java/com/medibook/...      config, filter, model, servlet, util
  src/main/webapp/...                 JSP pages & WEB-INF/web.xml
```

---

## 6. How to run

### Prerequisites

- **Python 3.8+** (`flask`, `mysql-connector-python`, `requests`, `werkzeug`)
- **MySQL 8.0** (or MariaDB via XAMPP) running on port `3306`
- **Java 17+** and **Maven 3.x**
- **Apache Tomcat 10.1.x** (Jakarta EE 10 — note that Tomcat 8.5/9 will not run `jakarta.servlet` apps)

### 1) Database setup (`localhost:3306`)

Run `database/schema.sql`, then `database/sample_data.sql`, then create `clinic_user`:

```sql
CREATE USER IF NOT EXISTS 'clinic_user'@'localhost' IDENTIFIED BY 'choose_a_password';
GRANT SELECT, INSERT, UPDATE ON clinic_system.* TO 'clinic_user'@'localhost';
FLUSH PRIVILEGES;
```

Or from Windows PowerShell (XAMPP MySQL example):

```powershell
Get-Content -Raw database\schema.sql | & "C:\xampp\mysql\bin\mysql.exe" -u root
Get-Content -Raw database\sample_data.sql | & "C:\xampp\mysql\bin\mysql.exe" -u root clinic_system
& "C:\xampp\mysql\bin\mysql.exe" -u root -e "CREATE USER IF NOT EXISTS 'clinic_user'@'localhost' IDENTIFIED BY 'choose_a_password'; GRANT SELECT, INSERT, UPDATE ON clinic_system.* TO 'clinic_user'@'localhost'; FLUSH PRIVILEGES;"
setx CLINIC_DB_PASSWORD "choose_a_password"
```

Open a **new** PowerShell window after `setx` so `CLINIC_DB_PASSWORD` is loaded.

*(Tip: To reset slots between repeated Postman Collection Runner runs, run `UPDATE clinic_system.slots SET status = 'AVAILABLE';` in MySQL.)*

### 2) Python Flask microservices (`5001`–`5005`)

**Option A — One terminal per service:**

```powershell
cd services/doctor
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Repeat for `patient`, `billing`, `appointment`, and `notification`.

**Option B — Launch all 5 services at once (Windows PowerShell, from repo root):**

```powershell
$env:CLINIC_DB_PASSWORD = [Environment]::GetEnvironmentVariable("CLINIC_DB_PASSWORD", "User")
"appointment","doctor","billing","patient","notification" | ForEach-Object {
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD\services\$_'; python app.py"
}
```

Verify each service responds `{"service": "...", "status": "UP"}`:
- `http://127.0.0.1:5001/health` (Appointment)
- `http://127.0.0.1:5002/health` (Doctor)
- `http://127.0.0.1:5003/health` (Billing)
- `http://127.0.0.1:5004/health` (Patient)
- `http://127.0.0.1:5005/health` (Notification)

### 3) Java JSP web app (`8080`)

Build the WAR file and deploy it to Tomcat 10.1 (`C:\Tomcat 10.1`):

```powershell
mvn -f webapp/pom.xml clean package
Remove-Item -Recurse -Force "C:\Tomcat 10.1\webapps\medibook" -ErrorAction SilentlyContinue
Copy-Item -Force "webapp\target\medibook.war" "C:\Tomcat 10.1\webapps\medibook.war"
$env:CATALINA_HOME = "C:\Tomcat 10.1"
& "C:\Tomcat 10.1\bin\catalina.bat" run
```

*(Or open `webapp/` in IntelliJ IDEA / NetBeans / Eclipse, attach Tomcat 10.1.x, and run.)*

Open the web app at: **http://127.0.0.1:8080/medibook**
Doctor Dashboard (F1): **http://127.0.0.1:8080/medibook/doctor**

### 4) Postman test suite

1. Import `postman/medibook-20.postman_collection.json` into Postman.
2. With MySQL and all 5 services running, run folders **`00` through `07`** in order in the Collection Runner.
3. Folder **`99 - Manual outage tests`** is run manually one group at a time (stop one service, send the request, verify `503 SERVICE_UNAVAILABLE`, then restart the service).

---

## 7. Screenshots

### 1. Register
![Register](docs/screenshots/01-register.png)

### 2. Login
![Login](docs/screenshots/02-login.png)

### 3. Browse Doctors
![Browse Doctors](docs/screenshots/03-doctors.png)

### 4. Available Slots
![Available Slots](docs/screenshots/04-slots.png)

### 5. Booking Quote & Price Breakdown (`T = 20`, `40.00 EGP` booking fee)
![Booking Quote](docs/screenshots/05-book-quote.png)

### 6. Booking Confirmation
![Booking Confirmation](docs/screenshots/06-confirmation.png)

### 7. My Appointments (Cancel & Reschedule F2)
![My Appointments](docs/screenshots/07-my-appointments.png)

### 8. Reschedule Appointment (F2)
![Reschedule Appointment](docs/screenshots/08-reschedule.png)

### 9. Doctor Dashboard (F1)
![Doctor Dashboard](docs/screenshots/09-doctor-dashboard.png)

### 10. Notification Service Console (EMAIL + SMS)
![Notification Console](docs/screenshots/10-notification-console.png)

---

## 8. Responsibilities

### Member 1 (Mohammed Hany Raafat): Doctor & Schedule Service + database + JSP browsing pages

| Phase | Task | What |
|-------|------|------|
| 1 | 1.1 | `database/schema.sql` + `database/sample_data.sql`, foreign keys only inside one service (`slots -> doctors`), `clinic_user` DB user |
| 1 | 1.2 | Doctor & Schedule Service: `GET /api/doctors?specialty=`, `GET /api/doctors/{id}`, `GET /api/doctors/{id}/slots?date=`, `GET /api/slots/{id}`, `PUT /api/slots/{id}/reserve` (atomic), `PUT /api/slots/{id}/release` |
| 1 | 1.6 | `/health` + unified error format in Doctor Service |
| 1 | 1.7 | `webapp` setup, `HttpHelper`, `index.jsp` + `DoctorServlet`, `slots.jsp` + `SlotServlet` |
| 1 | 1.9 | Doctor Service Postman requests |
| 2 | 2.7 | Merge everyone's Postman requests into `postman/medibook-20.postman_collection.json` |
| 3 | 3.5 | Final `error.jsp` + webapp navigation & slot visibility updates |
| 3 | 3.10 | Merge everyone's Phase 3 requests into the Postman collection |

### Member 2 (Abdelrahman Yasser): Patient Service + account pages

| Phase | Task | What |
|-------|------|------|
| 1 | 1.3 | Patient Service: `POST /register`, `POST /login`, `GET /api/patients/{id}`, `PUT /api/patients/{id}/visits` |
| 1 | 1.4 | Register the 3 test patients through the API (no insurance, `BASIC`, `GOLD`) |
| 1 | 1.6 | `/health` + unified error format in Patient Service |
| 1 | 1.8 | `register.jsp` + `RegisterServlet`, `login.jsp` + `LoginServlet`, `AuthFilter`, `LogoutServlet` |
| 1 | 1.9 | Patient Service Postman requests |
| 3 | 3.2 | Clean `503`s when Billing or Appointment is down |
| 3 | 3.3 | `GET /api/patients/{id}/appointments` |
| 3 | 3.4 | `my-appointments.jsp` + `MyAppointmentsServlet` + `CancelServlet` |
| 3 | 3.8 | F2: `reschedule.jsp` + `RescheduleServlet` + Reschedule button on `my-appointments.jsp` |
| 3 | 3.10 | Phase 3 Patient Postman requests |

### Member 3 (Yassin Elsawy): Billing Service + booking pages + README and submissions

| Phase | Task | What |
|-------|------|------|
| 1 | 1.5 | `GET /api/billing/plans/{plan_code}` |
| 1 | 1.6 | `/health` + unified error format in Billing Service |
| 1 | 1.9 | Billing Service Postman requests |
| 1 | 1.10 | README up to date; submit Phase 1 GitHub link + `medibook-20-phase1.zip` |
| 2 | 2.1 | `POST /api/billing/quote`, `POST /api/billing/invoices`, `GET /api/billing/invoices/{appointment_id}`, `PUT .../cancel` |
| 2 | 2.5 | `book.jsp` + `QuoteServlet` |
| 2 | 2.6 | `confirmation.jsp` + `BookServlet` + `ConfirmationServlet` |
| 2 | 2.7 | Phase 2 Billing Postman requests |
| 2 | 2.8 | Submit Phase 2 GitHub link + `medibook-20-phase2.zip` |
| 3 | 3.2 | Clean `503`s when Doctor or Patient is down |
| 3 | 3.9 | Check the final README written by Eyad |
| 3 | 3.11 | Submit Phase 3 GitHub link + `medibook-20-phase3.zip` |

### Member 4 (Hatem Hussein Omar): Appointment Service

| Phase | Task | What |
|-------|------|------|
| 1 | 1.6 | `services/appointment/` with `GET /health` + unified error format |
| 1 | 1.9 | Postman request for `/health` |
| 2 | 2.2 | `POST /api/appointments/book` (steps 1–8 with compensation) |
| 2 | 2.3 | `GET /api/appointments/{id}`, `GET /api/appointments?patient_id=` |
| 2 | 2.7 | Phase 2 Appointment Postman requests |
| 3 | 3.1 | `PUT /api/appointments/{id}/cancel` and `PUT /api/appointments/{id}/complete` |
| 3 | 3.2 | Compensation & "stop one service" `503` verification |
| 3 | 3.6 | F1: `GET /api/appointments?doctor_id=&date=` |
| 3 | 3.8 | F2: review `reschedule` endpoint in Appointment Service |
| 3 | 3.10 | Phase 3 Appointment Postman requests |

### Member 5 (Eyad Tamer): Notification Service + F1 page + F2 + final README

| Phase | Task | What |
|-------|------|------|
| 1 | 1.6 | `services/notification/` with `GET /health` + unified error format |
| 1 | 1.9 | Postman requests for `/health` and error handlers |
| 2 | 2.4 | `POST /api/notifications/send` (calls 4 services, prints EMAIL + SMS with `MediBook-20`, inserts 2 rows), `GET /api/notifications?patient_id=` |
| 2 | 2.7 | Phase 2 Notification Postman requests |
| 3 | 3.2 | Clean `503`s when any downstream service or database is down |
| 3 | 3.7 | F1: `doctor.jsp` + `DoctorDashboardServlet` + `DoctorAppointmentView` ("Mark completed") |
| 3 | 3.8 | F2: `PUT /api/appointments/{id}/reschedule` in Appointment Service |
| 3 | 3.9 | Final README (how to run, approach, screenshots) + demo laptop with all 5 services, Tomcat 10.1, and MySQL running |
| 3 | 3.10 | Postman requests for F2 `reschedule` |

---

## 9. Timeline & deliverables

| Phase | Work period | Deadline (11:59 PM) | Status |
|-------|------------|---------------------|--------|
| 1. Foundations | 22 Nov to 6 Dec | **Sun 2026-12-06** | Completed & merged |
| 2. Booking | 7 to 14 Dec | **Mon 2026-12-14** | Completed & merged |
| 3. Full system | 15 to 18 Dec | **Fri 2026-12-18** (final) | Completed & ready for final submission |
| Discussion | 19 to 24 Dec | our slot | Live demo + individual questions |

---

## 10. Git workflow and branching rules

- **No direct pushes to `master`:** Every task happens in a branch `<type>/<area>-<short-description>` (`feature`, `fix`, `test`, `docs`, `setup`) and merges via Pull Request.
- **Commit format:** `<Area>: <what you did>` in present tense, committed from each member's own GitHub account.
- **Clean repo rule:** Never commit passwords, `venv/`, `target/`, or IDE files (see `.gitignore`).
