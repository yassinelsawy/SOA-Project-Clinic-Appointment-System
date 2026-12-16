package com.medibook.servlet;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.reflect.TypeToken;

import com.medibook.config.AppConfig;
import com.medibook.model.Doctor;
import com.medibook.model.Slot;
import com.medibook.util.HttpHelper;
import com.medibook.util.ServiceException;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.lang.reflect.Type;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Task 3.8 (F2, optional): the Reschedule button on my-appointments.jsp
 *
 * GET  /reschedule?appointmentId=  -> reschedule.jsp: the current slot + the doctor's free slots
 * POST /reschedule                 -> Appointment Service: PUT /api/appointments/{id}/reschedule
 *                                     {"new_slot_id": ...}, then back to /my-appointments
 *
 * The endpoint keeps the same doctor and the same invoice; it reserves the new
 * slot first and releases the old one, so the patient can never lose both.
 */
@WebServlet("/reschedule")
public class RescheduleServlet extends HttpServlet {

    private static final Gson GSON = new Gson();
    private static final Type SLOT_LIST_TYPE = new TypeToken<List<Slot>>() {}.getType();

    @Override
    protected void doGet(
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
            JsonObject appt = loadOwnAppointment(request, response, appointmentId, patientId);
            if (appt == null) {
                return;     // error page already shown
            }
            if (!"CONFIRMED".equals(appt.get("status").getAsString())) {
                forwardError(request, response, 409, "Only CONFIRMED appointments can be rescheduled.");
                return;
            }

            int doctorId = appt.get("doctor_id").getAsInt();
            int currentSlotId = appt.get("slot_id").getAsInt();
            String doctorUrl = AppConfig.getDoctorServiceUrl();

            Doctor doctor = GSON.fromJson(HttpHelper.getJson(doctorUrl, "/api/doctors/" + doctorId), Doctor.class);
            Slot currentSlot = GSON.fromJson(HttpHelper.getJson(doctorUrl, "/api/slots/" + currentSlotId), Slot.class);

            // Only AVAILABLE slots are returned; group them by date like slots.jsp
            List<Slot> freeSlots = GSON.fromJson(
                    HttpHelper.getJson(doctorUrl, "/api/doctors/" + doctorId + "/slots"),
                    SLOT_LIST_TYPE
            );
            Map<String, List<Slot>> slotsByDate = new LinkedHashMap<>();
            for (Slot slot : freeSlots) {
                slotsByDate.computeIfAbsent(slot.getSlotDate(), key -> new ArrayList<>()).add(slot);
            }

            request.setAttribute("appointmentId", appointmentId);
            request.setAttribute("doctor", doctor);
            request.setAttribute("currentSlot", currentSlot);
            request.setAttribute("slotsByDate", slotsByDate);
            request.getRequestDispatcher("/reschedule.jsp").forward(request, response);

        } catch (ServiceException e) {
            forwardError(request, response, e.getStatusCode(), e.getMessage());
        } catch (RuntimeException e) {
            getServletContext().log("Unexpected error in RescheduleServlet GET", e);
            forwardError(request, response, 500, "An unexpected error occurred. Please try again.");
        }
    }

    @Override
    protected void doPost(
            HttpServletRequest request,
            HttpServletResponse response
    ) throws ServletException, IOException {

        int patientId = (Integer) request.getSession().getAttribute("patient_id");
        int appointmentId = parsePositiveInt(request.getParameter("appointmentId"));
        int newSlotId = parsePositiveInt(request.getParameter("newSlotId"));
        if (appointmentId <= 0 || newSlotId <= 0) {
            forwardError(request, response, 400, "Please choose a new time slot.");
            return;
        }

        try {
            if (loadOwnAppointment(request, response, appointmentId, patientId) == null) {
                return;
            }

            JsonObject body = new JsonObject();
            body.addProperty("new_slot_id", newSlotId);
            JsonObject result = HttpHelper.putJson(
                    AppConfig.getAppointmentServiceUrl(),
                    "/api/appointments/" + appointmentId + "/reschedule",
                    body
            ).getAsJsonObject();

            String notification = result.has("notification")
                    ? result.get("notification").getAsString() : "";

            // Post/Redirect/Get: a refresh does not send the reschedule again
            response.sendRedirect(request.getContextPath()
                    + "/my-appointments?rescheduled=" + appointmentId
                    + "&notification=" + notification);

        } catch (ServiceException e) {
            // e.g. 409 "Slot is already booked" if someone took it first, or 503
            forwardError(request, response, e.getStatusCode(), e.getMessage());
        } catch (RuntimeException e) {
            getServletContext().log("Unexpected error in RescheduleServlet POST", e);
            forwardError(request, response, 500, "An unexpected error occurred. Please try again.");
        }
    }

    // The appointment, or null after showing a 403 when it belongs to another patient
    private JsonObject loadOwnAppointment(
            HttpServletRequest request,
            HttpServletResponse response,
            int appointmentId,
            int patientId
    ) throws ServletException, IOException {

        JsonElement appt = HttpHelper.getJson(
                AppConfig.getAppointmentServiceUrl(),
                "/api/appointments/" + appointmentId
        );
        if (appt == null || !appt.isJsonObject()
                || appt.getAsJsonObject().get("patient_id").getAsInt() != patientId) {
            forwardError(request, response, 403, "You can only reschedule your own appointments.");
            return null;
        }
        return appt.getAsJsonObject();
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
