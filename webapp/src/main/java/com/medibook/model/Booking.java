package com.medibook.model;

import com.google.gson.annotations.SerializedName;

import java.io.Serializable;

/**
 * Response of Appointment POST /api/appointments/book.
 * It is kept in the session, so it (and its inner classes) is Serializable.
 */
public class Booking implements Serializable {

    private static final long serialVersionUID = 1L;

    @SerializedName("appointment_id")
    private int appointmentId;

    private String status;

    private BookedDoctor doctor;

    private BookedSlot slot;

    private Invoice invoice;

    // "SENT" or "FAILED"
    private String notification;

    public int getAppointmentId() {
        return appointmentId;
    }

    public String getStatus() {
        return status;
    }

    public BookedDoctor getDoctor() {
        return doctor;
    }

    public BookedSlot getSlot() {
        return slot;
    }

    public Invoice getInvoice() {
        return invoice;
    }

    public String getNotification() {
        return notification;
    }

    /** The "doctor" object inside the booking response. */
    public static class BookedDoctor implements Serializable {

        private static final long serialVersionUID = 1L;

        @SerializedName("doctor_id")
        private int doctorId;

        private String name;

        private String room;

        public int getDoctorId() {
            return doctorId;
        }

        public String getName() {
            return name;
        }

        public String getRoom() {
            return room;
        }
    }

    /** The "slot" object inside the booking response. */
    public static class BookedSlot implements Serializable {

        private static final long serialVersionUID = 1L;

        @SerializedName("slot_id")
        private int slotId;

        @SerializedName("slot_date")
        private String slotDate;

        @SerializedName("start_time")
        private String startTime;

        public int getSlotId() {
            return slotId;
        }

        public String getSlotDate() {
            return slotDate;
        }

        public String getStartTime() {
            return startTime;
        }
    }

    /** The "invoice" object inside the booking response. */
    public static class Invoice implements Serializable {

        private static final long serialVersionUID = 1L;

        private double total;

        @SerializedName("insurance_covered")
        private double insuranceCovered;

        @SerializedName("booking_fee")
        private double bookingFee;

        public double getTotal() {
            return total;
        }

        public double getInsuranceCovered() {
            return insuranceCovered;
        }

        public double getBookingFee() {
            return bookingFee;
        }
    }
}
