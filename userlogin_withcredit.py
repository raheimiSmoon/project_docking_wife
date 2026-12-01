import hashlib
import sqlite3
import streamlit as st

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="App Portal & User Management", layout="wide")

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
APP_1_COST = 1  # Credits required to open App 1

APP_2_NAME = "Autodocks Application"
APP_2_URL = f"https://projectdockingwife-d3ixmb8ce5hnhpacv7emif.streamlit.app/{EMBED_PARAMS}"
APP_2_COST = 2  # Credits required to open App 2

DB_FILE = "users.db"
DEFAULT_CREDITS = 5  # Starting credits for every newly registered user


# --- DATABASE & SECURITY FUNCTIONS ---
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(f"""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            credits INTEGER NOT NULL DEFAULT {DEFAULT_CREDITS}
        )
    """)
    # Safely add 'credits' column if upgrading an older users.db file
    c.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in c.fetchall()]
    if "credits" not in columns:
        c.execute(f"ALTER TABLE users ADD COLUMN credits INTEGER NOT NULL DEFAULT {DEFAULT_CREDITS}")

    # Create default admin if it doesn't exist
    c.execute("SELECT * FROM users WHERE username = 'admin'")
    if not c.fetchone():
        c.execute(
            "INSERT INTO users (username, password, role, credits) VALUES (?, ?, ?, ?)",
            ("admin", hash_password("admin123"), "admin", 999999),
        )
    conn.commit()
    conn.close()


def register_user(username: str, password: str) -> bool:
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute(
            "INSERT INTO users (username, password, role, credits) VALUES (?, ?, ?, ?)",
            (username.strip(), hash_password(password), "user", DEFAULT_CREDITS),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def authenticate_user(username: str, password: str):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(
        "SELECT username, role FROM users WHERE username = ? AND password = ?",
        (username.strip(), hash_password(password)),
    )
    user = c.fetchone()
    conn.close()
    return user


def get_user_credits(username: str) -> int:
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT credits FROM users WHERE username = ?", (username,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else 0


def consume_credits(username: str, cost: int) -> bool:
    """Deducts `cost` credits if the user has enough balance."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(
        "UPDATE users SET credits = credits - ? WHERE username = ? AND credits >= ?",
        (cost, username, cost),
    )
    updated = c.rowcount > 0
    conn.commit()
    conn.close()
    return updated


def update_user_credits(username: str, new_amount: int):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE users SET credits = ? WHERE username = ?", (max(0, int(new_amount)), username))
    conn.commit()
    conn.close()


def get_all_users():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT username, role, credits FROM users")
    users = c.fetchall()
    conn.close()
    return users


def delete_user(username: str):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM users WHERE username = ? AND role != 'admin'", (username,))
    conn.commit()
    conn.close()


# --- INITIALIZE DB & SESSION STATE ---
init_db()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = None
if "role" not in st.session_state:
    st.session_state.role = None
if "active_app" not in st.session_state:
    st.session_state.active_app = None
if "active_app_name" not in st.session_state:
    st.session_state.active_app_name = ""


def logout():
    st.session_state.logged_in = False
    st.session_state.username = None
    st.session_state.role = None
    st.session_state.active_app = None
    st.session_state.active_app_name = ""
    st.rerun()


def launch_app(app_name: str, app_url: str, cost: int):
    """Checks and deducts `cost` credits for regular users; admins have unlimited access."""
    if st.session_state.role == "admin":
        st.session_state.active_app = app_url
        st.session_state.active_app_name = app_name
        st.rerun()
    elif consume_credits(st.session_state.username, cost):
        st.session_state.active_app = app_url
        st.session_state.active_app_name = app_name
        st.rerun()
    else:
        st.error(f"Insufficient credits. You need at least {cost} credit(s) to open {app_name}.")


# --- VIEW 1: LOGIN & SIGN UP SCREEN ---
if not st.session_state.logged_in:
    st.title("Welcome to the App Portal")

    tab_login, tab_signup = st.tabs(["Sign In", "Sign Up"])

    with tab_login:
        with st.form("login_form"):
            login_user = st.text_input("Username")
            login_pass = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign In", use_container_width=True)

            if submitted:
                user_data = authenticate_user(login_user, login_pass)
                if user_data:
                    st.session_state.logged_in = True
                    st.session_state.username = user_data[0]
                    st.session_state.role = user_data[1]
                    st.rerun()
                else:
                    st.error("Invalid username or password.")

    with tab_signup:
        with st.form("signup_form"):
            new_user = st.text_input("Choose a Username")
            new_pass = st.text_input("Choose a Password", type="password")
            confirm_pass = st.text_input("Confirm Password", type="password")
            reg_submitted = st.form_submit_button("Create Account", use_container_width=True)

            if reg_submitted:
                if not new_user or not new_pass:
                    st.warning("Please fill out all fields.")
                elif new_pass != confirm_pass:
                    st.error("Passwords do not match.")
                elif register_user(new_user, new_pass):
                    st.success(f"Account created with {DEFAULT_CREDITS} free credits! Switch to 'Sign In' to log in.")
                else:
                    st.error("Username already exists. Please choose another.")

# --- VIEW 2: AUTHENTICATED PORTAL ---
else:
    current_credits = get_user_credits(st.session_state.username)

    with st.sidebar:
        st.write(f"Signed in as: **{st.session_state.username}**")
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
        st.title("Main Application Hub")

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
            st.write("Set exact credit amounts or remove registered users.")

            users = get_all_users()
            for uname, urole, ucredits in users:
                u_col1, u_col2, u_col3, u_col4, u_col5 = st.columns([2.5, 1.5, 1.8, 1.2, 1.5])
                u_col1.write(f"**{uname}** (`{urole}`)")

                if urole == "admin":
                    u_col2.write("Credits: **∞**")
                    u_col5.caption("Protected")
                else:
                    u_col2.write(f"Current: **{ucredits}**")
                    with u_col3:
                        custom_val = st.number_input(
                            "New credits",
                            min_value=0,
                            value=int(ucredits),
                            step=1,
                            key=f"input_{uname}",
                            label_visibility="collapsed",
                        )
                    with u_col4:
                        if st.button("Set", key=f"set_{uname}", use_container_width=True):
                            update_user_credits(uname, custom_val)
                            st.toast(f"Updated '{uname}' to {custom_val} credits")
                            st.rerun()
                    with u_col5:
                        if st.button("Remove User", key=f"del_{uname}", type="secondary", use_container_width=True):
                            delete_user(uname)
                            st.toast(f"Removed user '{uname}'")
                            st.rerun()