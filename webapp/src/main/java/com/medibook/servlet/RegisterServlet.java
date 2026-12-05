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

import java.io.IOException;

/**
 * Registration page (spec section 7).
 * Calls Patient Service POST /api/patients/register.
 */
@WebServlet("/register")
public class RegisterServlet extends HttpServlet {

    @Override
    protected void doGet(
            HttpServletRequest request,
            HttpServletResponse response
    ) throws ServletException, IOException {

        request.getRequestDispatcher("/register.jsp")
                .forward(request, response);
    }

    @Override
    protected void doPost(
            HttpServletRequest request,
            HttpServletResponse response
    ) throws ServletException, IOException {

        String name = request.getParameter("name");
        String email = request.getParameter("email");
        String phone = request.getParameter("phone");
        String password = request.getParameter("password");
        String insurancePlanCode = request.getParameter("insurance_plan_code");

        // The Patient Service validates every field and returns 400,
        // so here we only turn null into an empty string.
        name = (name == null) ? "" : name.trim();
        email = (email == null) ? "" : email.trim();
        phone = (phone == null) ? "" : phone.trim();
        password = (password == null) ? "" : password;
        insurancePlanCode = (insurancePlanCode == null) ? "" : insurancePlanCode;

        // Build the JSON body with Gson, never by joining strings
        JsonObject body = new JsonObject();
        body.addProperty("name", name);
        body.addProperty("email", email);
        body.addProperty("phone", phone);
        body.addProperty("password", password);

        // "No insurance" has value="", so the plan is sent only when one was chosen
        if (!insurancePlanCode.isEmpty()) {
            body.addProperty("insurance_plan_code", insurancePlanCode);
        }

        try {
            HttpHelper.postJson(
                    AppConfig.getPatientServiceUrl(),
                    "/api/patients/register",
                    body
            );

            // Post/Redirect/Get: show the login page with a success note
            response.sendRedirect(request.getContextPath() + "/login?registered=true");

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
