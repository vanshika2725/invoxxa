# Backend Schema

**Project Name:** Invoice Management System  
**Version:** 1.0  
**Prepared By:** Vanshika Arora

---

# 1. Overview

The Invoice Management System uses a lightweight CSV-based database to store invoice records. The application uses the Pandas library to read, update, and manage invoice data. This approach is suitable for small-scale applications and simplifies data management without requiring a dedicated database server.

---

# 2. Database Structure

The application stores invoice information in the following file:

```
database/invoices.csv
```

Each row represents one invoice record.

---

# 3. Database Schema

| Column Name | Data Type | Description |
|-------------|-----------|-------------|
| Invoice No | String | Unique invoice number |
| Client Name | String | Name of the customer |
| Email | String | Customer email address |
| Phone | String | Customer phone number |
| Invoice Date | Date | Date of invoice creation |
| Grand Total | Float | Total invoice amount |
| Paid Amount | Float | Amount received from customer |
| Remaining | Float | Outstanding payment |
| Status | String | Pending, Partial, Paid or Overdue |
| PDF URL | String | Cloudinary PDF download link |

---

# 4. Data Management

The application performs the following database operations:

- Create new invoice records
- Read invoice history
- Update payment status
- Modify paid amount
- Calculate remaining balance
- Duplicate existing invoices
- Export invoice records

---

# 5. Data Flow

```
User Input
      │
      ▼
Invoice Form
      │
      ▼
Data Validation
      │
      ▼
Store in invoices.csv
      │
      ▼
Display Invoice History
      │
      ▼
Update Payment Status
```

---

# 6. Advantages

- Simple implementation
- Easy to maintain
- Fast data access for small datasets
- No external database installation required
- Easy CSV export and backup

---

# 7. Limitations

- Not suitable for very large datasets
- Does not support multiple users simultaneously
- Limited scalability compared to relational databases

---

# 8. Future Enhancements

The CSV database can be replaced with a relational database such as MySQL or PostgreSQL to improve scalability, security, and multi-user support.

---

# 9. Conclusion

The backend schema provides a simple and efficient method for storing invoice information. Using a CSV database with Pandas ensures easy data management while meeting the requirements of the current application.