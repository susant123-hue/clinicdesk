# ClinicDesk Data Model

## Overview

ClinicDesk manages hospital departments, doctors, patients, doctor availability, time off and appointments.

The first three models will be implemented today:
- Department
- Doctor
- Patient

The remaining models are planned for future implementation.

## Entity Relationship Diagram

```mermaid
erDiagram
    Department ||--o{ Doctor : contains
    User ||--o| Doctor : account
    User o|--o| Patient : optional_account
    Doctor ||--o{ WeeklySchedule : has
    Doctor ||--o{ TimeOff : requests
    Doctor ||--o{ Appointment : attends
    Patient ||--o{ Appointment : books

    Department {
        bigint id PK
        string name UK
        string slug UK
        boolean is_active
    }

    Doctor {
        bigint id PK
        bigint user_id FK, UK
        bigint department_id FK
        string nmc_registration_number UK
        decimal consultation_fee
        text bio
        boolean is_active
    }

    Patient {
        bigint id PK
        bigint user_id FK, UK, nullable
        string full_name
        string phone
        date date_of_birth
        string sex
        datetime created_at
        datetime updated_at
    }

    WeeklySchedule {
        bigint id PK
        bigint doctor_id FK
        int weekday
        time start_time
        time end_time
    }

    TimeOff {
        bigint id PK
        bigint doctor_id FK
        date start_date
        date end_date
        string reason
    }

    Appointment {
        bigint id PK
        bigint doctor_id FK
        bigint patient_id FK
        datetime appointment_date
        string status
    }

    User {
        bigint id PK
        string email UK
    }
```

## Relationships

- Department has multiple doctors.
- Doctor belongs to one department.
- Doctor has one user account.
- Patient optionally has one user account.
- Doctor can have multiple weekly schedules.
- Doctor can have multiple time-off records.
- Doctor can attend multiple appointments.
- Patient can book multiple appointments.

## Database Constraints

### Department
- Name must be unique regardless of letter case.
- Slug must be unique.

### Doctor
- NMC registration number must contain digits only.
- NMC registration number must be unique.
- Consultation fee must be between Rs. 0 and Rs. 10,000.

### Patient
- Phone must contain exactly 10 digits.
- Phone must start with 97 or 98.
- Full name, phone and date of birth must be unique together.
- Date of birth cannot be in the future or more than 120 years ago.

## Deletion Policies

- Department → Doctor: PROTECT, preventing deletion of departments containing doctors.
- User → Doctor: PROTECT, preserving doctor records if a user account is deleted.
- User → Patient: SET_NULL, preserving patient records if an optional login is deleted.
- Doctor → WeeklySchedule: PROTECT, preserving scheduling history.
- Doctor → TimeOff: PROTECT, preserving leave history.
- Doctor → Appointment: PROTECT, preserving appointment history.
- Patient → Appointment: PROTECT, preserving patient appointment history.

The final three relationships and their deletion policies describe planned models.


# Appointment Data Model
The Appointment model connects a patient with a doctor for a specific time period. Each appointment stores its start and end times, status, reason, creator, and timestamps. The database enforces that the end time must be later than the start time and prevents overlapping active appointments for the same doctor or patient. Appointment intervals use the half-open `[start, end)` convention, which allows one appointment to begin exactly when another ends. A Python pre-save validation check alone is insufficient because two concurrent requests could both check availability before either appointment is saved. It can also be bypassed by operations such as bulk inserts or direct database queries. PostgreSQL exclusion constraints enforce these rules atomically at the database level, protecting appointment integrity regardless of which application process creates the record. Cancelled appointments are excluded from the overlap constraints so their time can be booked again.


