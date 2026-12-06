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

    <title><c:out value="${clinicName}" /> | Register</title>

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

        input,
        select {
            width: 100%;
            padding: 11px;
            border: 1px solid #ccd5dc;
            border-radius: 6px;
            background: white;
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

    <p>Create your account to book appointments.</p>

</header>

<main>

    <section class="form-card">

        <h2>Create an Account</h2>

        <!-- These HTML checks only help the user; the Patient Service still validates everything -->
        <form method="POST"
              action="${pageContext.request.contextPath}/register">

            <label for="name">Full name</label>

            <input
                type="text"
                id="name"
                name="name"
                required
            />

            <label for="email">Email</label>

            <input
                type="email"
                id="email"
                name="email"
                required
            />

            <label for="phone">Phone</label>

            <input
                type="tel"
                id="phone"
                name="phone"
                placeholder="01xxxxxxxxx"
                pattern="01[0-9]{9}"
                title="11 digits starting with 01"
                required
            />

            <label for="password">Password</label>

            <input
                type="password"
                id="password"
                name="password"
                minlength="6"
                required
            />

            <label for="insurance_plan_code">Insurance plan</label>

            <select id="insurance_plan_code" name="insurance_plan_code">
                <option value="">No insurance</option>
                <option value="BASIC">BASIC</option>
                <option value="GOLD">GOLD</option>
                <option value="STAFF">STAFF</option>
            </select>

            <button type="submit">
                Register
            </button>

        </form>

        <p class="switch-link">
            Already have an account?
            <a href="${pageContext.request.contextPath}/login">Log in</a>
        </p>

    </section>

</main>

</body>

</html>
