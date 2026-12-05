package com.medibook.config;

import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

public final class AppConfig {
    private static final Properties properties = new Properties();

    static {

        try (InputStream input = AppConfig.class.getClassLoader().getResourceAsStream("config.properties")) {

            if (input == null) {
                throw new IllegalStateException("config.properties was not found in the classpath.");
            }
            properties.load(input);

        } catch (IOException exception) {

            throw new ExceptionInInitializerError(exception);
        }
    }

    private AppConfig(){
        // Prevent creating instances of this class
    }

    private static String getRequiredProperty(String key){
        String value = properties.getProperty(key);
        if (value == null || value.trim().isEmpty()) {
            throw new IllegalStateException("Required property '" + key + "' is missing in config.properties.");
        }
        return value.trim();
    }

    public static int getTeamNumber(){
        return Integer.parseInt(getRequiredProperty("team.number"));
    }
    
    public static String getClinicName(){
        return "MediBook-" + getTeamNumber();
    }

    public static double getBookingFee(){
        return 20 + getTeamNumber();
    }

    public static int getLoyaltyThreshold(){
        return 3 + (getTeamNumber()%3);
    }

    public static int getLoyaltyDiscountPercent(){
        return 10;
    }

    public static String getDoctorServiceUrl(){
        return getRequiredProperty("service.doctor.url");
    }

    public static String getPatientServiceUrl(){
        return getRequiredProperty("service.patient.url");
    }

    public static String getBillingServiceUrl(){
        return getRequiredProperty("service.billing.url");
    }

    public static String getAppointmentServiceUrl(){
        return getRequiredProperty("service.appointment.url");
    }

    public static String getNotificationServiceUrl(){
        return getRequiredProperty("service.notification.url");
    }

    public static int getHttpTimeoutSeconds(){
        return Integer.parseInt(getRequiredProperty("http.timeout.seconds"));
    }
}
