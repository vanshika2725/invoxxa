
import os
import io
import re
import html
import urllib.parse
from datetime import date, datetime

import streamlit as st
import pandas as pd
import plotly.express as px
import cloudinary
import cloudinary.uploader
from twilio.rest import Client

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    HRFlowable,
)

# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Invoxa | Smart Invoicing",
    page_icon="🧾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================
# CONSTANTS AND DATABASE
# =========================================================

DATABASE_DIR = "database"
PDF_DIR = "pdfs"
CSV_FILE = os.path.join(DATABASE_DIR, "invoices.csv")

os.makedirs(DATABASE_DIR, exist_ok=True)
os.makedirs(PDF_DIR, exist_ok=True)

COLUMNS = [
    "Invoice No",
    "Client Name",
    "Client Email",
    "Client Phone",
    "Date",
    "Due Date",
    "Subtotal",
    "Tax",
    "Discount",
    "Grand Total",
    "Amount Paid",
    "Remaining",
    "Status",
    "PDF URL",
]

# =========================================================
# SECRETS
# =========================================================

def get_secret(key, default=""):
    try:
        value = st.secrets.get(key, None)
    except Exception:
        value = None

    if value is None:
        value = os.getenv(key, default)

    return str(value or default).strip()


CLOUDINARY_CLOUD_NAME = get_secret("CLOUDINARY_CLOUD_NAME")
CLOUDINARY_API_KEY = get_secret("CLOUDINARY_API_KEY")
CLOUDINARY_API_SECRET = get_secret("CLOUDINARY_API_SECRET")

CLOUDINARY_READY = all([
    CLOUDINARY_CLOUD_NAME,
    CLOUDINARY_API_KEY,
    CLOUDINARY_API_SECRET,
])

if CLOUDINARY_READY:
    cloudinary.config(
        cloud_name=CLOUDINARY_CLOUD_NAME,
        api_key=CLOUDINARY_API_KEY,
        api_secret=CLOUDINARY_API_SECRET,
        secure=True,
    )

