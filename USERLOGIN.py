import hashlib
import sqlite3
import streamlit as st
import streamlit.components.v1 as components

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="App Portal & User Management", layout="wide")

# Hide hover fullscreen buttons on parent elements & block bottom-right iframe badge clicks
st.markdown(
    """
    <style>
    [data-testid="StyledFullScreenButton"],
    [data-testid="stElementToolbarButton"],
    [data-testid="stElementToolbar"] {
        display: none !important;
    }

    /* Position wrapper for iframe to mask bottom-right Streamlit Cloud fullscreen/open badge */
    iframe {
        border: none !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- CONFIGURATION: PUBLIC STREAMLIT APP LINKS ---
# embed_options hides the bottom-right fullscreen / "Open in Streamlit" badge inside the frame
EMBED_PARAMS = "?embed=true&embed_options=show_toolbar:false,show_footer:false,show_colored_line:false"

APP_1_NAME = "FarizahHanim 3D Molecular Viewer"
APP_1_URL = f"https://projectdockingwife-hbpuxhv6x83rehy798skky.streamlit.app/{EMBED_PARAMS}"

APP_2_NAME = "Autodocks Application"
APP_2_URL = f"https://projectdockingwife-d3ixmb8ce5hnhpacv7emif.streamlit.app/{EMBED_PARAMS}"

DB_FILE = "users.db"


# --- DATABASE & SECURITY FUNCTIONS ---
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)
    c.execute("SELECT * FROM users WHERE username = 'admin'")
    if not c.fetchone():
        c.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("admin", hash_password("admin123"), "admin"),
        )
    conn.commit()
    conn.close()


def register_user(username: str, password: str) -> bool:
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (username.strip(), hash_password(password), "user"),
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


def get_all_users():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT username, role FROM users")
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


# --- VIEW 1: LOGIN & SIGN UP SCREEN ---
if not st.session_state.logged_in:
    st.title("Welcome to the App Portal")
    st.caption("Default Admin Login: `admin` / `admin123`")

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
                    st.success("Account created! Switch to the 'Sign In' tab to log in.")
                else:
                    st.error("Username already exists. Please choose another.")

# --- VIEW 2: AUTHENTICATED PORTAL ---
else:
    with st.sidebar:
        st.write(f"Signed in as: **{st.session_state.username}**")
        st.badge(st.session_state.role.upper())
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

        # Render iframe inside a masked HTML container to cover any remaining bottom-right Cloud badge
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
        st.write("Select an application below to launch it directly inside this window.")

        col1, col2 = st.columns(2)

        with col1:
            with st.container(border=True):
                st.subheader(APP_1_NAME)
                st.write("Launch the first linked Streamlit application.")
                if st.button(f"Open {APP_1_NAME}", use_container_width=True, type="primary"):
                    st.session_state.active_app = APP_1_URL
                    st.session_state.active_app_name = APP_1_NAME
                    st.rerun()

        with col2:
            with st.container(border=True):
                st.subheader(APP_2_NAME)
                st.write("Launch the second linked Streamlit application.")
                if st.button(f"Open {APP_2_NAME}", use_container_width=True, type="primary"):
                    st.session_state.active_app = APP_2_URL
                    st.session_state.active_app_name = APP_2_NAME
                    st.rerun()

        # --- ADMIN-ONLY SECTION ---
        if st.session_state.role == "admin":
            st.divider()
            st.header("Admin Panel: User Management")
            st.write("Manage registered users below. Admin accounts cannot be deleted.")

            users = get_all_users()
            for uname, urole in users:
                u_col1, u_col2, u_col3 = st.columns([3, 2, 2])
                u_col1.write(f"**{uname}**")
                u_col2.write(f"Role: `{urole}`")
                with u_col3:
                    if urole != "admin":
                        if st.button("Remove User", key=f"del_{uname}", type="secondary"):
                            delete_user(uname)
                            st.toast(f"Removed user '{uname}'")
                            st.rerun()
                    else:
                        st.caption("Protected")
