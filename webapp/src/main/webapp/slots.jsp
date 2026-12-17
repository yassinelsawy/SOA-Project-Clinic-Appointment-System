
<%@ page contentType="text/html;charset=UTF-8"
         pageEncoding="UTF-8"
         isELIgnored="false" %>
         
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fn" uri="jakarta.tags.functions" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>

<!DOCTYPE html>
<html lang="en">

<head>

    <meta charset="UTF-8">

    <meta name="viewport"
          content="width=device-width, initial-scale=1.0">

    <title><c:out value="${clinicName}" /> | Available Slots</title>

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

        .doctor-info {
            background: white;
            padding: 22px;
            border-radius: 10px;
            margin-bottom: 25px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        }

        .doctor-info h2 {
            color: #173b57;
            margin-top: 0;
        }

        .date-section {
            background: white;
            padding: 22px;
            border-radius: 10px;
            margin-bottom: 20px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        }

        .date-section h3 {
            color: #173b57;
            margin-top: 0;
        }

        .slot-list {
            display: flex;
            flex-wrap: wrap;
            gap: 12px;
        }

        .slot {
            border: 1px solid #b7d9c4;
            background: #eaf7ef;
            padding: 13px 20px;
            border-radius: 8px;
            min-width: 130px;
            text-align: center;
        }

        .slot-time {
            font-size: 18px;
            font-weight: bold;
            color: #176b3a;
        }

        .slot-status {
            margin-top: 7px;
            font-size: 12px;
            color: #176b3a;
        }

        .book-link {
            display: inline-block;
            margin-top: 9px;
            padding: 6px 14px;
            background: #173b57;
            color: white;
            border-radius: 6px;
            text-decoration: none;
            font-size: 13px;
        }

        .empty-state {
            background: white;
            border-radius: 10px;
            padding: 25px;
        }

        .back-link {
            display: inline-block;
            margin-top: 20px;
            color: #1877a8;
            text-decoration: none;
        }

    </style>

</head>

<body>

<header>

    <h1><c:out value="${clinicName}" /></h1>

    <p>Explore available appointment times.</p>

</header>

<main>

    <section class="doctor-info">

        <h2>
            <c:out value="${doctor.name}"/>
        </h2>

        <p>
            Specialty:
            <c:out value="${doctor.specialty}"/>
        </p>

        <p>
            Room:
            <c:out value="${doctor.room}"/>
        </p>

        <p>
            Consultation Fee:
            <strong>
                <fmt:formatNumber
                    value="${doctor.consultationFee}"
                    minFractionDigits="2"
                    maxFractionDigits="2"
                    groupingUsed="false"
                />

                EGP
            </strong>
        </p>

    </section>

    <h2>Available Appointment Slots</h2>

    <c:choose>

        <c:when test="${empty slotsByDate}">

            <div class="empty-state">

                <h3>No available slots</h3>

                <p>
                    This doctor currently has no available appointment slots.
                </p>

            </div>

        </c:when>

        <c:otherwise>

            <c:forEach var="dateGroup"
                       items="${slotsByDate}">

                <section class="date-section">

                    <h3>
                        <c:out value="${dateGroup.key}"/>
                    </h3>

                    <div class="slot-list">

                        <c:forEach var="slot"
                                   items="${dateGroup.value}">

                            <div class="slot">

                                <div class="slot-time">

                                    <c:out value="${slot.startTime}"/>

                                </div>

                                <div class="slot-status">

                                    <c:out value="${slot.status}"/>

                                </div>

                                <c:if test="${slot.status == 'AVAILABLE'}">
                                    <a class="book-link"
                                       href="${pageContext.request.contextPath}/quote?doctorId=${doctor.doctorId}&amp;slotId=${slot.slotId}">
                                        Book
                                    </a>
                                </c:if>

                            </div>

                        </c:forEach>

                    </div>

                </section>

            </c:forEach>

        </c:otherwise>

    </c:choose>

    <a class="back-link"
       href="${pageContext.request.contextPath}/doctors">

        ← Back to Doctors

    </a>

</main>

</body>

</html>