TWILIO_ACCOUNT_SID = get_secret("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = get_secret("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_NUMBER = get_secret("TWILIO_WHATSAPP_NUMBER")

TWILIO_READY = all([
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN,
    TWILIO_WHATSAPP_NUMBER,
])

twilio_client = None

if TWILIO_READY:
    try:
        twilio_client = Client(
            TWILIO_ACCOUNT_SID,
            TWILIO_AUTH_TOKEN,
        )
    except Exception:
        twilio_client = None


# =========================================================
# DATABASE FUNCTIONS
# =========================================================

def load_database():
    if not os.path.exists(CSV_FILE):
        df = pd.DataFrame(columns=COLUMNS)
        df.to_csv(CSV_FILE, index=False)
        return df

    try:
        df = pd.read_csv(CSV_FILE)
    except pd.errors.EmptyDataError:
        df = pd.DataFrame(columns=COLUMNS)

    for column in COLUMNS:
        if column not in df.columns:
            if column in [
                "Subtotal", "Tax", "Discount",
                "Grand Total", "Amount Paid", "Remaining"
            ]:
                df[column] = 0.0
            else:
                df[column] = ""

    df = df[COLUMNS]

    numeric_columns = [
        "Subtotal", "Tax", "Discount",
        "Grand Total", "Amount Paid", "Remaining"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        ).fillna(0)

    return df


def save_database(df):
    df.to_csv(CSV_FILE, index=False)


def update_overdue_status(df):
    if df.empty:
        return df

    df["Due Date"] = pd.to_datetime(
        df["Due Date"], errors="coerce"
    )

    today = pd.Timestamp.today().normalize()

    overdue = (
        df["Due Date"].notna()
        & (df["Due Date"] < today)
        & (df["Remaining"] > 0)
    )

    df.loc[overdue, "Status"] = "Overdue"

    return df


def money(value):
    return f"₹{float(value):,.2f}"


# =========================================================
# CLOUDINARY
# =========================================================

def upload_pdf(pdf_path):
    if not CLOUDINARY_READY:
        return None

    try:
        result = cloudinary.uploader.upload(
            pdf_path,
            resource_type="raw",
            use_filename=True,
            unique_filename=True,
        )
        return result.get("secure_url")

    except Exception as exc:
        st.warning(f"PDF hosting could not be completed: {exc}")
        return None


# =========================================================
# TWILIO WHATSAPP
# =========================================================

def send_whatsapp(phone, invoice_no, client_name, amount, pdf_url):
    if not twilio_client:
        return False, "Twilio is not configured."

    if not pdf_url:
        return False, "A hosted PDF link is required."

    phone = str(phone).strip()
    phone = re.sub(r"[^\d+]", "", phone)

    if phone.startswith("+"):
        recipient = phone
    elif len(phone) == 10:
        recipient = "+91" + phone
    else:
        return False, "Enter a valid phone number with country code."

    sender = TWILIO_WHATSAPP_NUMBER

    if not sender.startswith("whatsapp:"):
        sender = "whatsapp:" + sender

    recipient = "whatsapp:" + recipient

    message = (
        f"Hello {client_name},\n\n"
        f"Your invoice {invoice_no} has been generated.\n"
        f"Invoice amount: {money(amount)}\n\n"
        f"View your invoice here:\n{pdf_url}\n\n"
        f"Thank you for choosing us!"
    )

    try:
        twilio_client.messages.create(
            from_=sender,
            to=recipient,
            body=message,
        )
        return True, "WhatsApp notification sent."

    except Exception as exc:
        return False, f"WhatsApp notification failed: {exc}"


# =========================================================
# PDF GENERATION
# =========================================================

def create_pdf(
    invoice_no,
    company_name,
    company_address,
    company_phone,
    company_email,
    company_gst,
    client_name,
    client_email,
    client_phone,
    invoice_date,
    due_date,
    products,
    subtotal,
    tax_amount,
    discount_amount,
    grand_total,
    template,
    logo_path=None,
):
    safe_invoice_no = re.sub(
        r"[^A-Za-z0-9_-]", "_", str(invoice_no)
    )

    pdf_path = os.path.join(
        PDF_DIR, f"{safe_invoice_no}.pdf"
    )

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "InvoiceTitle",
        parent=styles["Title"],
        fontSize=25,
        leading=30,
        textColor=colors.HexColor("#3156D3"),
        alignment=2,
        spaceAfter=8,
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=colors.HexColor("#3156D3"),
        spaceAfter=6,
    )

    normal_style = ParagraphStyle(
        "NormalSmall",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
    )

    story = []

    if template == "Corporate":
        primary = colors.HexColor("#14213D")
        accent = colors.HexColor("#3156D3")
    elif template == "Modern":
        primary = colors.HexColor("#6C4AB6")
        accent = colors.HexColor("#A78BFA")
    elif template == "Minimal":
        primary = colors.HexColor("#333333")
        accent = colors.HexColor("#888888")
    else:
        primary = colors.HexColor("#3156D3")
        accent = colors.HexColor("#7C8FE8")

    title_style.textColor = primary
    heading_style.textColor = primary

    header_data = [
        [
            Paragraph(
                f"<b>{html.escape(company_name)}</b><br/>"
                f"{html.escape(company_address)}<br/>"
                f"{html.escape(company_phone)}<br/>"
                f"{html.escape(company_email)}<br/>"
                f"GST: {html.escape(company_gst or 'N/A')}",
                normal_style,
            ),
            Paragraph("INVOICE", title_style),
        ]
    ]

    header_table = Table(
        header_data,
        colWidths=[95 * mm, 75 * mm],
    )

    header_table.setStyle(
        TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ])
    )

    story.append(header_table)

    if logo_path and os.path.exists(logo_path):
        try:
            logo = Image(
                logo_path,
                width=35 * mm,
                height=20 * mm,
                kind="proportional",
            )
            story.append(logo)
        except Exception:
            pass

    story.append(
        HRFlowable(
            width="100%",
            thickness=1.5,
            color=accent,
            spaceAfter=15,
        )
    )

    story.append(Paragraph("BILL TO", heading_style))

    client_data = [
        [
            Paragraph(
                f"<b>{html.escape(client_name)}</b><br/>"
                f"{html.escape(client_email)}<br/>"
                f"{html.escape(client_phone or 'N/A')}",
                normal_style,
            ),
            Paragraph(
                f"<b>Invoice No:</b> {html.escape(str(invoice_no))}<br/>"
                f"<b>Invoice Date:</b> {invoice_date}<br/>"
                f"<b>Due Date:</b> {due_date}",
                normal_style,
            ),
        ]
    ]

    client_table = Table(
        client_data,
        colWidths=[95 * mm, 75 * mm],
    )

    client_table.setStyle(
        TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 15),
        ])
    )

    story.append(client_table)
    story.append(Spacer(1, 8))

    table_data = [
        ["Description", "Quantity", "Unit Price", "Total"]
    ]

    for product in products:
        table_data.append([
            product["name"],
            str(product["quantity"]),
            money(product["price"]),
            money(product["total"]),
        ])

    product_table = Table(
        table_data,
        colWidths=[82 * mm, 25 * mm, 30 * mm, 33 * mm],
        repeatRows=1,
    )

    product_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), primary),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#DDDDDD")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.white,
                colors.HexColor("#F5F7FB"),
            ]),
            ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ])
    )

    story.append(product_table)
    story.append(Spacer(1, 18))

    totals_data = [
        ["Subtotal", money(subtotal)],
        ["Tax", money(tax_amount)],
        ["Discount", f"-{money(discount_amount)}"],
        ["Grand Total", money(grand_total)],
    ]

    totals_table = Table(
        totals_data,
        colWidths=[40 * mm, 35 * mm],
        hAlign="RIGHT",
    )

    totals_table.setStyle(
        TableStyle([
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (-1, -2), "Helvetica"),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
            ("BACKGROUND", (0, -1), (-1, -1), primary),
            ("TEXTCOLOR", (0, -1), (-1, -1), colors.white),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ])
    )

    story.append(totals_table)
    story.append(Spacer(1, 35))

    story.append(
        Paragraph(
            "<b>Thank you for your business!</b>",
            ParagraphStyle(
                "Thanks",
                parent=styles["Normal"],
                alignment=1,
                fontSize=13,
                textColor=primary,
            ),
        )
    )

    story.append(Spacer(1, 8))

    story.append(
        Paragraph(
            "This invoice was generated using Invoxa.",
            ParagraphStyle(
                "Footer",
                parent=styles["Normal"],
                alignment=1,
                fontSize=8,
                textColor=colors.grey,
            ),
        )
    )

    doc.build(story)

    return pdf_path


