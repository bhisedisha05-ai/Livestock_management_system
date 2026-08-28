# SIH-2026007 — Smart Livestock Health & Management System

## 📌 Project Overview

**SIH-2026007** is a digital livestock management and animal-health platform designed to connect **livestock owners, veterinarians, laboratories, and administrators** in one system.

The main goal is to make livestock healthcare **faster, organized, trackable, and safer**.

Instead of maintaining animal health information manually, the system stores important information digitally, such as:

* Animal details and identification
* Breed information
* Treatments and medicines
* Veterinary treatment requests
* Laboratory tests and results
* Medicine withdrawal/safety periods
* Animal health status
* User and role information

The platform is designed especially with **rural livestock management** in mind, where quick access to veterinary and laboratory services can be difficult.

---

# 🎯 Problem We Are Solving

Livestock owners commonly face problems such as:

* Animal health records are maintained manually.
* Previous treatments may not be easily available.
* Communication between farmers and veterinarians can be slow.
* Laboratory testing requires coordination between different people.
* Medicine usage and withdrawal periods can be difficult to track.
* There is no single platform connecting the complete healthcare workflow.

### Our Solution

We provide a **centralized livestock health management system** where the complete journey can be digitally tracked:

**Animal → Health Issue → Veterinarian → Treatment → Lab Test → Result → Safety Status**

---

# 👥 Who Uses the System?

The system can support different users according to their responsibilities.

### 🧑‍🌾 Livestock Owner / Farmer

Can:

* Register/login
* Add animals
* View animal information
* View health status
* Request veterinary treatment
* View treatments
* Request laboratory tests
* View laboratory results
* Check medicine safety/withdrawal status

### 👨‍⚕️ Veterinarian

Can:

* View treatment requests
* Examine animals
* Create treatments
* Prescribe medicines
* Request laboratory tests
* Track treatment history
* Monitor animal health

### 🧪 Laboratory Technician

Can:

* View laboratory requests
* Accept/reject requests
* Start testing
* Enter test results
* Complete the testing workflow

### 👨‍💼 Administrator

Can manage:

* Users
* Roles
* Medicines
* Animal breeds
* Laboratory test types
* System data

---

# 🔄 Complete Project Flow

The complete system can be understood with this simple flow:

```text
User Registration/Login
        ↓
Identify User Role
        ↓
Add / Manage Animal
        ↓
Animal Develops Health Problem
        ↓
Treatment Request
        ↓
Veterinarian Examines Animal
        ↓
Treatment + Medicine
        ↓
Need Laboratory Test?
      /       \
    Yes        No
     ↓          ↓
Lab Test      Treatment
Request       Monitoring
     ↓
Laboratory Accepts Request
     ↓
Testing Started
     ↓
Result Submitted
     ↓
Veterinarian Reviews Result
     ↓
Treatment Updated
     ↓
Medicine Withdrawal/Safety Check
     ↓
Animal Health Status
```

---

# 🐄 1. Animal Management

Every animal can have a digital record.

The record can contain information such as:

* Tag number
* Breed
* Animal category
* Age
* Owner
* Current status

### APIs

```text
GET    /animals
POST   /animals
GET    /animals/{animal_id}
PUT    /animals/{animal_id}
DELETE /animals/{animal_id}
PATCH  /animals/{animal_id}/status
GET    /animals/my-summary
```

### Simple Example

A farmer adds:

```text
Tag Number: COW102
Breed: Gir
Category: Cattle
Age: 36 months
```

The system stores this animal and assigns it an identity that can be used throughout its healthcare journey.

---

# 🩺 2. Treatment Management

When an animal becomes sick, its treatment can be recorded digitally.

The veterinarian can record:

* Disease/health problem
* Diagnosis
* Treatment
* Medicines
* Dosage/instructions
* Treatment dates

### APIs

```text
POST /animals/{animal_id}/treatments
GET  /animals/{animal_id}/treatments
GET  /animals/treatments/sick
GET  /treatments/{treatment_id}
PUT  /treatments/{treatment_id}
DELETE /treatments/{treatment_id}
```

This creates a **digital treatment history** for the animal.

---

# 👨‍⚕️ 3. Treatment Request Workflow

A livestock owner does not necessarily need to directly manage the treatment.

They can create a **treatment request**.

```text
Farmer
  ↓
Treatment Request
  ↓
Veterinarian
  ↓
Animal Examination
  ↓
Treatment
```

### APIs

```text
POST  /treatment-requests
GET   /treatment-requests
GET   /treatment-requests/my
GET   /treatment-requests/{request_id}
PATCH /treatment-requests/{request_id}/status
POST  /treatment-requests/{request_id}/treatment
```

