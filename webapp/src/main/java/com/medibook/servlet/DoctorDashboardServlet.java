package com.medibook.servlet;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.reflect.TypeToken;

import com.medibook.config.AppConfig;
import com.medibook.model.Doctor;
import com.medibook.model.DoctorAppointmentView;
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
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * F1 Doctor Dashboard (spec section 5.6 & 7):
 * GET /doctor  -> pick doctor + date, list that day's appointments with patient names
 * POST /doctor -> mark a CONFIRMED appointment as COMPLETED
 */
@WebServlet("/doctor")
public class DoctorDashboardServlet extends HttpServlet {

    private static final Gson GSON = new Gson();
    private static final Type DOCTOR_LIST_TYPE = new TypeToken<List<Doctor>>() {}.getType();

    @Override
    protected void doGet(
            HttpServletRequest request,
            HttpServletResponse response
    ) throws ServletException, IOException {

        String doctorIdParam = trimOrEmpty(request.getParameter("doctorId"));
        String dateParam = trimOrEmpty(request.getParameter("date"));

        try {
            JsonElement doctorsJson = HttpHelper.getJson(
                    AppConfig.getDoctorServiceUrl(),
                    "/api/doctors"
            );
            if (doctorsJson == null || !doctorsJson.isJsonArray()) {
                throw new ServiceException(502, "The Doctor Service returned an invalid response.");
            }
            List<Doctor> doctors = GSON.fromJson(doctorsJson, DOCTOR_LIST_TYPE);
            request.setAttribute("doctors", doctors);

            if (doctorIdParam.isEmpty() && dateParam.isEmpty()) {
                request.setAttribute("searched", false);
                request.getRequestDispatcher("/doctor.jsp").forward(request, response);
                return;
            }

            int doctorId = parsePositiveInt(doctorIdParam);
            if (doctorId <= 0) {
                forwardError(request, response, 400, "Please choose a valid doctor.");
                return;
            }
            if (!isValidIsoDate(dateParam)) {
                forwardError(request, response, 400, "Please enter a valid date in YYYY-MM-DD format.");
                return;
            }

            Doctor selectedDoctor = findDoctorById(doctors, doctorId);
            if (selectedDoctor == null) {
                forwardError(request, response, 404, "Doctor " + doctorId + " was not found.");
                return;
            }

            String endpoint = "/api/appointments?doctor_id=" + doctorId
                    + "&date=" + URLEncoder.encode(dateParam, StandardCharsets.UTF_8);
            JsonElement apptsJson = HttpHelper.getJson(
                    AppConfig.getAppointmentServiceUrl(),
                    endpoint
            );
            if (apptsJson == null || !apptsJson.isJsonArray()) {
                throw new ServiceException(502, "The Appointment Service returned an invalid response.");
            }

            List<DoctorAppointmentView> views = buildAppointmentViews(apptsJson, dateParam);
            views.sort(
                    Comparator.comparing(DoctorAppointmentView::getStartTime)
                            .thenComparingInt(DoctorAppointmentView::getAppointmentId)
            );

            request.setAttribute("selectedDoctor", selectedDoctor);
            request.setAttribute("selectedDoctorId", doctorId);
            request.setAttribute("selectedDate", dateParam);
            request.setAttribute("appointments", views);
            request.setAttribute("searched", true);

            request.getRequestDispatcher("/doctor.jsp").forward(request, response);

        } catch (ServiceException e) {
            forwardError(request, response, e.getStatusCode(), e.getMessage());
        } catch (RuntimeException e) {
            getServletContext().log("Unexpected error in DoctorDashboardServlet GET", e);
            forwardError(request, response, 500, "An unexpected error occurred. Please try again.");
        }
    }

    @Override
    protected void doPost(
            HttpServletRequest request,
            HttpServletResponse response
    ) throws ServletException, IOException {

        request.setCharacterEncoding("UTF-8");

        int appointmentId = parsePositiveInt(trimOrEmpty(request.getParameter("appointmentId")));
        int doctorId = parsePositiveInt(trimOrEmpty(request.getParameter("doctorId")));
        String dateParam = trimOrEmpty(request.getParameter("date"));

        if (appointmentId <= 0 || doctorId <= 0 || !isValidIsoDate(dateParam)) {
            forwardError(request, response, 400, "Invalid appointment, doctor, or date.");
            return;
        }

        try {
            HttpHelper.putJson(
                    AppConfig.getAppointmentServiceUrl(),
                    "/api/appointments/" + appointmentId + "/complete",
                    null
            );

            String redirectUrl = request.getContextPath()
                    + "/doctor?doctorId=" + doctorId
                    + "&date=" + URLEncoder.encode(dateParam, StandardCharsets.UTF_8)
                    + "&completed=true";
            response.sendRedirect(redirectUrl);

        } catch (ServiceException e) {
            forwardError(request, response, e.getStatusCode(), e.getMessage());
        } catch (RuntimeException e) {
            getServletContext().log("Unexpected error in DoctorDashboardServlet POST", e);
            forwardError(request, response, 500, "An unexpected error occurred. Please try again.");
        }
    }

