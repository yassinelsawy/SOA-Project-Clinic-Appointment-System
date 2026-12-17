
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

    <title><c:out value="${clinicName}" /> | Doctors</title>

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
            gap: 16px;
        }

        header h1 {
            margin: 0;
        }

        header p {
            margin: 6px 0 0;
            color: #dce8f0;
        }

        .header-nav {
            display: flex;
            align-items: center;
            gap: 16px;
        }

        .header-nav a {
            color: white;
            text-decoration: none;
        }

        .header-nav button {
            padding: 8px 14px;
            background: transparent;
            border: 1px solid #dce8f0;
        }

        main {
            width: 84%;
            margin: 35px auto;
        }

        .filter-box {
            background: white;
            padding: 22px;
            border-radius: 10px;
            margin-bottom: 25px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        }

        .filter-box form {
            display: flex;
            gap: 12px;
            flex-wrap: wrap;
        }

        input {
            padding: 11px;
            border: 1px solid #ccd5dc;
            border-radius: 6px;
            flex: 1;
            min-width: 180px;
        }

        button {
            padding: 11px 20px;
            background: #1877a8;
            border: none;
            color: white;
            border-radius: 6px;
            cursor: pointer;
        }

        button:hover {
            background: #125c83;
        }

        .doctor-grid {
            display: grid;
            grid-template-columns:
                repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
        }

        .doctor-card {
            background: white;
            border-radius: 10px;
            padding: 22px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        }

        .doctor-card h3 {
            margin-top: 0;
            color: #173b57;
        }

        .specialty {
            color: #1877a8;
            font-weight: bold;
        }

        .fee {
            font-size: 19px;
            font-weight: bold;
            margin-top: 15px;
        }

        .room {
            color: #657782;
        }

        .slots-link {
            display: inline-block;
            margin-top: 12px;
            padding: 10px 15px;
            text-decoration: none;
            background: #173b57;
            color: white;
            border-radius: 6px;
        }

        .empty-state {
            background: white;
            padding: 25px;
            border-radius: 10px;
            text-align: center;
        }

    </style>

</head>

<body>

<header>

    <div>
        <h1><c:out value="${clinicName}" /></h1>

        <p>Find your doctor and explore available appointments.</p>
    </div>

    <nav class="header-nav">
        <a href="${pageContext.request.contextPath}/my-appointments">My appointments</a>
        <form method="POST" action="${pageContext.request.contextPath}/logout">
            <button type="submit">Log out</button>
        </form>
    </nav>

</header>

<main>

    <section class="filter-box">

        <h2>Find a Doctor</h2>

        <form method="GET"
              action="${pageContext.request.contextPath}/doctors">

            <input
                type="text"
                name="specialty"
                placeholder="Enter specialty, e.g. Cardiology"
                value="${fn:escapeXml(selectedSpecialty)}"
            />

            <button type="submit">
                Search
            </button>

        </form>

        <p>
            Leave the field empty to view all doctors.
        </p>

    </section>

    <h2>Available Doctors</h2>

    <c:choose>

        <c:when test="${empty doctors}">

            <div class="empty-state">

                <h3>No doctors found</h3>

                <p>
                    Try another specialty or clear the filter.
                </p>

            </div>

        </c:when>

        <c:otherwise>

            <div class="doctor-grid">

                <c:forEach var="doctor" items="${doctors}">

                    <div class="doctor-card">

                        <h3>
                            <c:out value="${doctor.name}"/>
                        </h3>

                        <p class="specialty">
                            <c:out value="${doctor.specialty}"/>
                        </p>

                        <p class="room">
                            Room:
                            <c:out value="${doctor.room}"/>
                        </p>

                        <p class="fee">

                            Consultation Fee:

                            <fmt:formatNumber
                                value="${doctor.consultationFee}"
                                minFractionDigits="2"
                                maxFractionDigits="2"
                                groupingUsed="false"
                            />

                            EGP

                        </p>

                        <a class="slots-link"
                           href="${pageContext.request.contextPath}/slots?doctorId=${doctor.doctorId}">

                            View Available Slots

                        </a>

                    </div>

                </c:forEach>

            </div>

        </c:otherwise>

    </c:choose>

</main>

</body>

</html>
