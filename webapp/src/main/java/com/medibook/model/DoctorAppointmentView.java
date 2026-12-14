package com.medibook.model;

/**
 * View model representing a single appointment row on the F1 Doctor Dashboard.
 */
public class DoctorAppointmentView {

    private final int appointmentId;
    private final int patientId;
    private final String patientName;
    private final int slotId;
    private final String slotDate;
    private final String startTime;
    private final String reason;
    private final String status;

    public DoctorAppointmentView(
            int appointmentId,
            int patientId,
            String patientName,
            int slotId,
            String slotDate,
            String startTime,
            String reason,
            String status
    ) {
        this.appointmentId = appointmentId;
        this.patientId = patientId;
        this.patientName = patientName;
        this.slotId = slotId;
        this.slotDate = slotDate;
        this.startTime = startTime;
        this.reason = reason;
        this.status = status;
    }

    public int getAppointmentId() {
        return appointmentId;
    }

    public int getPatientId() {
        return patientId;
    }

    public String getPatientName() {
        return patientName;
    }

    public int getSlotId() {
        return slotId;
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
}

