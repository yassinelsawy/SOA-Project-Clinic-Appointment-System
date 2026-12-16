<%@ page contentType="text/html;charset=UTF-8"
         pageEncoding="UTF-8"
         isELIgnored="false" %>

<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>

<!DOCTYPE html>
<html lang="en">

<head>

    <meta charset="UTF-8">

    <meta name="viewport"
          content="width=device-width, initial-scale=1.0">

    <title><c:out value="${clinicName}" /> | My Appointments</title>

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
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 12px;
        }

        header h1 {
            margin: 0;
        }

        header p {
            margin: 6px 0 0;
            color: #dce8f0;
        }

        .nav {
            display: flex;
            gap: 12px;
            align-items: center;
        }

        .nav a {
            color: white;
            text-decoration: none;
        }

        .nav form {
            margin: 0;
        }

        .nav button {
            background: transparent;
            border: 1px solid #dce8f0;
            padding: 8px 14px;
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

        button {
            padding: 11px 20px;
            background: #1877a8;
            border: none;
            color: white;
            border-radius: 6px;
            cursor: pointer;
            font-size: 14px;
        }

        .btn-cancel {
            padding: 8px 14px;
            background: #b23b3b;
            font-size: 13px;
        }

        .btn-cancel:hover {
            background: #8f2e2e;
        }

        .actions {
            display: flex;
            gap: 8px;
        }

        .btn-reschedule {
            display: inline-block;
            padding: 8px 14px;
            background: #1877a8;
            color: white;
            border-radius: 6px;
            font-size: 13px;
            text-decoration: none;
        }

        .btn-reschedule:hover {
            background: #125c83;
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

        .muted {
            color: #657782;
            font-size: 13px;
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

        .empty-state a,
        .back-link {
            color: #1877a8;
            text-decoration: none;
        }

    </style>

</head>

<body>

<header>

    <div>
        <h1><c:out value="${clinicName}" /></h1>
        <p>My Appointments<c:if test="${not empty patientName}"> — <c:out value="${patientName}" /></c:if></p>
    </div>

    <nav class="nav">
        <a href="${pageContext.request.contextPath}/doctors">Doctors</a>
        <form method="POST" action="${pageContext.request.contextPath}/logout">
            <button type="submit">Log out</button>
        </form>
    </nav>

</header>

<main>

    <c:if test="${not empty param.cancelled}">
        <p class="success-note">
            Appointment #<c:out value="${param.cancelled}" /> was cancelled.
            <c:if test="${param.notification == 'FAILED'}">
                (The cancellation message could not be sent.)
            </c:if>
        </p>
    </c:if>

    <c:if test="${not empty param.rescheduled}">
        <p class="success-note">
            Appointment #<c:out value="${param.rescheduled}" /> was moved to the new time.
            <c:if test="${param.notification == 'FAILED'}">
                (The confirmation message could not be sent.)
            </c:if>
        </p>
    </c:if>

    <section class="card">

        <h2>Your Appointments</h2>

        <c:choose>

            <c:when test="${empty appointments}">
                <div class="empty-state">
                    <h3>You have no appointments yet</h3>
                    <p><a href="${pageContext.request.contextPath}/doctors">Browse doctors</a> to book one.</p>
                </div>
            </c:when>

            <c:otherwise>

                <table>
                    <thead>
                    <tr>
                        <th>Appt #</th>
                        <th>Doctor</th>
                        <th>Date</th>
                        <th>Time</th>
                        <th>Reason</th>
                        <th>Total</th>
                        <th>Status</th>
                        <th>Action</th>
                    </tr>
                    </thead>
                    <tbody>
                    <c:forEach var="appt" items="${appointments}">
                        <tr>
                            <td>#<c:out value="${appt.appointmentId}" /></td>
                            <td>
                                <c:out value="${appt.doctorName}" /><br>
                                <span class="muted">
                                    <c:out value="${appt.specialty}" />, room <c:out value="${appt.room}" />
                                </span>
                            </td>
                            <td><c:out value="${appt.slotDate}" /></td>
                            <td><c:out value="${appt.startTime}" /></td>
                            <td><c:out value="${empty appt.reason ? '—' : appt.reason}" /></td>
                            <td>
                                <c:choose>
                                    <c:when test="${appt.total != null}">
                                        <fmt:formatNumber value="${appt.total}"
                                                          minFractionDigits="2"
                                                          maxFractionDigits="2"
                                                          groupingUsed="false"/> EGP
                                    </c:when>
                                    <c:otherwise>—</c:otherwise>
                                </c:choose>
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
                                        <span class="badge badge-cancelled"><c:out value="${appt.status}" /></span>
                                    </c:otherwise>
                                </c:choose>
                            </td>
                            <td>
                                <%-- Reschedule (F2) and Cancel only on CONFIRMED rows --%>
                                <c:choose>
                                    <c:when test="${appt.status == 'CONFIRMED'}">
                                        <div class="actions">
                                            <a class="btn-reschedule"
                                               href="${pageContext.request.contextPath}/reschedule?appointmentId=${appt.appointmentId}">
                                                Reschedule
                                            </a>
                                            <form method="POST"
                                                  action="${pageContext.request.contextPath}/cancel"
                                                  style="margin: 0;"
                                                  onsubmit="return confirm('Cancel appointment #${appt.appointmentId}?');">
                                                <input type="hidden" name="appointmentId" value="${appt.appointmentId}" />
                                                <button type="submit" class="btn-cancel">Cancel</button>
                                            </form>
                                        </div>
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

    <a class="back-link"
       href="${pageContext.request.contextPath}/doctors">
        ← Back to Doctors
    </a>

</main>

</body>

</html>
