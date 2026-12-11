from email import message
from fileinput import filename
import time
import streamlit as st
import pandas as pd
import os
import io
import urllib.parse
from reportlab.pdfgen import canvas
from datetime import datetime
import plotly.express as px
from reportlab.lib import colors
from reportlab.platypus import Table
from reportlab.platypus import TableStyle
import cloudinary
import cloudinary.uploader
from twilio.rest import Client
from dotenv import load_dotenv
import os

# -------------------------
# Page setup and visual theme
# -------------------------
st.set_page_config(
    page_title="Invoxa | Invoice Management",
    page_icon="🧾",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
:root { --ink:#17233c; --muted:#718096; --blue:#4263eb; --line:#e8edf5; --canvas:#f5f7fb; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:var(--canvas); color:var(--ink); }
[data-testid="stHeader"] { background:rgba(245,247,251,.88); }
.block-container { max-width:1440px; padding-top:2rem; padding-bottom:3rem; }
section[data-testid="stSidebar"] { background:#111c33; border-right:1px solid #26344f; }
section[data-testid="stSidebar"] * { color:#edf2ff !important; }
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { color:#b9c5dc !important; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label { padding:10px 12px; border-radius:10px; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background:#263653; }
section[data-testid="stSidebar"] hr { border-color:#2a3852; }
h1 { font-weight:800 !important; letter-spacing:-.8px; color:#17233c !important; }
h2, h3 { color:#17233c !important; font-weight:700 !important; letter-spacing:-.3px; }
p, label { color:#526078; }
[data-testid="stMetric"] { background:#fff; border:1px solid var(--line); padding:18px 20px; border-radius:16px; box-shadow:0 4px 16px rgba(27,45,82,.04); }
[data-testid="stMetricLabel"] p { color:#718096 !important; font-size:.83rem; font-weight:600; }
[data-testid="stMetricValue"] { color:#17233c; font-weight:800; }
[data-testid="stVerticalBlockBorderWrapper"] { background:#fff; border:1px solid var(--line); border-radius:16px; box-shadow:0 4px 18px rgba(27,45,82,.035); }
/* Primary actions and download buttons */
.stButton > button, .stDownloadButton > button, .stLinkButton > a {
    border: 1px solid rgba(255,255,255,.16) !important;
    border-radius: 13px !important;
    background: linear-gradient(135deg, #4263eb 0%, #6548d8 100%) !important;
    color: #ffffff !important;
    font-weight: 700 !important;
    letter-spacing: .15px;
    padding: .72rem 1.15rem !important;
    box-shadow: 0 6px 16px rgba(66,99,235,.22);
    transition: transform .18s ease, box-shadow .18s ease, background .18s ease;
}
/* Streamlit wraps button labels in inner elements; force every part to white. */
.stButton > button *, .stDownloadButton > button *, .stLinkButton > a * {
    color: #ffffff !important;
    fill: #ffffff !important;
    opacity: 1 !important;
}
.stButton > button:hover, .stDownloadButton > button:hover, .stLinkButton > a:hover {
    background: linear-gradient(135deg, #3454d1 0%, #5638c4 100%) !important;
    color: #ffffff !important;
    transform: translateY(-2px);
    box-shadow: 0 9px 22px rgba(66,99,235,.30);
}
.stButton > button:active, .stDownloadButton > button:active, .stLinkButton > a:active {
    transform: translateY(0);
    box-shadow: 0 3px 9px rgba(66,99,235,.22);
}
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible, .stLinkButton > a:focus-visible {
    outline: 3px solid rgba(66,99,235,.28) !important;
    outline-offset: 2px;
}
.stTextInput input, .stTextArea textarea, .stNumberInput input, [data-baseweb="select"] > div { border-radius:10px; border-color:#dce3ef; background:#fff; }
[data-testid="stDataFrame"], [data-testid="stTable"] { border:1px solid var(--line); border-radius:12px; overflow:hidden; }
[data-testid="stPlotlyChart"] { background:#fff; border:1px solid var(--line); border-radius:16px; padding:12px; }
[data-testid="stFileUploader"] { background:#f9faff; border:1px dashed #b8c6e8; border-radius:12px; padding:8px; }
hr { border-color:var(--line); }
.ledger-brand { padding:8px 4px 22px; }
.ledger-brand-mark { display:inline-flex; width:42px; height:42px; border-radius:13px; background:#4263eb; align-items:center; justify-content:center; font-size:22px; margin-bottom:10px; }
.ledger-brand-name { color:#fff; font-size:21px; font-weight:800; letter-spacing:-.5px; }
.ledger-brand-sub { color:#b9c5dc; font-size:11px; font-weight:500; letter-spacing:.35px; line-height:1.55; text-transform:none; margin-top:6px; }
.page-kicker { color:#4263eb; font-size:12px; font-weight:800; letter-spacing:1.7px; text-transform:uppercase; margin-bottom:5px; }
.page-subtitle { color:#718096; margin-top:-8px; margin-bottom:24px; }
div[data-testid="stAlert"] { border-radius:12px; }
</style>
""", unsafe_allow_html=True)

load_dotenv()

# Optional integrations: the core invoice app works even when API credentials
# are not configured. Keep credentials in a local .env file (never commit it).
CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME", "").strip()
CLOUDINARY_API_KEY = os.getenv("CLOUDINARY_API_KEY", "").strip()
CLOUDINARY_API_SECRET = os.getenv("CLOUDINARY_API_SECRET", "").strip()
CLOUDINARY_READY = all((CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET))

if CLOUDINARY_READY:
    cloudinary.config(
        cloud_name=CLOUDINARY_CLOUD_NAME,
        api_key=CLOUDINARY_API_KEY,
        api_secret=CLOUDINARY_API_SECRET,
        secure=True,
    )

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER", "").strip()
TWILIO_READY = bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_WHATSAPP_NUMBER)
twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN) if TWILIO_READY else None



# Keep navigation in Session State so it survives every widget-triggered rerun.
if "page_nav" not in st.session_state:
    st.session_state["page_nav"] = "Dashboard"

def navigate_to(page_name):
    st.session_state["page_nav"] = page_name

with st.sidebar:
    st.markdown("""
    <div class="ledger-brand">
      <div class="ledger-brand-mark">▤</div>
      <div class="ledger-brand-name">Invoxa</div>
      <div class="ledger-brand-sub">Smarter Invoicing.<br>Simpler Business.</div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("<div style='color:#8fa0bd;font-size:11px;font-weight:700;letter-spacing:1.4px;margin:8px 0;'>WORKSPACE</div>", unsafe_allow_html=True)
    page = st.radio(
        "Navigation",
        ["Dashboard", "Create Invoice", "Invoice History"],
        key="page_nav",
        label_visibility="collapsed",
    )
    st.markdown("<hr>", unsafe_allow_html=True)
    st.markdown("<div style='color:#9eacc5;font-size:12px;line-height:1.7;'>Manage billing, track payments and keep your business moving.</div>", unsafe_allow_html=True)

os.makedirs("database", exist_ok=True)
os.makedirs("pdfs", exist_ok=True)


def create_pdf(
    invoice_no,
    client_name,
    invoice_date,
    products,
    grand_total,
    company_name,
    company_address,
    company_phone,
    company_email,
    company_gst,    
    logo,
    template,
):
    
    filename = f"pdfs/{invoice_no}.pdf"

    c = canvas.Canvas(filename)

    if template == "Classic":

        c.setFillColor(colors.black)

        c.setFont(
        "Helvetica-Bold",
        24
        )

    elif template == "Corporate":

        c.setFillColor(colors.darkblue)

        c.setFont(
        "Helvetica-Bold",
        26
        )

    elif template == "Modern":

        c.setFillColor(colors.teal)

        c.setFont(
        "Helvetica-Bold",
        26
    )

    elif template == "Minimal":

        c.setFillColor(colors.grey)

        c.setFont(
        "Helvetica",
        22
    )

    c.drawCentredString(
    300,
    780,
    "INVOICE"
)
    c.setFont(
    "Helvetica-Bold",
    16
)

    c.drawString(
    50,
    740,
    company_name
)

    c.setFont(
    "Helvetica",
    10
)

    c.drawString(
    50,
    720,
    company_address
)

    c.drawString(
    50,
    700,
    f"Phone : {company_phone}"
)

    c.drawString(
    50,
    680,
    f"Email : {company_email}"
)

    c.drawString(
    50,
    660,
    f"GST No : {company_gst}"
)
    c.line(
    30,
    620,
    570,
    620
)
    if template == "Classic":

     c.setStrokeColor(colors.black)
     c.setLineWidth(2)
    elif template == "Corporate":

     c.setStrokeColor(colors.darkblue)
     c.setLineWidth(3)
    elif template == "Modern":

       c.setStrokeColor(colors.teal)
       c.setLineWidth(4)
    else:

     c.setStrokeColor(colors.grey)
     c.setLineWidth(1)
    c.line(
    50,
    760,
    550,
    760
)

    c.setFont(
        "Helvetica",
        12
    )

    c.drawString(
        50,
        630,
        f"Invoice: {invoice_no}"
    )

    c.drawString(
        50,
        610,
        f"Client: {client_name}"
    )

    c.drawString(
        50,
        590,
        f"Date: {invoice_date}"
    )       
    # =====================
    # PRODUCT TABLE
    # =====================

    table_data = [
    [
        "Product",
        "Qty",
        "Price",
        "Total"
    ]
    ]

    for item in products:

        row_total = (
        item["qty"]
        *
        item["price"]
     )

        table_data.append([

        item["name"],

        str(
            item["qty"]
        ),

        f"Rs {item['price']}",

        f"Rs {row_total}"

    ])


    table = Table(

    table_data,

    colWidths=[
        180,
        80,
        100,
        120
    ]

    )

    

    

    if template == "Classic":
        header_color = colors.lightgrey

    elif template == "Corporate":
        header_color = colors.darkblue

    elif template == "Modern":
        header_color = colors.teal

    else:
        header_color = colors.darkgrey
    table.setStyle(

    TableStyle([

        (
            "BACKGROUND",
            (0,0),
            (-1,0),
            header_color
        ),

        (
            "TEXTCOLOR",
            (0,0),
            (-1,0),
            colors.white
        ),

        (
            "GRID",
            (0,0),
            (-1,-1),
            1,
            colors.black
        ),

        (
            "ALIGN",
            (0,0),
            (-1,-1),
            "CENTER"
        ),

        (
            "FONTNAME",
            (0,0),
            (-1,0),
            "Helvetica-Bold"
        )

    ])

)


    table.wrapOn(
    c,
    100,
    100
    )

    table.drawOn(
    c,
    60,
    400
    )   

    c.setFont(
    "Helvetica-Bold",
    14)
    c.drawRightString(

                    500,

                    420,

                    f"Grand Total: Rs {grand_total}"

                )


                # =====================
                # THANK YOU
                # =====================
    c.line(
                    100,
                    350,
                    500,
                    350
                )

    c.setFont(
                    "Helvetica-Bold",
                    18
                )

    c.drawCentredString(
                    300,
                    320,
                    "Thank You!"
                )


                # =====================
                # LOGO
                # =====================

    if logo:

        logo_path = f"pdfs/{logo.name}"

        with open(logo_path, "wb") as f:
            f.write(logo.getbuffer())

        c.drawImage(
        logo_path,
        240,
        180,
        width=120,
        height=80,
        mask="auto"
    )

    c.save()
    return filename
def upload_pdf(pdf_path):
    """Upload a PDF to Cloudinary when configured; otherwise keep it local."""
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
        # Do not stop invoice creation if the optional cloud service is down.
        st.warning(f"Cloudinary upload was skipped: {exc}")
        return None


def send_whatsapp(phone, client_name, invoice_no, grand_total, pdf_url):
    """Send a WhatsApp message only when Twilio is configured correctly."""
    if not TWILIO_READY or twilio_client is None:
        st.info("WhatsApp notification was skipped: Twilio credentials are not configured.")
        return None

    if not pdf_url:
        st.info("WhatsApp notification was skipped because there is no public PDF link.")
        return None

    # Twilio requires both sender and recipient to use the WhatsApp channel.
    from_number = TWILIO_WHATSAPP_NUMBER.strip()
    if not from_number.startswith("whatsapp:"):
        from_number = f"whatsapp:{from_number}"

    recipient = str(phone or "").strip().replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    if recipient.startswith("whatsapp:"):
        recipient = recipient[len("whatsapp:"):]
    if not recipient:
        st.warning("WhatsApp notification was skipped: customer phone number is empty.")
        return None
    if not recipient.startswith("+"):
        # Assume an unprefixed 10-digit number is an Indian mobile number.
        digits = "".join(ch for ch in recipient if ch.isdigit())
        recipient = f"+91{digits}" if len(digits) == 10 else f"+{digits}"
    to_number = f"whatsapp:{recipient}"

    if not from_number.startswith("whatsapp:+"):
        st.warning("WhatsApp sender must be configured as whatsapp:+<countrycode><number> in .env.")
        return None

    try:
        message = twilio_client.messages.create(
            from_=from_number,
            to=to_number,
            body=(
                f"Hello {client_name},\n\n"
                "Your invoice has been generated successfully.\n\n"
                f"Invoice Number: {invoice_no}\n"
                f"Grand Total: ₹{grand_total:.2f}\n\n"
                f"Download Invoice: {pdf_url}"
            ),
        )
        return message.sid
    except Exception as exc:
        st.warning(f"WhatsApp notification could not be sent: {exc}")
        return None

if page == "Dashboard":
    st.markdown('<div class="page-kicker">OVERVIEW</div>', unsafe_allow_html=True)
    st.title("Good to see you 👋")
    st.markdown('<div class="page-subtitle">Here is a snapshot of your invoicing activity.</div>', unsafe_allow_html=True)
    dashboard_file = "database/invoices.csv"
    if os.path.exists(dashboard_file):
        dash = pd.read_csv(dashboard_file)
    else:
        dash = pd.DataFrame()
    if not dash.empty:
        total_count = len(dash)
        total_revenue = pd.to_numeric(dash.get("Grand Total", 0), errors="coerce").fillna(0).sum()
        paid_count = int((dash.get("Status", pd.Series(dtype=str)) == "Paid").sum())
        pending_count = int((dash.get("Status", pd.Series(dtype=str)).isin(["Pending", "Partial", "Overdue"])).sum())
    else:
        total_count, total_revenue, paid_count, pending_count = 0, 0, 0, 0
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total invoices", f"{total_count:,}", "All records")
    m2.metric("Invoice value", f"₹{total_revenue:,.0f}", "Total billed")
    m3.metric("Paid invoices", f"{paid_count:,}", "Successfully paid")
    m4.metric("Needs attention", f"{pending_count:,}", "Pending / partial / overdue")
    st.markdown("### Quick actions")
    q1, q2 = st.columns(2)
    with q1:
        with st.container(border=True):
            st.markdown("#### ✨ Create a new invoice")
            st.write("Add customer and product details, generate a PDF and share it.")
            st.button(
                "Create invoice →",
                key="dash_create",
                use_container_width=True,
                on_click=navigate_to,
                args=("Create Invoice",),
            )
    with q2:
        with st.container(border=True):
            st.markdown("#### 📊 Review invoice history")
            st.write("Search invoices, monitor payment status and explore analytics.")
            st.button(
                "View history →",
                key="dash_history",
                use_container_width=True,
                on_click=navigate_to,
                args=("Invoice History",),
            )
    if not dash.empty:
        st.markdown("### Recent invoices")
        st.dataframe(dash.tail(8).iloc[::-1], use_container_width=True, hide_index=True)
    else:
        st.info("No invoices yet. Create your first invoice to see your business overview here.")

elif page == "Create Invoice":
   
    st.markdown('<div class="page-kicker">BILLING WORKSPACE</div>', unsafe_allow_html=True)
    st.title("Create an invoice")
    st.markdown('<div class="page-subtitle">Build a professional invoice and share it with your customer.</div>', unsafe_allow_html=True)

    # =========================
    # Client Details
    # =========================

    st.markdown("### 01 · Customer details")
    logo = st.file_uploader(
    "Upload Company Logo",
    type=[
        "png",
        "jpg",
        "jpeg"
    ]
    )
    

    invoice_no = st.text_input("Invoice Number")
    client_name = st.text_input("Client Name")
    client_email = st.text_input("Client Email")
    client_phone = st.text_input(
    "Client WhatsApp Number",
    placeholder="+91XXXXXXXXXX"
)
    invoice_date = st.date_input("Invoice Date")
    # =========================
# COMPANY DETAILS
# =========================

    st.markdown("### 02 · Your business details")

    company_name = st.text_input(
    "Company Name"
    )

    company_address = st.text_area(
    "Company Address"
    )

    company_phone = st.text_input(
    "Company Phone"
    )

    company_email = st.text_input(
    "Company Email"
    )

    company_gst = st.text_input(
    "GST Number"
    )

    # =========================
    # Product Details
    # =========================

    st.markdown("### 03 · Line items")

    num_products = st.number_input(
        "Number of Products",
        min_value=1,
        value=1,
        step=1
    )

    products = []

    for i in range(num_products):

        st.subheader(f"Item {i + 1}")

        product_name = st.text_input(
            f"Product Name {i + 1}",
            key=f"product_{i}"
        )

        quantity = st.number_input(
            f"Quantity {i + 1}",
            min_value=1,
            value=1,
            key=f"qty_{i}"
        )

        price = st.number_input(
            f"Price {i + 1}",
            min_value=0.0,
            value=0.0,
            key=f"price_{i}"
        )

        products.append({
            "name": product_name,
            "qty": quantity,
            "price": price
        })

    # =========================
    # Tax & Discount
    # =========================

    tax_percent = st.number_input(
        "Tax %",
        min_value=0.0,
        value=18.0
    )

    discount_percent = st.number_input(
        "Discount %",
        min_value=0.0,
        value=0.0
    )

    # =========================
    # Calculations
    # =========================

    subtotal = 0

    for item in products:
        subtotal += item["qty"] * item["price"]

    tax_amount = subtotal * tax_percent / 100

    discount_amount = subtotal * discount_percent / 100

    grand_total = subtotal + tax_amount - discount_amount

    # =========================
    # Invoice Summary
    # =========================
    template = st.selectbox(
    "Choose Invoice Template",
    [
        "Classic",
        "Corporate",
        "Modern",
        "Minimal"
    ]
)

    st.markdown("### 04 · Review & generate")

    generate = st.button(
        "📄 Generate Invoice",
        use_container_width=True
    )

    if generate:
        if company_name == "":
            st.error("Enter Company Name")
            st.stop()

        if company_address == "":
             st.error("Enter Company Address")
             st.stop()
 
        if company_phone == "":
            st.error("Enter Company Phone")
            st.stop()

        if company_email == "":
            st.error("Enter Company Email")
            st.stop()

        # Validation

        if invoice_no == "":
            st.error("Enter Invoice Number")
            st.stop()

        if client_name == "":
            st.error("Enter Client Name")
            st.stop()

        if client_email == "":
            st.error("Enter Client Email")
            st.stop()

        if "@" not in client_email:
            st.error("Invalid Email")
            st.stop()

        for item in products:

            if item["name"] == "":
                st.error("Enter Product Name")
                st.stop()

        csv_file = "database/invoices.csv"

        if os.path.exists(csv_file):

            old_data = pd.read_csv(csv_file)

            if invoice_no in old_data[
                "Invoice No"
            ].astype(str).values:

                st.error(
                    "Invoice Number Already Exists"
                )

                st.stop()

        

        st.header("Invoice Preview")

        st.write(f"Invoice Number: {invoice_no}")
        st.write(f"Client Name: {client_name}")
        st.write(f"Client Email: {client_email}")
        st.write(f"Invoice Date: {invoice_date}")

        invoice_data = []

        for item in products:

            total = (
                item["qty"]
                *
                item["price"]
            )

            invoice_data.append(
                {
                    "Product": item["name"],
                    "Quantity": item["qty"],
                    "Price": item["price"],
                    "Total": total
                }
            )

        df_preview = pd.DataFrame(
            invoice_data
        )

        st.table(
            df_preview
        )

        st.write(
            f"Grand Total : ₹{grand_total:.2f}"
        )

        # =========================
        # Generate PDF
        # =========================

        pdf = create_pdf(
               invoice_no,
                client_name,
                invoice_date,
                products,
                grand_total,
                company_name,
                company_address,
                company_phone,
                company_email,
                company_gst,
                logo,
                template
            )
        st.write("PDF Path:", pdf)

        st.write(
    "Exists:",
    os.path.exists(pdf)
        )

        st.write(
    "Size:",
    os.path.getsize(pdf)
)
        

        # Keep local PDF generation/download available even if cloud integrations
        # are not configured or a third-party API is temporarily unavailable.
        pdf_url = upload_pdf(pdf)
        if pdf_url:
            st.success("PDF uploaded to Cloudinary successfully!")
            st.markdown(f"[Open hosted PDF]({pdf_url})")
            sid = send_whatsapp(
                client_phone,
                client_name,
                invoice_no,
                grand_total,
                pdf_url,
            )
            if sid:
                st.success("WhatsApp notification sent successfully!")
        else:
            st.info("PDF saved locally. Cloudinary is not configured or the upload was unavailable; local download is still available below.")
        with open(
            pdf,
            "rb"
        ) as file:

            st.download_button(
                "⬇ Download PDF",
                file,
                file_name=f"{invoice_no}.pdf"
            )



        invoice_record = {

            "Invoice No": invoice_no,

            "Client Name": client_name,

            "Client Email": client_email,

            "Date": str(invoice_date),

            "Subtotal": subtotal,

            "Tax": tax_amount,

            "Discount": discount_amount,

            "Grand Total": grand_total,

            "Amount Paid": 0,

            "Remaining": grand_total,

            "Status": "Pending"
        }

        new_invoice = pd.DataFrame(
            [invoice_record]
        )
        csv_file = "database/invoices.csv"

        if os.path.exists(csv_file):

            old_data = pd.read_csv(
                csv_file
            )

            updated = pd.concat(
                [
                    old_data,
                    new_invoice
                ],
                ignore_index=True
            )

            updated.to_csv(
                csv_file,
                index=False
            )

        else:

            new_invoice.to_csv(
                csv_file,
                index=False
            )
        st.success(
        "Invoice Saved Successfully!"
         )
        
    
elif page == "Invoice History":

    st.markdown('<div class="page-kicker">RECORDS & ANALYTICS</div>', unsafe_allow_html=True)
    st.title("Invoice history")
    st.markdown('<div class="page-subtitle">Track payments, review performance and manage every invoice.</div>', unsafe_allow_html=True)

    csv_file = "database/invoices.csv"

    if os.path.exists(csv_file):

        df = pd.read_csv(
            csv_file
        )

    else:

        df = pd.DataFrame()

    if "Remaining" not in df.columns:

        df["Remaining"] = df["Grand Total"]

    df.to_csv(
        csv_file,
        index=False
    )

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:

        st.metric(
            "Total Invoices",
            len(df)
        )

        st.metric(
            "Overdue",
            len(
                df[
                    df["Status"]
                    ==
                    "Overdue"
                ]
            )
        )

    with col2:

        paid = len(
            df[
                df["Status"]
                ==
                "Paid"
            ]
        )

        st.metric(
            "Paid",
            paid
        )

    with col3:

        partial = len(
            df[
                df["Status"]
                ==
                "Partial"
            ]
        )

        st.metric(
            "Partial",
            partial
        )

    with col4:

        pending = len(
            df[
                df["Status"]
                ==
                "Pending"
            ]
        )

        st.metric(
            "Pending",
            pending
        )

    with col5:

        revenue = df[
            "Grand Total"
        ].sum()

        st.metric(
            "Revenue",
            f"₹{revenue:,.0f}"
        )

    search = st.text_input(
        "Search Client"
    )

    filter_status = st.selectbox(
        "Filter By Status",
        [
            "All",
            "Pending",
            "Paid",
            "Overdue"
        ]
    )

    filtered_df = df.copy()

    if search:

        filtered_df = filtered_df[
            filtered_df[
                "Client Name"
            ].str.contains(
                search,
                case=False,
                na=False
            )
        ]

    if filter_status != "All":

        filtered_df = filtered_df[
            filtered_df[
                "Status"
            ] == filter_status
        ]
    st.subheader(
    "Filter By Date"
    )

    start_date = st.date_input(
        "Start Date"
    )

    end_date = st.date_input(
        "End Date"
    )
    filtered_df["Date"] = pd.to_datetime(
    filtered_df["Date"]
    )
    filtered_df = filtered_df[

    (
        filtered_df["Date"]

        >=

        pd.to_datetime(
            start_date
        )

    )

    &

    (

        filtered_df["Date"]

        <=

        pd.to_datetime(
            end_date
        )

    )

]
    st.metric(

    "Filtered Revenue",

    f"₹{filtered_df['Grand Total'].sum():,.0f}"

)
    st.dataframe(
    filtered_df
) 
    st.markdown("### 📊 Invoice analytics")

    chart_df = (
            
            df.groupby(
                "Status",
                as_index=False
            )[
                "Grand Total"
            ]
            .sum()
        )

    fig = px.bar(

            chart_df,

            x="Status",

            y="Grand Total",

            title="Revenue by Invoice Status",

            color="Status",

            text="Grand Total"
        )

    fig.update_layout(

            xaxis_title="Invoice Status",

            yaxis_title="Revenue (₹)",

            height=500,

            title_x=0.5
        )

    fig.update_traces(

            textposition="outside"
        )

    st.plotly_chart(

            fig,

            use_container_width=True
        )
        

        # ====================
        # Analytics
        # ====================

    
    st.subheader(
        "Invoice Distribution"
    )

    pie = px.pie(

    df,

        names="Status",

        title="Invoices by Status"
    )

    st.plotly_chart(
        pie,
        use_container_width=True
    )
    status_count = (
    df["Status"]
    .value_counts()
    )

    st.subheader(
            "Invoice Distribution"
        )

    st.dataframe(
            status_count
        )

    st.subheader(
                "Payment Overview"
            )

    payment_invoice = st.selectbox(
            "Select Invoice",
            df["Invoice No"],
            key="payment_view"
        )

    selected = df[
        df["Invoice No"]
        ==
        payment_invoice
    ].iloc[0]

    c1, c2, c3 = st.columns(3)

    paid = selected.get(
        "Amount Paid",
        0
    )

    with c1:

        st.metric(
            "Paid",
            f"₹{paid}"
        )
            

        with c2:
            st.metric(
                "Remaining",
                f"₹{selected['Remaining']}"
            )

        with c3:
            
                percent = (
        selected["Amount Paid"]
        /
        selected["Grand Total"]
        ) * 100

        st.metric(
                "Progress",
                f"{percent:.0f}%"
            )

        st.progress(
            percent / 100
        )

        st.subheader(
            "Export Data"
        )

        excel_file = io.BytesIO()

        with pd.ExcelWriter(
            excel_file,
            engine="openpyxl"
        ) as writer:

            df.to_excel(
                writer,
                index=False,
                sheet_name="Invoices"
            )

        excel_file.seek(0)

        st.download_button(
            label="⬇ Download Excel",
            data=excel_file,
            file_name="invoices.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

        csv = df.to_csv(
            index=False
        )

        st.download_button(
            "⬇ Download CSV",
            csv,
            "invoices.csv"
        )

    st.subheader(
        "Update Payment Status"
    )

    st.subheader(
        "Partial Payment"
    )

    payment_invoice = st.selectbox(
        "Select Invoice For Payment",
        df["Invoice No"],
        key="payment"
    )

    paid_amount = st.number_input(
        "Enter Amount Paid",
        min_value=0.0,
        value=0.0
    )

    if st.button("Record Payment"):

        idx = df[
            df["Invoice No"] == payment_invoice
        ].index[0]

        total = df.loc[
            idx,
            "Grand Total"
        ]

        remaining = total - paid_amount

        df.loc[
            idx,
            "Amount Paid"
        ] += paid_amount

        df.loc[
            idx,
            "Remaining"
        ] -= paid_amount

        remaining = df.loc[
            idx,
            "Remaining"
        ]

        if remaining <= 0:

            df.loc[
                idx,
                "Status"
            ] = "Paid"

        else:

            df.loc[
                idx,
                "Status"
            ] = "Partial"

        df.to_csv(
            "database/invoices.csv",
            index=False
        )

        st.success(
            "Payment Recorded!"
        )

    selected_invoice = st.selectbox(
        "Select Invoice",
        df["Invoice No"]
    )

    new_status = st.selectbox(
        "Select Status",
        [
            "Pending",
            "Paid",
            "Overdue"
        ]
    )

    if st.button(
        "Update Status"
    ):

        df.loc[
            df["Invoice No"] == selected_invoice,
            "Status"
        ] = new_status

        df.to_csv(
            "database/invoices.csv",
            index=False
        )

        st.success(
            "Status Updated!"
        )

    # =========================
    # Reminder Email
    # =========================

    st.subheader(
        "Send Reminder Email"
    )

    email_invoice = st.selectbox(
        "Choose Invoice",
        df["Invoice No"],
        key="email"
    )

    if st.button(
        "Send Email Reminder"
    ):

        selected = df[
            df["Invoice No"]
            == email_invoice
        ].iloc[0]

        email = selected[
            "Client Email"
        ]

        total = selected[
            "Remaining"
        ]

        subject = urllib.parse.quote(
            "Invoice Payment Reminder"
        )

        body = urllib.parse.quote(
            f"""
Hello,

This is a reminder regarding your invoice.

Invoice Number:
{email_invoice}

Remaining Amount:
₹{total}

Please complete payment.

Thank you.
"""
        )

        mail_link = (
            "https://mail.google.com/mail/"
            "?view=cm"
            "&fs=1"
            f"&to={email}"
            f"&su={subject}"
            f"&body={body}"
        )

        st.link_button(
            "📩 Open Email App",
            mail_link
        )

    # =========================
    # Duplicate Invoice
    # =========================

    st.subheader(
        "Duplicate Invoice"
    )

    duplicate_invoice = st.selectbox(
        "Choose Invoice",
        df["Invoice No"],
        key="duplicate"
    )

    if st.button(
        "Duplicate Invoice"
    ):

        copied = df[
            df["Invoice No"]
            == duplicate_invoice
        ].copy()

        copied["Invoice No"] = (
            copied["Invoice No"]
            .astype(str)
            + "_COPY"
        )

        copied["Status"] = "Pending"

        updated = pd.concat(
            [df, copied],
            ignore_index=True
        )

        updated.to_csv(
            "database/invoices.csv",
            index=False
        )

        st.success(
            "Invoice Duplicated!"
        )
df = pd.read_csv(
    "database/invoices.csv"
)
df["Date"] = pd.to_datetime(
    df["Date"]
)
today = pd.Timestamp.today()

mask = (
    (df["Date"] < today)
    &
    (
        df["Status"]
        !=
        "Paid"
    )
)

df.loc[
    mask,
    "Status"
] = "Overdue"
df.to_csv(
    "database/invoices.csv",
    index=False
)