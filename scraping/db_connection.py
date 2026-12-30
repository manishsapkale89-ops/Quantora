import os
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

load_dotenv()


def _get_setting(key: str, default: str = "") -> str:
    try:
        import streamlit as st
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return os.getenv(key, default)


def get_connection():
    try:
        connection = mysql.connector.connect(
            host=_get_setting("DB_HOST", "localhost"),
            port=int(_get_setting("DB_PORT", "4000")),
            user=_get_setting("DB_USER", "root"),
            password=_get_setting("DB_PASSWORD", ""),
            database=_get_setting("DB_NAME", "quantora_db"),
            ssl_disabled=False,
        )
        if connection.is_connected():
            return connection
    except Error as e:
        print("Database Connection Error:", e)
        return None