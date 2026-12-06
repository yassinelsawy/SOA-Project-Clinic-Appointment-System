
<%@ page contentType="text/html;charset=UTF-8"
         pageEncoding="UTF-8" %>

<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fn" uri="jakarta.tags.functions" %>

<!DOCTYPE html>
<html lang="en">

<head>

    <meta charset="UTF-8">

    <title><c:out value="${clinicName}" /> | Error</title>

    <style>

        body {
            font-family: Arial, sans-serif;
            background: #f4f6f9;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            margin: 0;
        }

        .error-box {
            background: white;
            padding: 35px;
            border-radius: 12px;
            max-width: 500px;
            text-align: center;
            box-shadow: 0 2px 12px rgba(0,0,0,0.08);
        }

        h1 {
            color: #b23b3b;
        }

        a {
            display: inline-block;
            margin-top: 15px;
            color: #1877a8;
            text-decoration: none;
        }

    </style>

</head>

<body>

    <div class="error-box">

        <h1>Something went wrong</h1>

        <p>
            <c:out value="${empty errorMessage
                ? 'An unexpected error occurred. Please try again.'
                : errorMessage}"/>
        </p>

        <a href="${pageContext.request.contextPath}/doctors">
            Return to Doctors
        </a>

    </div>

</body>

</html>
