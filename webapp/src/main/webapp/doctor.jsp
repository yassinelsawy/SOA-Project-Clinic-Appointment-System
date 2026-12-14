<%@ page contentType="text/html;charset=UTF-8"
         pageEncoding="UTF-8"
         isELIgnored="false" %>

<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fn" uri="jakarta.tags.functions" %>

<!DOCTYPE html>
<html lang="en">

<head>

    <meta charset="UTF-8">

    <meta name="viewport"
          content="width=device-width, initial-scale=1.0">

    <title><c:out value="${clinicName}" /> | Doctor Dashboard</title>

    <style>

        * {
            box-sizing: border-box;
        }

        body {
            margin: 0;
            padding: 0;
            font-family: Arial, sans-serif;
            background: #f4f6f9;
            color: #263238;
        }

        header {
            background: #173b57;
            color: white;
            padding: 22px 8%;
        }

        header h1 {
            margin: 0;
        }

        header p {
            margin-bottom: 0;
            color: #dce8f0;
        }

        main {
            width: 84%;
            margin: 35px auto;
        }

        .card {
            background: white;
            padding: 22px;
            border-radius: 10px;
            margin-bottom: 25px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        }

        .card h2 {
            color: #173b57;
            margin-top: 0;
        }

        .filter-form {
            display: flex;
            gap: 14px;
            flex-wrap: wrap;
            align-items: flex-end;
        }

        .field {
            display: flex;
            flex-direction: column;
            flex: 1;
            min-width: 200px;
        }

        label {
            margin-bottom: 6px;
            font-weight: bold;
            font-size: 14px;
        }

        select,
        input[type="date"] {
            padding: 11px;
            border: 1px solid #ccd5dc;
            border-radius: 6px;
            background: white;
        }

        button {
            padding: 11px 20px;
            background: #1877a8;
            border: none;
            color: white;
            border-radius: 6px;
            cursor: pointer;
            font-size: 14px;
        }

        button:hover {
            background: #125c83;
        }

        .btn-complete {
            padding: 8px 14px;
            background: #176b3a;
            font-size: 13px;
        }

        .btn-complete:hover {
            background: #11522c;
        }

        .hint {
            margin-top: 12px;
            margin-bottom: 0;
            color: #657782;
            font-size: 13px;
        }

        .success-note {
            background: #e6f4ea;
            color: #1e6b34;
            border: 1px solid #b7dfc2;
            padding: 12px 16px;
            border-radius: 8px;
            margin-bottom: 20px;
        }

        table {
            width: 100%;
            border-collapse: collapse;
        }

        th,
        td {
            text-align: left;
            padding: 12px 10px;
            border-bottom: 1px solid #e3e8ec;
        }

        th {
            color: #173b57;
            font-size: 14px;
        }

        .badge {
            display: inline-block;
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: bold;
        }

        .badge-confirmed {
            background: #e3f2fd;
            color: #1565c0;
        }

        .badge-completed {
            background: #e6f4ea;
            color: #1e6b34;
        }

        .badge-cancelled {
            background: #fdecea;
            color: #b23b3b;
        }

        .empty-state {
            text-align: center;
            padding: 20px;
            color: #657782;
        }

        .back-link {
            display: inline-block;
            margin-top: 10px;
            color: #1877a8;
            text-decoration: none;
        }

    </style>

</head>

<body>

<header>

    <h1><c:out value="${clinicName}" /></h1>

    <p>Doctor Dashboard — View daily appointments and mark visits completed.</p>

</header>

<main>

    <c:if test="${param.completed == 'true'}">
        <p class="success-note">
            Appointment marked as completed.
        </p>
    </c:if>

    <section class="card">

        <h2>Select Doctor and Date</h2>

        <form class="filter-form"
              method="GET"
              action="${pageContext.request.contextPath}/doctor">

            <div class="field">
                <label for="doctorId">Doctor</label>
                <select id="doctorId" name="doctorId" required>
                    <option value="">-- Select a doctor --</option>
                    <c:forEach var="doc" items="${doctors}">
                        <option value="${doc.doctorId}"
                            <c:if test="${selectedDoctorId == doc.doctorId}">selected</c:if>>
                            <c:out value="${doc.name}" /> (<c:out value="${doc.specialty}" />)
                        </option>
                    </c:forEach>
                </select>
            </div>

            <div class="field">
                <label for="date">Date</label>
                <input
                    type="date"
                    id="date"
                    name="date"
                    value="${fn:escapeXml(selectedDate)}"
                    required
                />
            </div>

            <button type="submit">View Appointments</button>

        </form>

        <p class="hint">
            Tip: Sample clinic slots are on 2026-12-27 and 2026-12-28.
        </p>

    </section>

    <c:if test="${searched}">

        <section class="card">

            <h2>
                <c:out value="${selectedDoctor.name}" /> —
                <c:out value="${selectedDate}" />
            </h2>

            <p class="hint" style="margin-top: 0; margin-bottom: 16px;">
                Specialty: <c:out value="${selectedDoctor.specialty}" /> |
                Room: <c:out value="${selectedDoctor.room}" />
            </p>

            <c:choose>

                <c:when test="${empty appointments}">
                    <div class="empty-state">
                        <h3>No appointments found</h3>
                        <p>There are no appointments scheduled for this doctor on this date.</p>
                    </div>
                </c:when>

                <c:otherwise>

                    <table>
                        <thead>
                        <tr>
                            <th>Appt #</th>
                            <th>Time</th>
                            <th>Patient</th>
                            <th>Reason</th>
                            <th>Status</th>
                            <th>Action</th>
                        </tr>
                        </thead>
                        <tbody>
                        <c:forEach var="appt" items="${appointments}">
                            <tr>
                                <td>#<c:out value="${appt.appointmentId}" /></td>
                                <td><c:out value="${appt.startTime}" /></td>
                                <td><c:out value="${appt.patientName}" /></td>
                                <td>
                                    <c:out value="${empty appt.reason ? '—' : appt.reason}" />
                                </td>
                                <td>
                                    <c:choose>
                                        <c:when test="${appt.status == 'CONFIRMED'}">
                                            <span class="badge badge-confirmed">CONFIRMED</span>
                                        </c:when>
                                        <c:when test="${appt.status == 'COMPLETED'}">
                                            <span class="badge badge-completed">COMPLETED</span>
                                        </c:when>
                                        <c:otherwise>
                                            <span class="badge badge-cancelled">
                                                <c:out value="${appt.status}" />
                                            </span>
                                        </c:otherwise>
                                    </c:choose>
                                </td>
                                <td>
                                    <c:choose>
                                        <c:when test="${appt.status == 'CONFIRMED'}">
                                            <form method="POST"
                                                  action="${pageContext.request.contextPath}/doctor"
                                                  style="margin: 0;">
                                                <input type="hidden" name="appointmentId" value="${appt.appointmentId}" />
                                                <input type="hidden" name="doctorId" value="${selectedDoctorId}" />
                                                <input type="hidden" name="date" value="${fn:escapeXml(selectedDate)}" />
                                                <button type="submit" class="btn-complete">
                                                    Mark completed
                                                </button>
                                            </form>
                                        </c:when>
                                        <c:otherwise>—</c:otherwise>
                                    </c:choose>
                                </td>
                            </tr>
                        </c:forEach>
                        </tbody>
                    </table>

                </c:otherwise>

            </c:choose>

        </section>

    </c:if>

    <a class="back-link"
       href="${pageContext.request.contextPath}/doctors">
        ← Back to Doctors
    </a>

</main>

</body>

</html>

