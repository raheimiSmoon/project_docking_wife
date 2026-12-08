import hashlib
import os
import secrets
import smtplib
import sqlite3
from email.message import EmailMessage
import streamlit as st

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="NSB Biotools", layout="wide")

# Hide hover fullscreen buttons on parent elements
st.markdown(
    """
    <style>
    [data-testid="StyledFullScreenButton"],
    [data-testid="stElementToolbarButton"],
    [data-testid="stElementToolbar"] {
        display: none !important;
    }
    iframe {
        border: none !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- CONFIGURATION ---
EMBED_PARAMS = "?embed=true&embed_options=show_toolbar:false,show_footer:false,show_colored_line:false"

APP_1_NAME = "FarizahHanim 3D Molecular Viewer"
APP_1_URL = f"https://projectdockingwife-hbpuxhv6x83rehy798skky.streamlit.app/{EMBED_PARAMS}"
APP_1_COST = 1

APP_2_NAME = "Autodocks Application"
APP_2_URL = f"https://projectdockingwife-d3ixmb8ce5hnhpacv7emif.streamlit.app/{EMBED_PARAMS}"
APP_2_COST = 1

DB_FILE = "users.db"
DEFAULT_CREDITS = 5


# --- SAFE SECRET LOADER ---
def get_config(key: str, default: str) -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return os.environ.get(key, default)


APP_BASE_URL = get_config("APP_BASE_URL", "http://localhost:8501").rstrip("/")
ADMIN_EMAIL = get_config("ADMIN_EMAIL", "raheimi.spirit@gmail.com")
SMTP_SERVER = get_config("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(get_config("SMTP_PORT", "587"))
SMTP_USER = get_config("SMTP_USER", "")
SMTP_PASSWORD = get_config("SMTP_PASSWORD", "")


# --- EMAIL HELPER FUNCTIONS ---
def send_email(to_email: str, subject: str, body: str) -> tuple[bool, str]:
    """Sends an email via SMTP. Returns (success, error_message)."""
    if not SMTP_USER or not SMTP_PASSWORD:
        return False, "SMTP_USER or SMTP_PASSWORD is not configured in Streamlit Secrets."
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = SMTP_USER
        msg["To"] = to_email
        msg.set_content(body)

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)
        return True, ""
    except Exception as e:
        return False, str(e)


def notify_admin_new_signup(email: str, full_name: str, organization: str, token: str):
    approve_link = f"{APP_BASE_URL}/?approve_token={token}"
    subject = f"[NSB Biotools] New Access Request: {full_name}"
    body = (
        f"A new user has requested access to NSB Biotools:\n\n"
        f"Full Name: {full_name}\n"
        f"Email: {email}\n"
        f"Organization: {organization}\n\n"
        f"Click the link below to approve this user and automatically send them their access email:\n"
        f"{approve_link}\n\n"
        f"You can also manage or reject this request inside the Admin Panel."
    )
    return send_email(ADMIN_EMAIL, subject, body)


def notify_user_approved(email: str, full_name: str):
    subject = "Your NSB Biotools Account Has Been Approved"
    body = (
        f"Hello {full_name},\n\n"
        f"Your registration request for NSB Biotools has been approved by the administrator.\n"
        f"You have been granted {DEFAULT_CREDITS} starting credits.\n\n"
        f"Access the portal here: {APP_BASE_URL}\n"
        f"Sign in using your registered email ({email}) and password.\n\n"
        f"Best regards,\n"
        f"NSB Biotools Team"
    )
    return send_email(email, subject, body)


# --- DATABASE & SECURITY FUNCTIONS ---
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(f"""
        CREATE TABLE IF NOT EXISTS users (
            email TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            organization TEXT NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            approval_token TEXT,
            credits INTEGER NOT NULL DEFAULT {DEFAULT_CREDITS}
        )
    """)

    # Safely migrate older databases if upgrading from username-based schema
    c.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in c.fetchall()]
    if "email" not in columns:
        c.execute("DROP TABLE IF EXISTS users_legacy_backup")
        c.execute("ALTER TABLE users RENAME TO users_legacy_backup")
        c.execute(f"""
            CREATE TABLE users (
                email TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                organization TEXT NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                approval_token TEXT,
                credits INTEGER NOT NULL DEFAULT {DEFAULT_CREDITS}
            )
        """)

    # Create default admin if it doesn't exist
    c.execute("SELECT * FROM users WHERE role = 'admin'")
    if not c.fetchone():
        c.execute(
            """
            INSERT INTO users (email, full_name, organization, password, role, status, approval_token, credits)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ADMIN_EMAIL.strip().lower(),
                "System Administrator",
                "NSB Biotools",
                hash_password("admin123"),
                "admin",
                "approved",
                None,
                999999,
            ),
        )
    conn.commit()
    conn.close()


