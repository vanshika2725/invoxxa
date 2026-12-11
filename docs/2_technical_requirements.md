# Technical Requirements

## 1. Introduction

This document describes the technical specifications, technologies, software requirements, and third-party services used in the Invoice Management System.

---

## 2. Technology Stack

| Component | Technology |
|-----------|------------|
| Frontend | Streamlit |
| Backend | Python 3.13 |
| Database | CSV (Pandas) |
| PDF Generation | ReportLab |
| Cloud Storage | Cloudinary |
| Email Service | Gmail SMTP |
| WhatsApp Service | Twilio WhatsApp API |
| Version Control | Git & GitHub |

---

## 3. Python Libraries

The following libraries are used in the project:

- Streamlit
- Pandas
- ReportLab
- Cloudinary
- Twilio
- python-dotenv
- smtplib
- os

---

## 4. Functional Components

The application consists of the following modules:

- Invoice Creation
- PDF Generation
- Invoice History
- Payment Tracking
- Cloudinary Upload
- Email Notification
- WhatsApp Notification
- CSV Export

---

## 5. Software Requirements

- Python 3.10 or above
- Visual Studio Code
- Git
- GitHub
- Internet Connection
- Gmail Account
- Cloudinary Account
- Twilio Account

---

## 6. Hardware Requirements

- Processor: Intel i3 or above
- RAM: Minimum 4 GB
- Storage: 500 MB Free Space
- Operating System: Windows, Linux or macOS

---

## 7. Performance Requirements

- Fast invoice generation
- Quick PDF creation
- Secure cloud upload
- Instant invoice history retrieval
- Responsive Streamlit interface

---

## 8. Third-Party Integrations

### Cloudinary
Used to upload and securely store invoice PDF files.

### Twilio
Used to send WhatsApp notifications containing invoice details and PDF links.

### Gmail SMTP
Used to send invoice notifications via email.

---

## 9. Future Enhancements

- MySQL Database Integration
- User Authentication
- Online Payment Gateway
- Dashboard Analytics
- Multiple Invoice Templates

---

## Conclusion

The Invoice Management System is built using lightweight, reliable, and scalable technologies. The selected tools ensure efficient invoice generation, secure cloud storage, and seamless customer communication while keeping the application simple to maintain.