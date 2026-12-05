package com.medibook.servlet;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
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

@WebServlet("/slots")
public class SlotServlet extends HttpServlet {

    private static final Gson GSON = new Gson();

    private static final Type SLOT_LIST_TYPE = new TypeToken<List<Slot>>() {}.getType();

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response) throws ServletException, IOException {

        String doctorIdParameter = request.getParameter("doctorId");

        if (doctorIdParameter == null || doctorIdParameter.trim().isEmpty()) {

            forwardError(
                    request,
                    response,
                    400,
                    "Doctor ID is required."
            );
            return;
        }
        int doctorId;
        try {

            doctorId = Integer.parseInt(doctorIdParameter.trim());

            if (doctorId <= 0) {throw new NumberFormatException();}

        } catch (NumberFormatException exception) {

            forwardError(
                    request,
                    response,
                    400,
                    "Invalid doctor ID."
            );

            return;
        }

        try {

            String doctorBaseUrl =
                    AppConfig.getDoctorServiceUrl();

            JsonElement doctorJson = HttpHelper.getJson(doctorBaseUrl, "/api/doctors/" + doctorId);

            if (doctorJson == null || !doctorJson.isJsonObject()) {

                throw new ServiceException(
                        502,
                        "The Doctor Service returned an unexpected doctor response."
                );
            }

            Doctor doctor = GSON.fromJson(doctorJson, Doctor.class);

            JsonElement slotsJson = HttpHelper.getJson(doctorBaseUrl, "/api/doctors/" + doctorId + "/slots");

            if (slotsJson == null || !slotsJson.isJsonArray()) {

                throw new ServiceException(
                        502,
                        "The Doctor Service returned an unexpected slots response."
                );
            }

            List<Slot> slots = GSON.fromJson(slotsJson, SLOT_LIST_TYPE);

            Map<String, List<Slot>> slotsByDate = new LinkedHashMap<>();

            for (Slot slot : slots) {
                slotsByDate.computeIfAbsent(slot.getSlotDate(), key -> new ArrayList<>()).add(slot);
            }

            request.setAttribute("doctor", doctor);
            request.setAttribute("slotsByDate", slotsByDate);
            request.setAttribute("slots", slots);
            request.getRequestDispatcher("/slots.jsp").forward(request, response);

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
