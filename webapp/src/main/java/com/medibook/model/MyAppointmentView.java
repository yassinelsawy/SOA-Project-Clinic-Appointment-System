package com.medibook.model;

/**
 * One row on my-appointments.jsp: the appointment joined with its doctor,
 * slot and invoice (each comes from a different service).
 */
public class MyAppointmentView {

    private final int appointmentId;
    private final String doctorName;
    private final String specialty;
    private final String room;
    private final String slotDate;
    private final String startTime;
    private final String reason;
    private final String status;
    private final Double total;     // null when there is no invoice

    public MyAppointmentView(
            int appointmentId,
            String doctorName,
            String specialty,
            String room,
            String slotDate,
            String startTime,
            String reason,
            String status,
            Double total
    ) {
        this.appointmentId = appointmentId;
        this.doctorName = doctorName;
        this.specialty = specialty;
        this.room = room;
        this.slotDate = slotDate;
        this.startTime = startTime;
        this.reason = reason;
        this.status = status;
        this.total = total;
    }

    public int getAppointmentId() {
        return appointmentId;
    }

    public String getDoctorName() {
        return doctorName;
    }

    public String getSpecialty() {
        return specialty;
    }

    public String getRoom() {
        return room;
    }

    public String getSlotDate() {
        return slotDate;
    }

    public String getStartTime() {
        return startTime;
    }

    public String getReason() {
        return reason;
    }

    public String getStatus() {
        return status;
    }

    public Double getTotal() {
        return total;
    }
}
