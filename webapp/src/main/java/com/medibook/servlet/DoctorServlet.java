package com.medibook.servlet;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.reflect.TypeToken;

import com.medibook.config.AppConfig;
import com.medibook.model.Doctor;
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
import java.util.List;

@WebServlet("/doctors")
public class DoctorServlet extends HttpServlet {

    private static final Gson GSON = new Gson();

    private static final Type DOCTOR_LIST_TYPE =
            new TypeToken<List<Doctor>>() {}.getType();

    @Override
    protected void doGet(
            HttpServletRequest request,
            HttpServletResponse response
    ) throws ServletException, IOException {

        String specialty = request.getParameter("specialty");

        if (specialty != null) {
            specialty = specialty.trim();
        }

        String endpoint = "/api/doctors";

        if (specialty != null && !specialty.isEmpty()) {
            endpoint += "?specialty="
                    + URLEncoder.encode(specialty, StandardCharsets.UTF_8);
        }

        try {
            JsonElement jsonResponse = HttpHelper.getJson(
                    AppConfig.getDoctorServiceUrl(),
                    endpoint
            );

            if (jsonResponse == null || !jsonResponse.isJsonArray()) {
                throw new ServiceException(
                        502,
                        "The Doctor Service returned an invalid response."
                );
            }

            List<Doctor> doctors = GSON.fromJson(
                    jsonResponse,
                    DOCTOR_LIST_TYPE
            );

            request.setAttribute("doctors", doctors);

            request.setAttribute(
                    "selectedSpecialty",
                    specialty == null ? "" : specialty
            );

            request.getRequestDispatcher("/index.jsp")
                    .forward(request, response);

        } catch (ServiceException e) {

            forwardError(
                    request,
                    response,
                    e.getStatusCode(),
                    e.getMessage()
            );

        } catch (RuntimeException e) {

            getServletContext().log(
                    "Unexpected error while processing the request",
                    e
            );

            forwardError(
                    request,
                    response,
                    500,
                    "An unexpected error occurred. Please try again."
            );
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

        request.getRequestDispatcher("/error.jsp")
                .forward(request, response);
    }
}
