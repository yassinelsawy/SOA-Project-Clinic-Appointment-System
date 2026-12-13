package com.medibook.servlet;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import com.medibook.config.AppConfig;
import com.medibook.model.Doctor;
import com.medibook.model.Quote;
import com.medibook.model.Slot;
import com.medibook.util.HttpHelper;
import com.medibook.util.ServiceException;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;

/**
 * Shows the price breakdown (book.jsp) before the patient confirms a booking.
 * GET /quote?doctorId=1&slotId=2
 */
@WebServlet("/quote")
public class QuoteServlet extends HttpServlet {

    private static final Gson GSON = new Gson();

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response) throws ServletException, IOException {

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

        // AuthFilter guarantees a logged-in patient, so this is never null here.
        Integer patientId = (Integer) request.getSession().getAttribute("patient_id");

        try {

            String doctorBaseUrl = AppConfig.getDoctorServiceUrl();

            // 1. Check the slot: it must belong to this doctor and still be AVAILABLE.
            JsonElement slotJson = HttpHelper.getJson(doctorBaseUrl, "/api/slots/" + slotId);

            if (slotJson == null || !slotJson.isJsonObject()) {

                throw new ServiceException(
                        502,
                        "The Doctor Service returned an unexpected slot response."
                );
            }

            Slot slot = GSON.fromJson(slotJson, Slot.class);

            if (slot.getDoctorId() != doctorId) {

                forwardError(
                        request,
                        response,
                        400,
                        "This slot does not belong to the selected doctor."
                );
                return;
            }

            if (!"AVAILABLE".equals(slot.getStatus())) {

                forwardError(
                        request,
                        response,
                        409,
                        "This slot has just been booked, please choose another one"
                );
                return;
            }

            // 2. Doctor details (name, specialty, room) for the summary.
            JsonElement doctorJson = HttpHelper.getJson(doctorBaseUrl, "/api/doctors/" + doctorId);

            if (doctorJson == null || !doctorJson.isJsonObject()) {

                throw new ServiceException(
                        502,
                        "The Doctor Service returned an unexpected doctor response."
                );
            }

            Doctor doctor = GSON.fromJson(doctorJson, Doctor.class);

            // 3. Ask Billing for the price breakdown. The body is built with JsonObject.
            JsonObject quoteBody = new JsonObject();
            quoteBody.addProperty("patient_id", patientId);
            quoteBody.addProperty("doctor_id", doctorId);

            JsonElement quoteJson = HttpHelper.postJson(
                    AppConfig.getBillingServiceUrl(),
                    "/api/billing/quote",
                    quoteBody
            );

            if (quoteJson == null || !quoteJson.isJsonObject()) {

                throw new ServiceException(
                        502,
                        "The Billing Service returned an unexpected quote response."
                );
            }

            Quote quote = GSON.fromJson(quoteJson, Quote.class);

            request.setAttribute("doctor", doctor);
            request.setAttribute("slot", slot);
            request.setAttribute("quote", quote);
            request.getRequestDispatcher("/book.jsp").forward(request, response);

        } catch (ServiceException e) {

            forwardError(
                    request,
                    response,
                    e.getStatusCode(),
                    e.getMessage()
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
