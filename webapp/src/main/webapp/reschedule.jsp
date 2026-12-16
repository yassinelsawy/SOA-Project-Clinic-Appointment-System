<%@ page contentType="text/html;charset=UTF-8"
         pageEncoding="UTF-8"
         isELIgnored="false" %>

<%@ taglib prefix="c" uri="jakarta.tags.core" %>

<!DOCTYPE html>
<html lang="en">

<head>

    <meta charset="UTF-8">

    <meta name="viewport"
          content="width=device-width, initial-scale=1.0">

    <title><c:out value="${clinicName}" /> | Reschedule</title>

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
            margin: 6px 0 0;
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

        .current {
            background: #e3f2fd;
            color: #1565c0;
            padding: 12px 16px;
            border-radius: 8px;
        }

        .date-group {
            margin-bottom: 18px;
        }

        .date-group h3 {
            margin: 0 0 10px;
            font-size: 15px;
            color: #173b57;
        }

        .slot-options {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
        }

        .slot-option input {
            display: none;
        }

        .slot-option span {
            display: inline-block;
            padding: 10px 16px;
            border: 1px solid #ccd5dc;
            border-radius: 6px;
            cursor: pointer;
            background: white;
        }

        .slot-option input:checked + span {
            background: #1877a8;
            border-color: #1877a8;
            color: white;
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

        .muted {
            color: #657782;
            font-size: 13px;
        }

        .back-link {
            display: inline-block;
            color: #1877a8;
            text-decoration: none;
        }

    </style>

</head>

<body>

<header>
    <h1><c:out value="${clinicName}" /></h1>
    <p>Reschedule appointment #<c:out value="${appointmentId}" /></p>
</header>

<main>

    <section class="card">

        <h2><c:out value="${doctor.name}" /></h2>
        <p class="muted">
            <c:out value="${doctor.specialty}" />, room <c:out value="${doctor.room}" />.
            The price stays the same; only the time changes.
        </p>

        <p class="current">
            Current time:
            <strong><c:out value="${currentSlot.slotDate}" /> at <c:out value="${currentSlot.startTime}" /></strong>
        </p>

    </section>

    <section class="card">

        <h2>Choose a new time</h2>

        <c:choose>

            <c:when test="${empty slotsByDate}">
                <p>This doctor has no other free times right now.</p>
            </c:when>

            <c:otherwise>

                <form method="POST" action="${pageContext.request.contextPath}/reschedule">

                    <input type="hidden" name="appointmentId" value="${appointmentId}" />

                    <c:forEach var="entry" items="${slotsByDate}">
                        <div class="date-group">
                            <h3><c:out value="${entry.key}" /></h3>
                            <div class="slot-options">
                                <c:forEach var="slot" items="${entry.value}">
                                    <label class="slot-option">
                                        <input type="radio" name="newSlotId" value="${slot.slotId}" required />
                                        <span><c:out value="${slot.startTime}" /></span>
                                    </label>
                                </c:forEach>
                            </div>
                        </div>
                    </c:forEach>

                    <button type="submit">Confirm new time</button>

                </form>

            </c:otherwise>

        </c:choose>

    </section>

    <a class="back-link"
       href="${pageContext.request.contextPath}/my-appointments">
        ← Back to My Appointments
    </a>

</main>

</body>

</html>
