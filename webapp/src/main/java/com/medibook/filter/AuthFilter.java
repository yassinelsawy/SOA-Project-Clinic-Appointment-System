package com.medibook.filter;

import com.medibook.config.AppConfig;

import jakarta.servlet.Filter;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.ServletRequest;
import jakarta.servlet.ServletResponse;
import jakarta.servlet.annotation.WebFilter;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import java.io.IOException;

/**
 * Session check (spec section 7):
 * any page except login and register redirects to login
 * when there is no patient_id in the session.
 */
// Default dispatcher is REQUEST only, so forwards from servlets
// (to error.jsp, index.jsp, slots.jsp) are not checked a second time.
@WebFilter("/*")
public class AuthFilter implements Filter {

    @Override
    public void doFilter(
            ServletRequest req,
            ServletResponse res,
            FilterChain chain
    ) throws IOException, ServletException {

        HttpServletRequest request = (HttpServletRequest) req;
        HttpServletResponse response = (HttpServletResponse) res;
        request.setAttribute("clinicName", AppConfig.getClinicName());

        // For "/medibook/login" this gives "/login"
        String path = request.getRequestURI()
                .substring(request.getContextPath().length());

        boolean isPublic = path.equals("/login")
                || path.equals("/login.jsp")
                || path.equals("/register")
                || path.equals("/register.jsp")
                || path.equals("/error.jsp");

        if (isPublic) {
            chain.doFilter(request, response);
            return;
        }

        // false = do not create an empty session for a visitor
        HttpSession session = request.getSession(false);

        if (session == null || session.getAttribute("patient_id") == null) {
            response.sendRedirect(request.getContextPath() + "/login");
            return;
        }

        chain.doFilter(request, response);
    }
}