# =========================================================
# STYLING
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: #F6F7FC;
}

section[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid #E8EAF2;
}

section[data-testid="stSidebar"] h1 {
    color: #3156D3;
    font-weight: 800;
}

h1, h2, h3 {
    color: #202B46;
    font-weight: 700;
}

div[data-testid="stMetric"] {
    background: white;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #E8EAF2;
    box-shadow: 0 3px 12px rgba(30, 45, 90, 0.04);
}

div.stButton > button {
    border-radius: 9px;
    font-weight: 600;
    border: 1px solid #DCE2F2;
}

div.stButton > button[kind="primary"] {
    background: linear-gradient(90deg, #3156D3, #7654C8);
    color: white;
    border: none;
}

div[data-testid="stForm"] {
    background: white;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #E8EAF2;
}

.invoxa-brand {
    font-size: 30px;
    font-weight: 800;
    letter-spacing: -1px;
    color: #3156D3;
}

.invoxa-tagline {
    color: #77809A;
    font-size: 12px;
    margin-top: -5px;
}

.page-subtitle {
    color: #788198;
    font-size: 14px;
    margin-top: -10px;
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# SIDEBAR AND NAVIGATION
# =========================================================

with st.sidebar:
    st.markdown(
        '<div class="invoxa-brand">invoxa.</div>'
        '<div class="invoxa-tagline">Smarter Invoicing. Simpler Business.</div>',
        unsafe_allow_html=True,
    )

    st.divider()

    page = st.radio(
        "NAVIGATION",
        [
            "Dashboard",
            "Create Invoice",
            "Invoice History",
        ],
        label_visibility="visible",
    )

    st.divider()

    st.caption("INTEGRATIONS")

    st.write(
        "☁️ Cloudinary: "
        + ("Connected" if CLOUDINARY_READY else "Not configured")
    )

    st.write(
        "💬 WhatsApp: "
        + ("Connected" if twilio_client else "Not configured")
    )

    st.divider()

    st.caption("Invoxa © 2026")


# =========================================================
# LOAD DATA
# =========================================================

df = load_database()
df = update_overdue_status(df)

if not df.empty:
    save_database(df)


# =========================================================
# DASHBOARD
# =========================================================

if page == "Dashboard":

    st.title("Dashboard")
    st.markdown(
        '<p class="page-subtitle">Your business overview at a glance.</p>',
        unsafe_allow_html=True,
    )

    if df.empty:
        st.info(
            "Welcome to Invoxa! You haven't created any invoices yet. "
            "Create your first invoice to see your business statistics."
        )

        if st.button("Create your first invoice", type="primary"):
            st.session_state["go_create"] = True
            st.rerun()

    else:
        total_invoices = len(df)
        total_revenue = df["Grand Total"].sum()
        total_paid = df["Amount Paid"].sum()
        total_pending = df["Remaining"].sum()

        paid_count = (df["Status"] == "Paid").sum()
        pending_count = (df["Remaining"] > 0).sum()
        overdue_count = (df["Status"] == "Overdue").sum()

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Total Invoices", total_invoices)
        c2.metric("Total Revenue", money(total_revenue))
        c3.metric("Amount Received", money(total_paid))
        c4.metric("Outstanding", money(total_pending))

        st.divider()

        left, right = st.columns(2)

        with left:
            st.subheader("Invoice Status")

            status_data = (
                df["Status"]
                .value_counts()
                .reset_index()
            )

            status_data.columns = ["Status", "Count"]

            fig = px.pie(
                status_data,
                names="Status",
                values="Count",
                hole=0.55,
            )

            st.plotly_chart(fig, use_container_width=True)

        with right:
            st.subheader("Revenue Overview")

            revenue_data = df.copy()
            revenue_data["Date"] = pd.to_datetime(
                revenue_data["Date"], errors="coerce"
            )

            revenue_data = revenue_data.dropna(subset=["Date"])

            if not revenue_data.empty:
                revenue_data["Month"] = (
                    revenue_data["Date"].dt.strftime("%b %Y")
                )

                monthly = (
                    revenue_data.groupby("Month")["Grand Total"]
                    .sum()
                    .reset_index()
                )

                fig = px.bar(
                    monthly,
                    x="Month",
                    y="Grand Total",
                    labels={"Grand Total": "Revenue"},
                )

                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No valid invoice dates available.")

        st.divider()

        st.subheader("Recent Invoices")

        recent = df.tail(5).iloc[::-1]

        st.dataframe(
            recent[
                [
                    "Invoice No",
                    "Client Name",
                    "Date",
                    "Grand Total",
                    "Remaining",
                    "Status",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

        st.divider()

        a, b, c = st.columns(3)

        a.metric("Paid Invoices", paid_count)
        b.metric("Pending Invoices", pending_count)
        c.metric("Overdue Invoices", overdue_count)


# =========================================================
# CREATE INVOICE
# =========================================================

elif page == "Create Invoice":

    st.title("Create New Invoice")
    st.markdown(
        '<p class="page-subtitle">Generate a professional invoice for your client.</p>',
        unsafe_allow_html=True,
    )

    with st.form("invoice_form"):

        st.subheader("Company Details")

        col1, col2 = st.columns(2)

        with col1:
            company_name = st.text_input(
                "Company Name *",
                placeholder="Your business name",
            )

            company_phone = st.text_input(
                "Company Phone *",
                placeholder="+91 XXXXX XXXXX",
            )

            company_email = st.text_input(
                "Company Email *",
            )

        with col2:
            company_address = st.text_area(
                "Company Address *",
            )

            company_gst = st.text_input(
                "GST Number",
                placeholder="Optional",
            )

            logo_file = st.file_uploader(
                "Company Logo",
                type=["png", "jpg", "jpeg"],
            )

        st.divider()

        st.subheader("Client Details")

        col1, col2 = st.columns(2)

        with col1:
            client_name = st.text_input("Client Name *")
            client_email = st.text_input("Client Email *")

        with col2:
            client_phone = st.text_input(
                "Client Phone",
                placeholder="+91 XXXXX XXXXX",
            )

        st.divider()

        st.subheader("Invoice Details")

        col1, col2, col3 = st.columns(3)

        with col1:
            invoice_no = st.text_input(
                "Invoice Number *",
                value=f"INV-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
            )

        with col2:
            invoice_date = st.date_input(
                "Invoice Date",
                value=date.today(),
            )

        with col3:
            due_date = st.date_input(
                "Due Date",
                value=date.today(),
            )

        st.divider()

        st.subheader("Products / Services")

        product_count = st.number_input(
            "Number of products or services",
            min_value=1,
            max_value=15,
            value=1,
            step=1,
        )

        products = []

        for i in range(int(product_count)):
            st.markdown(f"**Item {i + 1}**")

            col1, col2, col3 = st.columns([3, 1, 2])

            with col1:
                product_name = st.text_input(
                    "Description",
                    key=f"product_name_{i}",
                )

            with col2:
                quantity = st.number_input(
                    "Quantity",
                    min_value=1,
                    value=1,
                    key=f"quantity_{i}",
                )

            with col3:
                price = st.number_input(
                    "Unit Price (₹)",
                    min_value=0.0,
                    value=0.0,
                    step=100.0,
                    key=f"price_{i}",
                )

            products.append({
                "name": product_name,
                "quantity": quantity,
                "price": price,
                "total": quantity * price,
            })

        st.divider()

        st.subheader("Tax and Discount")

        col1, col2, col3 = st.columns(3)

        with col1:
            tax_percent = st.number_input(
                "Tax (%)",
                min_value=0.0,
                max_value=100.0,
                value=18.0,
            )

        with col2:
            discount_percent = st.number_input(
                "Discount (%)",
                min_value=0.0,
                max_value=100.0,
                value=0.0,
            )

        with col3:
            template = st.selectbox(
                "Invoice Template",
                ["Classic", "Corporate", "Modern", "Minimal"],
            )

        subtotal = sum(p["total"] for p in products)
        tax_amount = subtotal * tax_percent / 100
        discount_amount = subtotal * discount_percent / 100
        grand_total = subtotal + tax_amount - discount_amount

        st.divider()

        st.subheader("Invoice Summary")

        a, b, c, d = st.columns(4)

        a.metric("Subtotal", money(subtotal))
        b.metric("Tax", money(tax_amount))
        c.metric("Discount", money(discount_amount))
        d.metric("Grand Total", money(grand_total))

        submitted = st.form_submit_button(
            "Generate Invoice",
            type="primary",
            use_container_width=True,
        )

    if submitted:

        errors = []

        if not company_name.strip():
            errors.append("Enter your company name.")

        if not company_address.strip():
            errors.append("Enter your company address.")

        if not company_phone.strip():
            errors.append("Enter your company phone.")

        if not company_email.strip() or "@" not in company_email:
            errors.append("Enter a valid company email.")

        if not client_name.strip():
            errors.append("Enter the client's name.")

        if not client_email.strip() or "@" not in client_email:
            errors.append("Enter a valid client email.")

        if not invoice_no.strip():
            errors.append("Enter an invoice number.")

        if invoice_date > due_date:
            errors.append("Due date cannot be before invoice date.")

        if grand_total < 0:
            errors.append("Grand total cannot be negative.")

        if any(not p["name"].strip() for p in products):
            errors.append("Enter a description for every product.")

        if df["Invoice No"].astype(str).str.lower().eq(
            invoice_no.strip().lower()
        ).any():
            errors.append("This invoice number already exists.")

        if errors:
            for error in errors:
                st.error(error)

        else:
            logo_path = None

            if logo_file:
                logo_path = os.path.join(
                    PDF_DIR,
                    "company_logo_" + re.sub(
                        r"[^A-Za-z0-9_-]", "_", invoice_no
                    ) + ".png",
                )

                with open(logo_path, "wb") as f:
                    f.write(logo_file.getbuffer())

            pdf_path = create_pdf(
                invoice_no=invoice_no,
                company_name=company_name,
                company_address=company_address,
                company_phone=company_phone,
                company_email=company_email,
                company_gst=company_gst,
                client_name=client_name,
                client_email=client_email,
                client_phone=client_phone,
                invoice_date=invoice_date.strftime("%d-%m-%Y"),
                due_date=due_date.strftime("%d-%m-%Y"),
                products=products,
                subtotal=subtotal,
                tax_amount=tax_amount,
                discount_amount=discount_amount,
                grand_total=grand_total,
                template=template,
                logo_path=logo_path,
            )

            pdf_url = upload_pdf(pdf_path)

            new_record = {
                "Invoice No": invoice_no.strip(),
                "Client Name": client_name.strip(),
                "Client Email": client_email.strip(),
                "Client Phone": client_phone.strip(),
                "Date": invoice_date.isoformat(),
                "Due Date": due_date.isoformat(),
                "Subtotal": subtotal,
                "Tax": tax_amount,
                "Discount": discount_amount,
                "Grand Total": grand_total,
                "Amount Paid": 0.0,
                "Remaining": grand_total,
                "Status": (
                    "Overdue"
                    if due_date < date.today()
                    else "Pending"
                ),
                "PDF URL": pdf_url or "",
            }

            updated_df = pd.concat(
                [df, pd.DataFrame([new_record])],
                ignore_index=True,
            )

            save_database(updated_df)

            st.success("Your invoice has been generated successfully!")

            st.subheader("Download Invoice")

            with open(pdf_path, "rb") as pdf_file:
                st.download_button(
                    "Download PDF",
                    data=pdf_file,
                    file_name=f"{invoice_no}.pdf",
                    mime="application/pdf",
                    type="primary",
                )

            if pdf_url:
                st.markdown(
                    f"[Open hosted invoice PDF]({pdf_url})"
                )
            else:
                st.info(
                    "The PDF is available locally. Configure Cloudinary "
                    "to create a hosted link."
                )

            st.divider()

            if client_phone:
                if pdf_url:
                    if st.button("Send WhatsApp Notification"):
                        success, message = send_whatsapp(
                            client_phone,
                            invoice_no,
                            client_name,
                            grand_total,
                            pdf_url,
                        )

                        if success:
                            st.success(message)
                        else:
                            st.error(message)
                else:
                    st.info(
                        "WhatsApp sending requires a hosted PDF link. "
                        "Configure Cloudinary first."
                    )

            st.info(
                "Invoice saved. You can view it under Invoice History."
            )


# =========================================================
# INVOICE HISTORY
# =========================================================

elif page == "Invoice History":

    st.title("Invoice History")
    st.markdown(
        '<p class="page-subtitle">Manage invoices, payments and client records.</p>',
        unsafe_allow_html=True,
    )

    df = load_database()
    df = update_overdue_status(df)

    if not df.empty:
        save_database(df)

    if df.empty:

        st.info(
            "No invoices available yet. Create your first invoice "
            "to see it here."
        )

    else:

        # -------------------------------------------------
        # SEARCH AND FILTERS
        # -------------------------------------------------

        st.subheader("Search and Filter")

        col1, col2 = st.columns(2)

        with col1:
            search_text = st.text_input(
                "Search by invoice number or client name",
            )

        with col2:
            status_options = [
                "All",
                "Paid",
                "Pending",
                "Partial",
                "Overdue",
            ]

            selected_status = st.selectbox(
                "Filter by status",
                status_options,
            )

        filtered_df = df.copy()

        if search_text:
            search_text = search_text.lower()

            filtered_df = filtered_df[
                filtered_df["Invoice No"].astype(str).str.lower().str.contains(
                    search_text, na=False
                )
                |
                filtered_df["Client Name"].astype(str).str.lower().str.contains(
                    search_text, na=False
                )
            ]

        if selected_status != "All":
            filtered_df = filtered_df[
                filtered_df["Status"] == selected_status
            ]

        st.dataframe(
            filtered_df[
                [
                    "Invoice No",
                    "Client Name",
                    "Date",
                    "Due Date",
                    "Grand Total",
                    "Amount Paid",
                    "Remaining",
                    "Status",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

        st.divider()

        # -------------------------------------------------
        # EXPORTS
        # -------------------------------------------------

        st.subheader("Export Invoice Data")

        col1, col2 = st.columns(2)

        with col1:
            csv_data = filtered_df.to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download CSV",
                data=csv_data,
                file_name="invoxa_invoices.csv",
                mime="text/csv",
                use_container_width=True,
            )

        with col2:
            excel_buffer = io.BytesIO()

            try:
                with pd.ExcelWriter(
                    excel_buffer,
                    engine="openpyxl",
                ) as writer:
                    filtered_df.to_excel(
                        writer,
                        index=False,
                        sheet_name="Invoices",
                    )

                st.download_button(
                    "Download Excel",
                    data=excel_buffer.getvalue(),
                    file_name="invoxa_invoices.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )

            except ImportError:
                st.warning(
                    "Excel export needs openpyxl. Add openpyxl "
                    "to requirements.txt."
                )

        st.divider()

        # -------------------------------------------------
        # PAYMENT OVERVIEW
        # -------------------------------------------------

        st.subheader("Payment Overview")

        payment_invoice = st.selectbox(
            "Select Invoice",
            df["Invoice No"].astype(str).tolist(),
            key="payment_view",
        )

        selected_rows = df[
            df["Invoice No"].astype(str) == payment_invoice
        ]

        if not selected_rows.empty:

            selected = selected_rows.iloc[0]

            paid = float(selected["Amount Paid"])
            remaining = float(selected["Remaining"])
            total = float(selected["Grand Total"])

            c1, c2, c3 = st.columns(3)

            c1.metric("Total Amount", money(total))
            c2.metric("Paid", money(paid))
            c3.metric("Remaining", money(remaining))

            progress = paid / total if total > 0 else 0

            st.progress(min(max(progress, 0), 1))

            st.caption(f"{progress * 100:.1f}% paid")

            st.divider()

            # ---------------------------------------------
            # RECORD PAYMENT
            # ---------------------------------------------

            st.subheader("Record a Payment")

            with st.form("payment_form"):

                payment_amount = st.number_input(
                    "Payment Amount (₹)",
                    min_value=0.0,
                    max_value=max(remaining, 0.0),
                    value=0.0,
                    step=100.0,
                )

                payment_submit = st.form_submit_button(
                    "Update Payment",
                    type="primary",
                )

            if payment_submit:

                if payment_amount <= 0:
                    st.error("Enter a payment amount greater than zero.")

                elif payment_amount > remaining:
                    st.error("Payment cannot exceed the remaining amount.")

                else:
                    new_paid = paid + payment_amount
                    new_remaining = max(total - new_paid, 0)

                    df.loc[
                        df["Invoice No"].astype(str) == payment_invoice,
                        "Amount Paid"
                    ] = new_paid

                    df.loc[
                        df["Invoice No"].astype(str) == payment_invoice,
                        "Remaining"
                    ] = new_remaining

                    if new_remaining <= 0:
                        new_status = "Paid"
                    elif new_paid > 0:
                        new_status = "Partial"
                    else:
                        new_status = "Pending"

                    df.loc[
                        df["Invoice No"].astype(str) == payment_invoice,
                        "Status"
                    ] = new_status

                    save_database(df)

                    st.success("Payment updated successfully!")
                    st.rerun()

            st.divider()

            # ---------------------------------------------
            # INVOICE PDF
            # ---------------------------------------------

            st.subheader("Invoice PDF")

            pdf_url = str(selected.get("PDF URL", "")).strip()

            if pdf_url.startswith("https://"):
                st.markdown(
                    f"[Open Invoice PDF]({pdf_url})"
                )
            else:
                safe_name = re.sub(
                    r"[^A-Za-z0-9_-]",
                    "_",
                    payment_invoice,
                )

                local_pdf = os.path.join(
                    PDF_DIR,
                    f"{safe_name}.pdf",
                )

                if os.path.exists(local_pdf):
                    with open(local_pdf, "rb") as f:
                        st.download_button(
                            "Download Invoice PDF",
                            data=f,
                            file_name=f"{safe_name}.pdf",
                            mime="application/pdf",
                        )
                else:
                    st.info("No PDF file is available for this invoice.")

            st.divider()

            # ---------------------------------------------
            # EMAIL REMINDER
            # ---------------------------------------------

            st.subheader("Client Reminder")

            client_email = str(
                selected.get("Client Email", "")
            ).strip()

            if client_email and "@" in client_email:

                subject = urllib.parse.quote(
                    f"Payment reminder for invoice {payment_invoice}"
                )

                body = urllib.parse.quote(
                    f"Hello {selected['Client Name']},\n\n"
                    f"This is a reminder regarding invoice "
                    f"{payment_invoice}.\n"
                    f"Total amount: {money(total)}\n"
                    f"Amount paid: {money(paid)}\n"
                    f"Remaining amount: {money(remaining)}\n\n"
                    f"Please arrange the remaining payment.\n\n"
                    f"Thank you."
                )

                mailto = (
                    f"mailto:{client_email}"
                    f"?subject={subject}&body={body}"
                )

                st.markdown(
                    f"[Prepare Email Reminder]({mailto})"
                )

                st.caption(
                    "This opens your email application with a prepared "
                    "reminder. It does not send automatically."
                )

            else:
                st.info("No valid client email is available.")

            st.divider()

            # ---------------------------------------------
            # DUPLICATE INVOICE
            # ---------------------------------------------

            st.subheader("Duplicate Invoice")

            st.caption(
                "Create a copy of this invoice with a new invoice number."
            )

            if st.button("Duplicate Selected Invoice"):

                base_copy_no = f"{payment_invoice}_COPY"
                copy_no = base_copy_no
                counter = 1

                existing_numbers = (
                    df["Invoice No"].astype(str).tolist()
                )

                while copy_no in existing_numbers:
                    counter += 1
                    copy_no = f"{base_copy_no}_{counter}"

                duplicate = selected.copy()

                duplicate["Invoice No"] = copy_no
                duplicate["Date"] = date.today().isoformat()
                duplicate["Amount Paid"] = 0.0
                duplicate["Remaining"] = duplicate["Grand Total"]
                duplicate["Status"] = "Pending"
                duplicate["PDF URL"] = ""

                df = pd.concat(
                    [df, pd.DataFrame([duplicate])],
                    ignore_index=True,
                )

                save_database(df)

                st.success(
                    f"Invoice duplicated successfully. New number: {copy_no}"
                )

                st.rerun()
