# 📄 Invoice Management System

A web-based Invoice Management System developed using **Python** and **Streamlit** to simplify invoice creation, payment tracking, and customer communication. The application generates professional PDF invoices, stores them securely on Cloudinary, and sends notifications through Email and WhatsApp.

---

## 🚀 Features

- Create professional invoices
- Add multiple products/services
- Automatic tax and total calculation
- Generate PDF invoices
- Upload PDFs to Cloudinary
- Send Email notifications
- Send WhatsApp notifications using Twilio
- Maintain invoice history
- Update payment status (Pending, Partial, Paid, Overdue)
- Duplicate existing invoices
- Export invoice records to CSV

---

## 🛠️ Tech Stack

| Category | Technology |
|----------|------------|
| Frontend | Streamlit |
| Backend | Python |
| Database | CSV (Pandas) |
| PDF Generation | ReportLab |
| Cloud Storage | Cloudinary |
| Email Service | Gmail SMTP |
| WhatsApp Service | Twilio WhatsApp API |
| Version Control | Git & GitHub |

---

## 📂 Project Structure

```text
Invoice_Management_System/
│
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── LICENSE
├── .gitignore
│
├── assets/
├── database/
│   └── invoices.csv
├── docs/
├── exports/
├── pdfs/
└── screenshots/
```

---

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone <https://github.com/Snoxx-Tech/INT107PP>
cd Invoice_Management_System
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

**Windows**

```bash
venv\Scripts\activate
```

**Linux/macOS**

```bash
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a `.env` file using the `.env.example` template and add your credentials:

- Cloudinary
- Twilio
- Gmail SMTP

### 6. Run the application

```bash
streamlit run app.py
```

---

## 📸 Screenshots

Add screenshots of the following pages inside the `screenshots/` folder.

- Dashboard
- Create Invoice
- Invoice History
- Payment Tracking
- Generated PDF

---

## 📚 Documentation

Project documentation is available in the `docs/` folder.

- Product Requirements
- Technical Requirements
- Application Flow
- UI/UX Design
- System Architecture
- Backend Schema
- Implementation Plan
- Security Features

---

## 🔒 Security

- Environment variables are used to store API credentials.
- Cloudinary provides secure cloud storage.
- Gmail SMTP App Password is used for email authentication.
- Twilio Account SID and Auth Token are securely managed through environment variables.

---

## 🚀 Future Enhancements

- User Authentication
- MySQL Database
- Online Payment Gateway
- Dashboard Analytics
- Multiple Invoice Templates
- Mobile Responsive Design

---

## 👩‍💻 Author

**Vanshika Arora**

B.Tech (AI & ML)

KR Mangalam University

---

## 📄 License

This project is developed for educational and internship purposes.