This creates a structured communication process between the livestock owner and veterinarian.

---

# 🧪 4. Laboratory Testing Workflow

Sometimes a veterinarian needs laboratory confirmation before deciding the final treatment.

For example:

```text
Animal has symptoms
       ↓
Veterinarian suspects disease
       ↓
Lab Test Requested
       ↓
Laboratory receives request
       ↓
Test performed
       ↓
Result submitted
       ↓
Veterinarian reviews result
```

### Lab Test APIs

```text
POST   /lab-tests/animals/{animal_id}/lab-tests
GET    /lab-tests/animals/{animal_id}/lab-tests
PUT    /lab-tests/lab-tests/{test_id}
DELETE /lab-tests/lab-tests/{test_id}
GET    /lab-tests/animals/{animal_id}/safety-status
```

---

# 🔬 5. Lab Test Request Workflow

The system also provides a dedicated request workflow between veterinarian and laboratory.

```text
Veterinarian
      ↓
Lab Test Request
      ↓
Laboratory
      ↓
Accept / Reject
      ↓
Start Test
      ↓
Submit Result
```

### APIs

```text
POST /lab-test-requests/animals/{animal_id}
GET  /lab-test-requests/
GET  /lab-test-requests/{request_id}

POST /lab-test-requests/{request_id}/accept
POST /lab-test-requests/{request_id}/reject
POST /lab-test-requests/{request_id}/start
POST /lab-test-requests/{request_id}/result
```

This makes the laboratory process **trackable from request to final result**.

---

# 💊 6. Medicine & Food Safety

Medicine is not only about treating an animal.

Some medicines require a specific **withdrawal period** before products such as:

* Milk
* Eggs
* Meat

can safely enter the food chain.

The system stores medicine information including:

```text
Medicine
Withdrawal period for milk
Withdrawal period for eggs
Withdrawal period for meat
MRL limit
Description
```

### APIs

```text
GET    /medicines
POST   /medicines
GET    /medicines/{medicine_id}
PUT    /medicines/{medicine_id}
DELETE /medicines/{medicine_id}
POST   /medicines/bulk-upload
```

The system can therefore help determine whether an animal's products are currently safe for use.

---

# 🛡️ 7. Animal Safety Status

The platform provides safety-related information for an animal.

```text
Treatment
    ↓
Medicine Given
    ↓
Withdrawal Period
    ↓
Safety Evaluation
    ↓
Safe / Under Withdrawal
```

API:

```text
GET /animals/{animal_id}/withdrawal-status
```

Laboratory safety information can also be accessed through:

```text
GET /lab-tests/animals/{animal_id}/safety-status
```

This helps reduce the risk of products entering the food chain before the required withdrawal period is completed.

---

# 🧬 8. Animal Breed Management

The system maintains animal breed information.

```text
GET /animal-breeds
GET /animal-breeds/{breed_id}
```

This allows the system to maintain standardized breed information instead of relying only on free-text entries.

---

# 🧪 9. Laboratory Test Types

Different tests can be maintained in the system.

```text
GET    /lab-test-types/
POST   /lab-test-types/
PUT    /lab-test-types/{test_type_id}
DELETE /lab-test-types/{test_type_id}
```

Examples could include:

* Blood test
* Urine test
* Disease-specific diagnostic test
* Other veterinary laboratory tests

---

# 🔐 10. Authentication & Security

Users must authenticate themselves before accessing protected functionality.

### Authentication APIs

```text
POST   /auth/register
POST   /auth/login
GET    /auth/me
GET    /auth/roles
GET    /auth/veterinarians
GET    /auth/get-all-users
PUT    /auth/user/{user_id}
DELETE /auth/user/{user_id}
GET    /auth/user/{user_id}
```

The system can identify the logged-in user and provide functionality according to their role.

---

# 🖥️ Frontend Pages

The backend also provides pages for different parts of the application.

```text
/                     → Landing Page
/auth/register        → Registration
/auth/login           → Login
/auth/forgot-password → Forgot Password
/auth/reset-password  → Reset Password

/dashboard            → Main Dashboard
/animals-page         → Animal Management
/treatments-page      → Treatment Management
/lab-test-page        → Lab Testing
/vet-dashboard        → Veterinarian Dashboard
/lab-technician       → Laboratory Dashboard
```

---

# 🏗️ System Architecture

At a high level, the system works like this:

```text
                 USERS
                   │
                   ▼
              FRONTEND
                   │
                   ▼
             FASTAPI BACKEND
                   │
       ┌───────────┼───────────┐
       │           │           │
       ▼           ▼           ▼
   Animals     Treatments    Lab Tests
       │           │           │
       └───────────┼───────────┘
                   ▼
               DATABASE
```

