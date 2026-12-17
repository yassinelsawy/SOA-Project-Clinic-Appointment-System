
<%@ page contentType="text/html;charset=UTF-8"
         pageEncoding="UTF-8"
         isELIgnored="false" %>

<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>

<%-- Filled by ConfirmationServlet: booking (the Appointment Service response) --%>

<!DOCTYPE html>
<html lang="en">

<head>

    <meta charset="UTF-8">

    <meta name="viewport"
          content="width=device-width, initial-scale=1.0">

    <title><c:out value="${clinicName}" /> | Booking Confirmed</title>

    <style>

        * {
            box-sizing: border-box;
        }

        body {
            margin: 0;
            background: #f4f6f9;
            color: #263238;
            font-family: Arial, sans-serif;
        }

        header {
            background: #173b57;
            color: white;
            padding: 22px 8%;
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
            color: #176b3a;
            margin-top: 0;
        }

        .total {
            font-size: 19px;
            font-weight: bold;
            color: #173b57;
        }

        .warning {
            background: #fff4e0;
            border: 1px solid #f0c987;
            color: #8a5a00;
            padding: 13px 18px;
            border-radius: 8px;
        }

        .back-link {
            display: inline-block;
            margin-top: 20px;
            color: #1877a8;
            text-decoration: none;
        }

        .back-link + .back-link {
            margin-left: 18px;
        }

    </style>

</head>

<body>

<header>

    <h1><c:out value="${clinicName}" /></h1>

    <p>Your appointment is booked.</p>

</header>

<main>

    <section class="card">

        <h2>Booking Confirmed</h2>

        <p>
            Appointment number:
            <strong><c:out value="${booking.appointmentId}"/></strong>
        </p>

        <p>
            Doctor:
            <c:out value="${booking.doctor.name}"/>
        </p>

        <p>
            Room:
            <c:out value="${booking.doctor.room}"/>
        </p>

        <p>
            Date:
            <c:out value="${booking.slot.slotDate}"/>
        </p>

        <p>
            Time:
            <c:out value="${booking.slot.startTime}"/>
        </p>

        <p class="total">
            Total to pay:
            <fmt:formatNumber value="${booking.invoice.total}"
                              minFractionDigits="2"
                              maxFractionDigits="2"
                              groupingUsed="false"/>
            EGP
        </p>

        <p>
            Notification:
            <c:out value="${booking.notification}"/>
        </p>

        <%-- The booking still succeeds when only the notification fails --%>
        <c:if test="${booking.notification == 'FAILED'}">
            <p class="warning">
                Your booking is confirmed, but the confirmation message could not be sent.
            </p>
        </c:if>

    </section>

    <a class="back-link"
       href="${pageContext.request.contextPath}/doctors">

        ← Back to Doctors

    </a>

    <a class="back-link"
       href="${pageContext.request.contextPath}/my-appointments">

        View My Appointments

    </a>

</main>

</body>

</html>
