# System Architecture

**Project Name:** Invoice Management System  
**Version:** 1.0  
**Prepared By:** Vanshika Arora

---

# 1. Overview

The Invoice Management System follows a simple modular architecture where the Streamlit application acts as the user interface and Python handles the business logic. The system integrates with Cloudinary for cloud storage, Gmail SMTP for email notifications, Twilio for WhatsApp messaging, and uses CSV files for data storage.

---

# 2. Architecture Diagram

```text
                     User
                       │
                       ▼
              Streamlit Application
                       │
      ┌────────────────┼────────────────┐
      ▼                ▼                ▼
Invoice Module   Payment Module   History Module
      │                │                │
      └────────────────┼────────────────┘
                       │
                       ▼
                 CSV Database
                       │
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
   ReportLab      Cloudinary      Notification
   PDF Engine      Storage         Services
                                      │
                              ┌───────┴────────┐
                              ▼                ▼
                         Gmail SMTP      Twilio WhatsApp
```

---

# 3. System Components

## User Interface

The user interacts with the application through the Streamlit interface. It provides forms and pages for invoice creation, payment tracking, invoice history, and notification management.

---

## Business Logic

The Python backend processes user input, performs invoice calculations, generates PDF invoices, uploads files to Cloudinary, and triggers notifications.

---

## Database

Invoice records are stored in a CSV file using the Pandas library. This allows users to maintain invoice history and update payment information.

---

## PDF Generation

The ReportLab library is used to generate professional PDF invoices containing client details, product information, pricing, and totals.

---

## Cloud Storage

Cloudinary is used to upload and securely store invoice PDFs. The generated secure URL is shared with customers through email and WhatsApp.

---

## Notification Services

The application integrates:

- Gmail SMTP for sending invoice emails.
- Twilio WhatsApp API for sending invoice notifications with the Cloudinary PDF link.

---

# 4. Data Flow

1. User enters invoice details.
2. The system validates the input.
3. Invoice totals are calculated.
4. A PDF invoice is generated.
5. The PDF is uploaded to Cloudinary.
6. Invoice details are stored in the CSV database.
7. Email and WhatsApp notifications are sent to the customer.
8. Invoice history and payment status are updated.

---

# 5. Advantages

- Modular architecture
- Easy maintenance
- Secure cloud storage
- Automated customer notifications
- Simple data management
- Scalable for future enhancements

---

# 6. Conclusion

The system architecture combines multiple technologies into a single workflow, enabling efficient invoice generation, secure document storage, customer communication, and payment management through a simple and user-friendly application.