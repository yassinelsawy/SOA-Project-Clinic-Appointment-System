package com.medibook.model;

import com.google.gson.annotations.SerializedName;

/**
 * Price breakdown returned by Billing POST /api/billing/quote.
 */
public class Quote {

    @SerializedName("patient_id")
    private int patientId;

    @SerializedName("doctor_id")
    private int doctorId;

    @SerializedName("consultation_fee")
    private double consultationFee;

    @SerializedName("loyalty_discount")
    private double loyaltyDiscount;

    // null when the patient has no insurance
    @SerializedName("insurance_plan")
    private String insurancePlan;

    @SerializedName("insurance_covered")
    private double insuranceCovered;

    @SerializedName("booking_fee")
    private double bookingFee;

    private double total;

    public int getPatientId() {
        return patientId;
    }

    public int getDoctorId() {
        return doctorId;
    }

    public double getConsultationFee() {
        return consultationFee;
    }

    public double getLoyaltyDiscount() {
        return loyaltyDiscount;
    }

    public String getInsurancePlan() {
        return insurancePlan;
    }

    public double getInsuranceCovered() {
        return insuranceCovered;
    }

    public double getBookingFee() {
        return bookingFee;
    }

    public double getTotal() {
        return total;
    }
}
