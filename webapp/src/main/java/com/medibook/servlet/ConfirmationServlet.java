package com.medibook.servlet;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;

/**
 * The "Get" step of Post/Redirect/Get: shows the last booking saved by BookServlet.
 * GET /confirmation
 */
@WebServlet("/confirmation")
public class ConfirmationServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response) throws ServletException, IOException {

        Object booking = request.getSession().getAttribute("lastBooking");

        // Nothing booked in this session yet: go back to the doctors list.
        if (booking == null) {
            response.sendRedirect(request.getContextPath() + "/doctors");
            return;
        }

        request.setAttribute("booking", booking);
        request.getRequestDispatcher("/confirmation.jsp").forward(request, response);
    }
}