def register_user(email: str, full_name: str, organization: str, password: str, auto_approve: bool = False) -> tuple[bool, str]:
    """Registers a new user. Returns (success, token_or_error)."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    clean_email = email.strip().lower()
    token = None if auto_approve else secrets.token_urlsafe(32)
    status = "approved" if auto_approve else "pending"

    try:
        c.execute(
            """
            INSERT INTO users (email, full_name, organization, password, role, status, approval_token, credits)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                clean_email,
                full_name.strip(),
                organization.strip(),
                hash_password(password),
                "user",
                status,
                token,
                DEFAULT_CREDITS,
            ),
        )
        conn.commit()
        return True, (token or "")
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."
    finally:
        conn.close()


def approve_user_by_token(token: str):
    """Approves a pending user via email link token. Returns (email, full_name) or None."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT email, full_name FROM users WHERE approval_token = ? AND status = 'pending'", (token,))
    row = c.fetchone()
    if row:
        c.execute(
            "UPDATE users SET status = 'approved', approval_token = NULL WHERE email = ?",
            (row[0],),
        )
        conn.commit()
    conn.close()
    return row


def approve_user_by_email(email: str):
    """Approves a pending user directly from the Admin Panel. Returns full_name or None."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT full_name FROM users WHERE email = ? AND status = 'pending'", (email,))
    row = c.fetchone()
    if row:
        c.execute(
            "UPDATE users SET status = 'approved', approval_token = NULL WHERE email = ?",
            (email,),
        )
        conn.commit()
    conn.close()
    return row[0] if row else None


