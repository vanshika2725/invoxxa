# Application Flow

**Project Name:** Invoice Management System  
**Version:** 1.0  
**Prepared By:** Vanshika Arora

---

# 1. Overview

The Invoice Management System is designed to simplify invoice creation and management by automating the entire billing process. The application allows users to create invoices, generate PDF documents, upload them to cloud storage, send notifications through Email and WhatsApp, and maintain invoice records for future reference.

---

# 2. Application Workflow

```text
Start
   │
   ▼
Launch Application
   │
   ▼
Enter Client Details
   │
   ▼
Add Product Details
   │
   ▼
Calculate Total Amount
   │
   ▼
Generate PDF Invoice
   │
   ▼
Upload PDF to Cloudinary
   │
   ▼
Save Invoice Record (CSV)
   │
   ▼
Send Email Notification
   │
   ▼
Send WhatsApp Notification
   │
   ▼
View Invoice History
   │
   ▼
Update Payment Status
   │
   ▼
End
```

---

# 3. Module Description

## 3.1 Invoice Creation

The user begins by entering the client details, invoice number, invoice date, and product information. The application allows multiple products to be added to a single invoice and automatically calculates the subtotal, tax, discount, and grand total.

---

## 3.2 PDF Generation

After the invoice details are entered successfully, the application generates a professional PDF invoice using the ReportLab library. The PDF includes company information, customer details, product table, and the final invoice amount.

---

## 3.3 Cloudinary Upload

The generated PDF is uploaded to Cloudinary for secure cloud storage. Once uploaded, a secure URL is generated, allowing users to access and share the invoice easily.

---

## 3.4 Email Notification

The application sends an email notification to the customer using Gmail SMTP. The email includes the invoice details along with the Cloudinary download link.

---

## 3.5 WhatsApp Notification

The application integrates with the Twilio WhatsApp API to send invoice notifications directly to the customer's WhatsApp number. The notification contains the invoice number, total amount, and the Cloudinary PDF link.

> **Note:** During development, WhatsApp messages are sent only to numbers that have joined the Twilio Sandbox.

---

## 3.6 Invoice History

All generated invoices are stored in a CSV file. Users can search, filter, view previous invoices, and duplicate existing invoices whenever required.

---

## 3.7 Payment Tracking

The application allows users to update invoice payment status. Users can record the paid amount, calculate the remaining balance, and mark invoices as Pending, Partial, Paid, or Overdue.

---

# 4. Workflow Summary

The Invoice Management System combines invoice generation, cloud storage, email communication, WhatsApp notifications, and payment tracking into a single workflow. This automation reduces manual effort, improves record management, and provides an efficient billing solution for small businesses and freelancers.

---

# 5. Conclusion

The application flow ensures a smooth and user-friendly experience by connecting all major functionalities in a structured manner. From invoice creation to customer notification and payment management, every step is automated to improve efficiency and accuracy.