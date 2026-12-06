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

    <title><c:out value="${clinicName}" /> | Login</title>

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

        .form-card {
            background: white;
            max-width: 420px;
            margin: 0 auto;
            padding: 28px;
            border-radius: 10px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        }

        .form-card h2 {
            margin-top: 0;
            color: #173b57;
        }

        label {
            display: block;
            margin-top: 14px;
            margin-bottom: 6px;
            font-weight: bold;
        }

        input {
            width: 100%;
            padding: 11px;
            border: 1px solid #ccd5dc;
            border-radius: 6px;
        }

        button {
            width: 100%;
            margin-top: 22px;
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

        .success-note {
            background: #e6f4ea;
            color: #1e6b34;
            border: 1px solid #b7dfc2;
            padding: 12px;
            border-radius: 6px;
        }

        .switch-link {
            margin-top: 18px;
            text-align: center;
        }

        .switch-link a {
            color: #1877a8;
            text-decoration: none;
        }

    </style>

</head>

<body>

<header>

    <h1><c:out value="${clinicName}" /></h1>

    <p>Log in to book your appointment.</p>

</header>

<main>

    <section class="form-card">

        <h2>Login</h2>

        <c:if test="${param.registered == 'true'}">

            <p class="success-note">
                Account created. Please log in.
            </p>

        </c:if>

        <form method="POST"
              action="${pageContext.request.contextPath}/login">

            <label for="email">Email</label>

            <input
                type="email"
                id="email"
                name="email"
                required
            />

            <label for="password">Password</label>

            <input
                type="password"
                id="password"
                name="password"
                required
            />

            <button type="submit">
                Login
            </button>

        </form>

        <p class="switch-link">
            No account?
            <a href="${pageContext.request.contextPath}/register">Register</a>
        </p>

    </section>

</main>

</body>

</html>