def authenticate_user(email: str, password: str):
    """Returns (email, full_name, role, status) if credentials match, else None."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(
        "SELECT email, full_name, role, status FROM users WHERE email = ? AND password = ?",
        (email.strip().lower(), hash_password(password)),
    )
    user = c.fetchone()
    conn.close()
    return user


def get_user_credits(email: str) -> int:
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT credits FROM users WHERE email = ?", (email,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else 0


def consume_credits(email: str, cost: int) -> bool:
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(
        "UPDATE users SET credits = credits - ? WHERE email = ? AND credits >= ?",
        (cost, email, cost),
    )
    updated = c.rowcount > 0
    conn.commit()
    conn.close()
    return updated


def update_user_credits(email: str, new_amount: int):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE users SET credits = ? WHERE email = ?", (max(0, int(new_amount)), email))
    conn.commit()
    conn.close()


def get_all_users():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT email, full_name, organization, role, status, credits FROM users ORDER BY status DESC, full_name ASC")
    users = c.fetchall()
    conn.close()
    return users


def delete_user(email: str):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM users WHERE email = ? AND role != 'admin'", (email,))
    conn.commit()
    conn.close()


# --- INITIALIZE DB & HANDLE EMAIL APPROVAL LINKS ---
init_db()

if "approve_token" in st.query_params:
    token = st.query_params["approve_token"]
    approved_user = approve_user_by_token(token)
    st.query_params.clear()
    if approved_user:
        user_email, user_name = approved_user
        sent, err = notify_user_approved(user_email, user_name)
        if sent:
            st.success(f"Approved **{user_name}** ({user_email}) and sent them their access link via email!")
        else:
            st.warning(f"Approved **{user_name}** ({user_email}), but failed to send email: {err}")
    else:
        st.info("This approval link has already been used or is invalid.")

# --- SESSION STATE ---
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_email" not in st.session_state:
    st.session_state.user_email = None
if "full_name" not in st.session_state:
    st.session_state.full_name = None
if "role" not in st.session_state:
    st.session_state.role = None
if "active_app" not in st.session_state:
    st.session_state.active_app = None
if "active_app_name" not in st.session_state:
    st.session_state.active_app_name = ""


def logout():
    st.session_state.logged_in = False
    st.session_state.user_email = None
    st.session_state.full_name = None
    st.session_state.role = None
    st.session_state.active_app = None
    st.session_state.active_app_name = ""
    st.rerun()


def launch_app(app_name: str, app_url: str, cost: int):
    if st.session_state.role == "admin":
        st.session_state.active_app = app_url
        st.session_state.active_app_name = app_name
        st.rerun()
    elif consume_credits(st.session_state.user_email, cost):
        st.session_state.active_app = app_url
        st.session_state.active_app_name = app_name
        st.rerun()
    else:
        st.error(f"Insufficient credits. You need at least {cost} credit(s) to open {app_name}.")


# --- VIEW 1: LOGIN & SIGN UP SCREEN ---
if not st.session_state.logged_in:
    st.title("Welcome to NSB Biotools")

    tab_login, tab_signup = st.tabs(["Sign In", "Request Access (Sign Up)"])

    with tab_login:
        with st.form("login_form"):
            login_email = st.text_input("Email Address")
            login_pass = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign In", use_container_width=True)

            if submitted:
                user_data = authenticate_user(login_email, login_pass)
                if user_data:
                    email_val, name_val, role_val, status_val = user_data
                    if status_val == "pending":
                        st.warning("Your account is still awaiting administrator approval. Please check your email later.")
                    else:
                        st.session_state.logged_in = True
                        st.session_state.user_email = email_val
                        st.session_state.full_name = name_val
                        st.session_state.role = role_val
                        st.rerun()
                else:
                    st.error("Invalid email or password.")

    with tab_signup:
        with st.form("signup_form"):
            reg_full_name = st.text_input("Full Name")
            reg_email = st.text_input("Email Address")
            reg_org = st.text_input("Organization / Institution")
            reg_pass = st.text_input("Preferred Password", type="password")
            reg_confirm = st.text_input("Confirm Password", type="password")
            reg_submitted = st.form_submit_button("Submit Access Request", use_container_width=True)

            if reg_submitted:
                if not all([reg_full_name.strip(), reg_email.strip(), reg_org.strip(), reg_pass]):
                    st.warning("Please fill out all fields.")
                elif "@" not in reg_email or "." not in reg_email:
                    st.error("Please enter a valid email address.")
                elif reg_pass != reg_confirm:
                    st.error("Passwords do not match.")
                else:
                    ok, result = register_user(reg_email, reg_full_name, reg_org, reg_pass, auto_approve=False)
                    if ok:
                        sent, err = notify_admin_new_signup(reg_email, reg_full_name, reg_org, result)
                        if sent:
                            st.success(
                                "Registration submitted! Our administrator has been notified via email. "
                                "Once approved, you will receive an access link in your email."
                            )
                        else:
                            st.warning(
                                f"Your request was saved, though email sending is not configured yet ({err}). "
                                "An administrator can still approve your account from the portal."
                            )
                    else:
                        st.error(result)


# --- VIEW 2: AUTHENTICATED PORTAL ---
else:
    current_credits = get_user_credits(st.session_state.user_email)

    with st.sidebar:
        st.write(f"Signed in as: **{st.session_state.full_name}**")
        st.caption(st.session_state.user_email)
        st.badge(st.session_state.role.upper())

        if st.session_state.role == "admin":
            st.metric("Remaining Credits", "Unlimited")
        else:
            st.metric("Remaining Credits", current_credits)

        st.divider()

        if st.session_state.active_app is not None:
            if st.button("← Back to Main Page", use_container_width=True, type="primary"):
                st.session_state.active_app = None
                st.rerun()

        if st.button("Sign Out", use_container_width=True):
            logout()

    # SUB-VIEW A: EMBEDDED STREAMLIT APP
    if st.session_state.active_app is not None:
        top_col1, top_col2 = st.columns([1.2, 5])
        with top_col1:
            if st.button("← Back to Main Page", key="top_back_btn"):
                st.session_state.active_app = None
                st.rerun()
        with top_col2:
            st.subheader(f"Viewing: {st.session_state.active_app_name}")

        st.markdown(
            f"""
            <div style="position: relative; width: 100%; height: 800px; overflow: hidden;">
                <iframe src="{st.session_state.active_app}"
                        style="width: 100%; height: 800px; border: none;"
                        allow="clipboard-read; clipboard-write">
                </iframe>
                <div style="position: absolute; bottom: 0; right: 0; width: 180px; height: 48px;
                            background: transparent; z-index: 9999; pointer-events: auto;">
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # SUB-VIEW B: MAIN HUB & ADMIN PANEL
    else:
        st.title("NSB Biotools")

        if st.session_state.role != "admin":
            if current_credits > 0:
                st.info(f"You have **{current_credits}** credit(s) available.")
            else:
                st.warning("You have **0** credits remaining. Ask the admin to add more credits to your account.")

        col1, col2 = st.columns(2)
        app1_disabled = (st.session_state.role != "admin") and (current_credits < APP_1_COST)
        app2_disabled = (st.session_state.role != "admin") and (current_credits < APP_2_COST)

        with col1:
            with st.container(border=True):
                st.subheader(APP_1_NAME)
                st.write(f"Launch the first linked Streamlit application (**Cost: {APP_1_COST} credit**).")
                if st.button(
                    f"Open {APP_1_NAME} ({APP_1_COST} Credit)",
                    use_container_width=True,
                    type="primary",
                    disabled=app1_disabled,
                ):
                    launch_app(APP_1_NAME, APP_1_URL, APP_1_COST)

        with col2:
            with st.container(border=True):
                st.subheader(APP_2_NAME)
                st.write(f"Launch the second linked Streamlit application (**Cost: {APP_2_COST} credits**).")
                if st.button(
                    f"Open {APP_2_NAME} ({APP_2_COST} Credits)",
                    use_container_width=True,
                    type="primary",
                    disabled=app2_disabled,
                ):
                    launch_app(APP_2_NAME, APP_2_URL, APP_2_COST)

        # --- ADMIN-ONLY SECTION ---
        if st.session_state.role == "admin":
            st.divider()
            st.header("Admin Panel: User & Credit Management")

            # Add User Directly Expander
            with st.expander("➕ Manually Add New User"):
                with st.form("admin_add_user_form"):
                    a_col1, a_col2 = st.columns(2)
                    with a_col1:
                        add_name = st.text_input("Full Name")
                        add_email = st.text_input("Email Address")
                    with a_col2:
                        add_org = st.text_input("Organization")
                        add_pass = st.text_input("Initial Password", type="password")
                    add_credits = st.number_input("Starting Credits", min_value=0, value=DEFAULT_CREDITS, step=1)
                    send_welcome = st.checkbox("Send welcome email with login link to user", value=True)

                    if st.form_submit_button("Create & Approve User"):
                        if not all([add_name.strip(), add_email.strip(), add_org.strip(), add_pass]):
                            st.warning("Please complete all fields.")
                        else:
                            ok, msg = register_user(add_email, add_name, add_org, add_pass, auto_approve=True)
                            if ok:
                                update_user_credits(add_email.strip().lower(), add_credits)
                                if send_welcome:
                                    notify_user_approved(add_email.strip().lower(), add_name.strip())
                                st.success(f"User {add_name} ({add_email}) created and approved!")
                                st.rerun()
                            else:
                                st.error(msg)

            st.subheader("Registered & Pending Users")
            users = get_all_users()
            for uemail, uname, uorg, urole, ustatus, ucredits in users:
                with st.container(border=True):
                    u_col1, u_col2, u_col3, u_col4, u_col5 = st.columns([3, 1.5, 1.8, 1.2, 1.5])
                    u_col1.markdown(f"**{uname}** ({uorg})  \n`{uemail}`")

                    if urole == "admin":
                        u_col2.write("Role: **ADMIN**")
                        u_col3.write("Credits: **∞**")
                        u_col5.caption("Protected")
                    elif ustatus == "pending":
                        u_col2.warning("PENDING")
                        with u_col4:
                            if st.button("Approve", key=f"app_{uemail}", type="primary", use_container_width=True):
                                approved_name = approve_user_by_email(uemail)
                                if approved_name:
                                    notify_user_approved(uemail, approved_name)
                                    st.toast(f"Approved {approved_name} and sent email!")
                                    st.rerun()
                        with u_col5:
                            if st.button("Reject / Delete", key=f"del_{uemail}", use_container_width=True):
                                delete_user(uemail)
                                st.toast(f"Deleted {uemail}")
                                st.rerun()
                    else:
                        u_col2.success("APPROVED")
                        with u_col3:
                            custom_val = st.number_input(
                                "Credits",
                                min_value=0,
                                value=int(ucredits),
                                step=1,
                                key=f"input_{uemail}",
                                label_visibility="collapsed",
                            )
                        with u_col4:
                            if st.button("Set Credits", key=f"set_{uemail}", use_container_width=True):
                                update_user_credits(uemail, custom_val)
                                st.toast(f"Updated '{uname}' to {custom_val} credits")
                                st.rerun()
                        with u_col5:
                            if st.button("Remove User", key=f"del_{uemail}", use_container_width=True):
                                delete_user(uemail)
                                st.toast(f"Removed user '{uname}'")
                                st.rerun()
