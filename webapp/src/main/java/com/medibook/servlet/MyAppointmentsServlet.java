package com.medibook.servlet;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import com.medibook.config.AppConfig;
import com.medibook.model.Doctor;
import com.medibook.model.MyAppointmentView;
import com.medibook.model.Slot;
import com.medibook.util.HttpHelper;
import com.medibook.util.ServiceException;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Task 3.4: GET /my-appointments
 * Lists the logged-in patient's appointments (newest first).
 *
 * 1. Patient Service: GET /api/patients/{id}/appointments (profile + list)
 * 2. Doctor & Schedule Service: doctor name/room and slot date/time for each row
 * 3. Billing Service: the invoice total for each row (none if no invoice)
 *
 * AuthFilter already redirects to /login when there is no patient_id in the session.
 */
@WebServlet("/my-appointments")
public class MyAppointmentsServlet extends HttpServlet {

    private static final Gson GSON = new Gson();

    @Override
    protected void doGet(
            HttpServletRequest request,
            HttpServletResponse response
    ) throws ServletException, IOException {

        int patientId = (Integer) request.getSession().getAttribute("patient_id");

        try {
            JsonElement json = HttpHelper.getJson(
                    AppConfig.getPatientServiceUrl(),
                    "/api/patients/" + patientId + "/appointments"
            );
            if (json == null || !json.isJsonObject()
                    || !json.getAsJsonObject().has("appointments")
                    || !json.getAsJsonObject().get("appointments").isJsonArray()) {
                throw new ServiceException(502, "The Patient Service returned an invalid response.");
            }
            JsonObject root = json.getAsJsonObject();

            // Cache: many appointments can share the same doctor, so ask for each doctor once
            Map<Integer, Doctor> doctorCache = new HashMap<>();
            List<MyAppointmentView> appointments = new ArrayList<>();

            for (JsonElement element : root.getAsJsonArray("appointments")) {
                JsonObject appt = element.getAsJsonObject();
                int appointmentId = appt.get("appointment_id").getAsInt();
                int doctorId = appt.get("doctor_id").getAsInt();
                int slotId = appt.get("slot_id").getAsInt();

                Doctor doctor = doctorCache.get(doctorId);
                if (doctor == null) {
                    doctor = GSON.fromJson(
                            HttpHelper.getJson(AppConfig.getDoctorServiceUrl(), "/api/doctors/" + doctorId),
                            Doctor.class
                    );
                    doctorCache.put(doctorId, doctor);
                }

                Slot slot = GSON.fromJson(
                        HttpHelper.getJson(AppConfig.getDoctorServiceUrl(), "/api/slots/" + slotId),
                        Slot.class
                );

                appointments.add(new MyAppointmentView(
                        appointmentId,
                        doctor.getName(),
                        doctor.getSpecialty(),
                        doctor.getRoom(),
                        slot.getSlotDate(),
                        slot.getStartTime(),
                        stringOrEmpty(appt, "reason"),
                        stringOrEmpty(appt, "status"),
                        loadInvoiceTotal(appointmentId)
                ));
            }

            if (root.has("patient") && root.get("patient").isJsonObject()) {
                request.setAttribute("patientName", stringOrEmpty(root.getAsJsonObject("patient"), "name"));
            }
            request.setAttribute("appointments", appointments);
            request.getRequestDispatcher("/my-appointments.jsp").forward(request, response);

        } catch (ServiceException e) {
            forwardError(request, response, e.getStatusCode(), e.getMessage());
        } catch (RuntimeException e) {
            getServletContext().log("Unexpected error in MyAppointmentsServlet", e);
            forwardError(request, response, 500, "An unexpected error occurred. Please try again.");
        }
    }

    // The invoice total, or null when this appointment has no invoice (404)
    private Double loadInvoiceTotal(int appointmentId) {
        try {
            JsonElement invoice = HttpHelper.getJson(
                    AppConfig.getBillingServiceUrl(),
                    "/api/billing/invoices/" + appointmentId
            );
            if (invoice != null && invoice.isJsonObject() && invoice.getAsJsonObject().has("total")) {
                return invoice.getAsJsonObject().get("total").getAsDouble();
            }
            return null;
        } catch (ServiceException e) {
            if (e.getStatusCode() == 404) {
                return null;
            }
            throw e;    // Billing down -> error page with the 503 message
        }
    }

    private static String stringOrEmpty(JsonObject obj, String field) {
        if (!obj.has(field) || obj.get(field).isJsonNull()) {
            return "";
        }
        return obj.get(field).getAsString();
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