    private List<DoctorAppointmentView> buildAppointmentViews(
            JsonElement apptsJson,
            String fallbackDate
    ) throws ServiceException {

        List<DoctorAppointmentView> result = new ArrayList<>();
        Map<Integer, String> patientNameCache = new HashMap<>();
        Map<Integer, Slot> slotCache = new HashMap<>();

        for (JsonElement elem : apptsJson.getAsJsonArray()) {
            if (!elem.isJsonObject()) {
                continue;
            }
            JsonObject obj = elem.getAsJsonObject();

            int appointmentId = getIntField(obj, "appointment_id");
            int patientId = getIntField(obj, "patient_id");
            int slotId = getIntField(obj, "slot_id");
            String reason = getStringField(obj, "reason", "");
            String status = getStringField(obj, "status", "");

            String patientName = resolvePatientName(obj, patientId, patientNameCache);
            String[] slotInfo = resolveSlotInfo(obj, slotId, fallbackDate, slotCache);

            result.add(new DoctorAppointmentView(
                    appointmentId,
                    patientId,
                    patientName,
                    slotId,
                    slotInfo[0],
                    slotInfo[1],
                    reason,
                    status
            ));
        }
        return result;
    }

    private String resolvePatientName(
            JsonObject obj,
            int patientId,
            Map<Integer, String> cache
    ) throws ServiceException {

        String embedded = getStringField(obj, "patient_name", null);
        if (embedded != null && !embedded.isEmpty()) {
            return embedded;
        }
        if (obj.has("patient") && obj.get("patient").isJsonObject()) {
            String nested = getStringField(obj.getAsJsonObject("patient"), "name", null);
            if (nested != null && !nested.isEmpty()) {
                return nested;
            }
        }
        if (patientId <= 0) {
            return "Unknown";
        }
        if (cache.containsKey(patientId)) {
            return cache.get(patientId);
        }

        JsonElement patientJson = HttpHelper.getJson(
                AppConfig.getPatientServiceUrl(),
                "/api/patients/" + patientId
        );
        String name = "Patient #" + patientId;
        if (patientJson != null && patientJson.isJsonObject()) {
            String fetched = getStringField(patientJson.getAsJsonObject(), "name", null);
            if (fetched != null && !fetched.isEmpty()) {
                name = fetched;
            }
        }
        cache.put(patientId, name);
        return name;
    }

    private String[] resolveSlotInfo(
            JsonObject obj,
            int slotId,
            String fallbackDate,
            Map<Integer, Slot> cache
    ) throws ServiceException {

        String date = getStringField(obj, "slot_date", null);
        String time = getStringField(obj, "start_time", null);

        if ((time == null || time.isEmpty()) && obj.has("slot") && obj.get("slot").isJsonObject()) {
            JsonObject nestedSlot = obj.getAsJsonObject("slot");
            if (date == null || date.isEmpty()) {
                date = getStringField(nestedSlot, "slot_date", null);
            }
            time = getStringField(nestedSlot, "start_time", null);
        }

        if (time != null && !time.isEmpty()) {
            return new String[]{
                    (date == null || date.isEmpty()) ? fallbackDate : date,
                    time
            };
        }

        if (slotId <= 0) {
            return new String[]{fallbackDate, ""};
        }

        Slot slot = cache.get(slotId);
        if (slot == null) {
            JsonElement slotJson = HttpHelper.getJson(
                    AppConfig.getDoctorServiceUrl(),
                    "/api/slots/" + slotId
            );
            if (slotJson != null && slotJson.isJsonObject()) {
                slot = GSON.fromJson(slotJson, Slot.class);
                cache.put(slotId, slot);
            }
        }

        if (slot != null) {
            String sDate = (slot.getSlotDate() == null || slot.getSlotDate().isEmpty())
                    ? fallbackDate : slot.getSlotDate();
            String sTime = (slot.getStartTime() == null) ? "" : slot.getStartTime();
            return new String[]{sDate, sTime};
        }
        return new String[]{fallbackDate, ""};
    }

    private Doctor findDoctorById(List<Doctor> doctors, int doctorId) {
        for (Doctor d : doctors) {
            if (d.getDoctorId() == doctorId) {
                return d;
            }
        }
        return null;
    }

    private static String trimOrEmpty(String value) {
        return (value == null) ? "" : value.trim();
    }

    private static int parsePositiveInt(String value) {
        if (value.isEmpty()) {
            return -1;
        }
        try {
            int n = Integer.parseInt(value);
            return n > 0 ? n : -1;
        } catch (NumberFormatException e) {
            return -1;
        }
    }

    private static boolean isValidIsoDate(String value) {
        if (value.isEmpty()) {
            return false;
        }
        try {
            LocalDate.parse(value);
            return true;
        } catch (DateTimeParseException e) {
            return false;
        }
    }

    private static int getIntField(JsonObject obj, String field) {
        if (!obj.has(field) || obj.get(field).isJsonNull()) {
            return -1;
        }
        try {
            return obj.get(field).getAsInt();
        } catch (RuntimeException e) {
            return -1;
        }
    }

    private static String getStringField(JsonObject obj, String field, String defaultValue) {
        if (!obj.has(field) || obj.get(field).isJsonNull()) {
            return defaultValue;
        }
        try {
            return obj.get(field).getAsString();
        } catch (RuntimeException e) {
            return defaultValue;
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