The frontend provides the interface, the backend handles the business logic and APIs, and the database stores the information.

---

# 🔗 How Different Modules Connect

The major advantage of the system is that the modules are **not isolated**.

For example:

```text
Animal
  ↓
Treatment
  ↓
Medicine
  ↓
Withdrawal Period
  ↓
Safety Status
```

Another workflow:

```text
Animal
  ↓
Treatment Request
  ↓
Veterinarian
  ↓
Lab Test Request
  ↓
Laboratory
  ↓
Lab Result
  ↓
Treatment Decision
```

This creates a connected livestock healthcare ecosystem.

---

# 🌾 Rural Area Use Case

Consider a farmer in a rural area.

### Step 1

The farmer registers an animal using its tag number.

### Step 2

The animal becomes sick.

### Step 3

The farmer creates a treatment request.

### Step 4

A veterinarian receives the request and examines the animal.

### Step 5

The veterinarian creates a treatment.

### Step 6

If diagnosis requires confirmation, a laboratory test is requested.

### Step 7

The laboratory processes the request and submits the result.

### Step 8

The veterinarian uses the result to continue/update treatment.

### Step 9

If medicine has a withdrawal period, the system tracks it.

### Step 10

The farmer can check whether the animal/product is currently safe.

**Result:** The complete healthcare journey is digitally recorded instead of being scattered across paper records and separate communication channels.

---

# 📊 Major Features

| Feature              | Purpose                                       |
| -------------------- | --------------------------------------------- |
| User Authentication  | Secure user access                            |
| Role Management      | Different access for farmer, vet, lab, admin  |
| Animal Management    | Digital animal records                        |
| Treatment Management | Track animal treatments                       |
| Treatment Requests   | Connect livestock owners with vets            |
| Lab Testing          | Diagnose diseases through laboratory tests    |
| Lab Requests         | Connect vets with laboratories                |
| Medicine Management  | Maintain medicine information                 |
| Withdrawal Tracking  | Support food safety                           |
| Breed Management     | Standardize animal breed data                 |
| Safety Status        | Show treatment/lab-related safety information |
| Dashboards           | Role-specific information and actions         |

---

# ❤️ Core Idea in One Line

> **The project digitizes the complete livestock healthcare journey — from identifying an animal and requesting veterinary care to treatment, laboratory diagnosis, medicine safety, and health tracking.**

---

# 🚀 Future Scope

The platform can later be extended with:

* Low-network/offline-first support
* SMS/USSD notifications
* Mobile application
* AI-assisted disease prediction
* Animal vaccination reminders
* Disease outbreak monitoring
* Location/GPS-based veterinary services
* Digital health certificates
* Government livestock schemes integration
* IoT-based animal health monitoring

---

# 🏆 Why This Project Is Useful

The system brings **farmers, veterinarians, laboratories, and administrators onto one platform**.

It improves:

* **Accessibility** — easier access to animal healthcare
* **Traceability** — complete treatment history
* **Coordination** — better communication between stakeholders
* **Safety** — withdrawal and laboratory information
* **Efficiency** — less manual paperwork
* **Decision-making** — better information about animal health

---

## 📚 API Documentation

When the backend is running locally:

```text
Swagger UI:
http://127.0.0.1:8000/docs

OpenAPI:
http://127.0.0.1:8000/openapi.json
```

Swagger can be used to test and understand all available APIs.

---

## 🩺 Final Working Flow

```text
             ┌──────────────┐
             │    FARMER    │
             └──────┬───────┘
                    │
             Register Animal
                    │
                    ▼
             ┌──────────────┐
             │    ANIMAL    │
             └──────┬───────┘
                    │
              Health Problem
                    │
                    ▼
          ┌───────────────────┐
          │ Treatment Request │
          └─────────┬─────────┘
                    │
                    ▼
             ┌─────────────┐
             │ VETERINARIAN│
             └──────┬──────┘
                    │
              Examination
                    │
             ┌──────┴──────┐
             │             │
           Treat       Need Test?
             │             │
             │            YES
             │             ▼
             │      ┌─────────────┐
             │      │ LABORATORY  │
             │      └──────┬──────┘
             │             │
             │        Test Result
             │             │
             └──────┬──────┘
                    ▼
               TREATMENT
                    │
                    ▼
                MEDICINE
                    │
                    ▼
           WITHDRAWAL / SAFETY
                    │
                    ▼
             HEALTH STATUS
```

**SIH-2026007 = One connected digital platform for complete livestock health management.**
