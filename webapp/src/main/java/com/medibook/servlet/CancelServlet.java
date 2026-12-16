package com.medibook.servlet;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import com.medibook.config.AppConfig;
import com.medibook.util.HttpHelper;
import com.medibook.util.ServiceException;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;

/**
 * Task 3.4: POST /cancel (the Cancel button on my-appointments.jsp)
 *
 * 1. Check the appointment belongs to the logged-in patient
 *    (otherwise anyone could cancel someone else's booking by changing the id)
 * 2. Appointment Service: PUT /api/appointments/{id}/cancel
 *    (it releases the slot, cancels the invoice and sends the notification)
 * 3. Post/Redirect/Get back to /my-appointments, so a refresh does not cancel again
 */
@WebServlet("/cancel")
public class CancelServlet extends HttpServlet {

    @Override
    protected void doPost(
            HttpServletRequest request,
            HttpServletResponse response
    ) throws ServletException, IOException {

        int patientId = (Integer) request.getSession().getAttribute("patient_id");

        int appointmentId = parsePositiveInt(request.getParameter("appointmentId"));
        if (appointmentId <= 0) {
            forwardError(request, response, 400, "Invalid appointment.");
            return;
        }

        try {
            JsonElement appt = HttpHelper.getJson(
                    AppConfig.getAppointmentServiceUrl(),
                    "/api/appointments/" + appointmentId
            );
            if (appt == null || !appt.isJsonObject()
                    || appt.getAsJsonObject().get("patient_id").getAsInt() != patientId) {
                forwardError(request, response, 403, "You can only cancel your own appointments.");
                return;
            }

            JsonObject result = HttpHelper.putJson(
                    AppConfig.getAppointmentServiceUrl(),
                    "/api/appointments/" + appointmentId + "/cancel",
                    null
            ).getAsJsonObject();

            String notification = result.has("notification")
                    ? result.get("notification").getAsString() : "";

            response.sendRedirect(request.getContextPath()
                    + "/my-appointments?cancelled=" + appointmentId
                    + "&notification=" + notification);

        } catch (ServiceException e) {
            // e.g. 409 "Only CONFIRMED appointments can be changed", or 503 when a service is down
            forwardError(request, response, e.getStatusCode(), e.getMessage());
        } catch (RuntimeException e) {
            getServletContext().log("Unexpected error in CancelServlet", e);
            forwardError(request, response, 500, "An unexpected error occurred. Please try again.");
        }
    }

    // The id as a positive number, or -1 when it is missing, not a number, 0 or negative
    private static int parsePositiveInt(String value) {
        if (value == null) {
            return -1;
        }
        try {
            int n = Integer.parseInt(value.trim());
            return n > 0 ? n : -1;
        } catch (NumberFormatException e) {
            return -1;
        }
    }

    private void forwardError(
            HttpServletRequest request,
            HttpServletResponse response,
            int statusCode,
            String message
    ) throws ServletException, IOException {

        response.setStatus(statusCode);
        request.setAttribute("errorMessage", message);
        request.getRequestDispatcher("/error.jsp").forward(request, response);
    }
}
