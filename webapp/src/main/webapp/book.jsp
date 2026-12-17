
<%@ page contentType="text/html;charset=UTF-8"
         pageEncoding="UTF-8"
         isELIgnored="false" %>

<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>

<%-- Filled by QuoteServlet: doctor, slot, quote --%>

<!DOCTYPE html>
<html lang="en">

<head>

    <meta charset="UTF-8">

    <meta name="viewport"
          content="width=device-width, initial-scale=1.0">

    <title><c:out value="${clinicName}" /> | Confirm Booking</title>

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
            color: #173b57;
            margin-top: 0;
        }

        .price-table {
            width: 100%;
            max-width: 500px;
            border-collapse: collapse;
        }

        .price-table td {
            padding: 9px 0;
            border-bottom: 1px solid #e3e8ec;
        }

        .price-table td.amount {
            text-align: right;
        }

        .price-table tr.total td {
            font-weight: bold;
            font-size: 18px;
            border-bottom: none;
            color: #173b57;
        }

        label {
            display: block;
            margin-bottom: 8px;
            font-weight: bold;
        }

        input[type="text"] {
            width: 100%;
            max-width: 500px;
            padding: 11px;
            border: 1px solid #ccd5dc;
            border-radius: 6px;
        }

        button {
            margin-top: 15px;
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

    <p>Review your appointment before confirming.</p>

</header>

<main>

    <section class="card">

        <h2>Booking Summary</h2>

        <p>
            Doctor:
            <strong><c:out value="${doctor.name}"/></strong>
        </p>

        <p>
            Specialty:
            <c:out value="${doctor.specialty}"/>
        </p>

        <p>
            Room:
            <c:out value="${doctor.room}"/>
        </p>

        <p>
            Date:
            <c:out value="${slot.slotDate}"/>
        </p>

        <p>
            Time:
            <c:out value="${slot.startTime}"/>
        </p>

    </section>

    <section class="card">

        <h2>Price Breakdown</h2>

        <table class="price-table">

            <tr>
                <td>Consultation fee</td>
                <td class="amount">
                    <fmt:formatNumber value="${quote.consultationFee}"
                                      minFractionDigits="2"
                                      maxFractionDigits="2"
                                      groupingUsed="false"/>
                    EGP
                </td>
            </tr>

            <%-- Only shown when the patient earned a loyalty discount --%>
            <c:if test="${quote.loyaltyDiscount > 0}">
                <tr>
                    <td>Loyalty discount</td>
                    <td class="amount">
                        -
                        <fmt:formatNumber value="${quote.loyaltyDiscount}"
                                          minFractionDigits="2"
                                          maxFractionDigits="2"
                                          groupingUsed="false"/>
                        EGP
                    </td>
                </tr>
            </c:if>

            <tr>
                <td>Insurance plan</td>
                <td class="amount">
                    <c:out value="${empty quote.insurancePlan ? 'No insurance' : quote.insurancePlan}"/>
                </td>
            </tr>

            <tr>
                <td>Insurance covered</td>
                <td class="amount">
                    -
                    <fmt:formatNumber value="${quote.insuranceCovered}"
                                      minFractionDigits="2"
                                      maxFractionDigits="2"
                                      groupingUsed="false"/>
                    EGP
                </td>
            </tr>

            <tr>
                <td>Booking fee</td>
                <td class="amount">
                    <fmt:formatNumber value="${quote.bookingFee}"
                                      minFractionDigits="2"
                                      maxFractionDigits="2"
                                      groupingUsed="false"/>
                    EGP
                </td>
            </tr>

            <tr class="total">
                <td>Total to pay</td>
                <td class="amount">
                    <fmt:formatNumber value="${quote.total}"
                                      minFractionDigits="2"
                                      maxFractionDigits="2"
                                      groupingUsed="false"/>
                    EGP
                </td>
            </tr>

        </table>

    </section>

    <section class="card">

        <h2>Confirm</h2>

        <form method="POST"
              action="${pageContext.request.contextPath}/book">

            <input type="hidden" name="doctorId" value="<c:out value='${doctor.doctorId}'/>"/>
            <input type="hidden" name="slotId" value="<c:out value='${slot.slotId}'/>"/>

            <label for="reason">Reason for visit</label>

            <input type="text"
                   id="reason"
                   name="reason"
                   maxlength="255"
                   placeholder="e.g. checkup"
                   required/>

            <br/>

            <button type="submit">
                Confirm booking
            </button>

        </form>

    </section>

    <a class="back-link"
       href="${pageContext.request.contextPath}/slots?doctorId=${doctor.doctorId}">

        ← Back to Slots

    </a>

</main>

</body>

</html>
