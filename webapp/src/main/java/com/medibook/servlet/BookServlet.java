package com.medibook.servlet;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import com.medibook.config.AppConfig;
import com.medibook.model.Booking;
import com.medibook.util.HttpHelper;
import com.medibook.util.ServiceException;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import java.io.IOException;

/**
 * Receives the "Confirm booking" form from book.jsp and books the appointment.
 * POST /book
 */
@WebServlet("/book")
public class BookServlet extends HttpServlet {

    private static final Gson GSON = new Gson();

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response) throws ServletException, IOException {

        // Read form fields as UTF-8 so a reason in Arabic is not garbled.
        request.setCharacterEncoding("UTF-8");

        int doctorId = parsePositiveInt(request.getParameter("doctorId"));
        int slotId = parsePositiveInt(request.getParameter("slotId"));

        if (doctorId <= 0 || slotId <= 0) {

            forwardError(
                    request,
                    response,
                    400,
                    "Doctor ID and slot ID must be positive numbers."
            );
            return;
        }

        String reason = request.getParameter("reason");
        reason = (reason == null) ? "" : reason.trim();

        HttpSession session = request.getSession();
        Integer patientId = (Integer) session.getAttribute("patient_id");

        try {

            // The 4 fields the Appointment Service expects, built with JsonObject.
            JsonObject bookBody = new JsonObject();
            bookBody.addProperty("patient_id", patientId);
            bookBody.addProperty("doctor_id", doctorId);
            bookBody.addProperty("slot_id", slotId);
            bookBody.addProperty("reason", reason);

            JsonElement bookingJson = HttpHelper.postJson(
                    AppConfig.getAppointmentServiceUrl(),
                    "/api/appointments/book",
                    bookBody
            );

            if (bookingJson == null || !bookingJson.isJsonObject()) {

                throw new ServiceException(
                        502,
                        "The Appointment Service returned an unexpected booking response."
                );
            }

            Booking booking = GSON.fromJson(bookingJson, Booking.class);
            if (booking == null
                    || booking.getAppointmentId() <= 0
                    || !"CONFIRMED".equals(booking.getStatus())
                    || booking.getDoctor() == null
                    || booking.getSlot() == null
                    || booking.getInvoice() == null) {
                throw new ServiceException(
                        502,
                        "The Appointment Service returned an invalid booking."
                );
            }

            // Post/Redirect/Get: keep the result in the session and redirect,
            // so refreshing the confirmation page does not book a second time.
            session.setAttribute("lastBooking", booking);
            response.sendRedirect(request.getContextPath() + "/confirmation");

        } catch (ServiceException e) {

            String message = e.getMessage();

            // 409 SLOT_NOT_AVAILABLE: another patient took the slot first.
            if (e.getStatusCode() == 409) {
                message = "Sorry, this slot was just taken by another patient. Please choose another one.";
            }

            forwardError(
                    request,
                    response,
                    e.getStatusCode(),
                    message
            );
        } catch (RuntimeException e) {
            getServletContext().log("Unexpected error while processing the request", e);
            forwardError(request, response, 500, "An unexpected error occurred. Please try again.");
        }
    }

    /** Returns the number, or -1 when the value is missing or not a positive integer. */
    private int parsePositiveInt(String value) {

        if (value == null || value.trim().isEmpty()) {
            return -1;
        }

        try {
            int number = Integer.parseInt(value.trim());
            return number > 0 ? number : -1;
        } catch (NumberFormatException exception) {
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

        request.setAttribute(
                "errorMessage",
                message
        );

        request.getRequestDispatcher("/error.jsp").forward(request, response);
    }
}
