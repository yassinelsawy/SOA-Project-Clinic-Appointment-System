package com.medibook.servlet;

import com.google.gson.JsonObject;

import com.medibook.config.AppConfig;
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
 * Login page (spec section 7).
 * Calls Patient Service POST /api/patients/login,
 * then stores patient_id in the HttpSession.
 */
@WebServlet("/login")
public class LoginServlet extends HttpServlet {

    @Override
    protected void doGet(
            HttpServletRequest request,
            HttpServletResponse response
    ) throws ServletException, IOException {

        request.getRequestDispatcher("/login.jsp")
                .forward(request, response);
    }

    @Override
    protected void doPost(
            HttpServletRequest request,
            HttpServletResponse response
    ) throws ServletException, IOException {

        String email = request.getParameter("email");
        String password = request.getParameter("password");

        // The Patient Service validates empty values and returns 400,
        // so here we only turn null into an empty string.
        email = (email == null) ? "" : email.trim();
        password = (password == null) ? "" : password;

        // Build the JSON body with Gson, never by joining strings
        JsonObject body = new JsonObject();
        body.addProperty("email", email);
        body.addProperty("password", password);

        try {
            JsonObject patient = HttpHelper.postJson(
                    AppConfig.getPatientServiceUrl(),
                    "/api/patients/login",
                    body
            ).getAsJsonObject();

            int patientId = patient.get("patient_id").getAsInt();
            String name = patient.get("name").getAsString();

            HttpSession session = request.getSession();

            // Give the session a new id after login (prevents session fixation)
            request.changeSessionId();

            session.setAttribute("patient_id", patientId);
            session.setAttribute("patient_name", name);

            // Post/Redirect/Get: refreshing the next page does not resend the form
            response.sendRedirect(request.getContextPath() + "/doctors");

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
