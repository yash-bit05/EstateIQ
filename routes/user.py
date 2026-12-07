from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from datetime import datetime, timedelta
import hashlib
import secrets

from psycopg2.extras import RealDictCursor

from database import get_db_connection


router = APIRouter(prefix="/user", tags=["User Management"])

security = HTTPBearer(auto_error=False)


# ---------------- PASSWORD FUNCTIONS ----------------

def hash_password(password):

    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        260000
    ).hex()

    return salt + "$" + password_hash


def verify_password(password, stored_password):

    salt, original_hash = stored_password.split("$")

    new_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        260000
    ).hex()

    return secrets.compare_digest(original_hash, new_hash)


# ---------------- TOKEN FUNCTIONS ----------------

def generate_token():

    token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()

    return token, token_hash


# ---------------- PYDANTIC MODELS ----------------

class RegisterRequest(BaseModel):

    first_name: str
    last_name: str
    mobile: str
    email: EmailStr
    password: str


class LoginRequest(BaseModel):

    email: EmailStr
    password: str


class ForgotPasswordRequest(BaseModel):

    email: EmailStr


class ResetPasswordRequest(BaseModel):

    new_password: str


class UserResponse(BaseModel):

    user_id: int
    first_name: str
    last_name: str
    mobile: str
    email: str


class LoginResponse(BaseModel):

    access_token: str
    token_type: str
    user: UserResponse


# ---------------- REGISTER ----------------

@router.post("/register")
def register(data: RegisterRequest):

    connection = get_db_connection()
    cursor = connection.cursor(cursor_factory=RealDictCursor)

    try:

        cursor.execute(
            """
            SELECT user_id FROM users
            WHERE email = %s OR mobile = %s
            """,
            (data.email, data.mobile)
        )

        existing_user = cursor.fetchone()

        if existing_user:

            raise HTTPException(
                status_code=409,
                detail="Email or mobile number already registered."
            )

        password_hash = hash_password(data.password)

        cursor.execute(
            """
            INSERT INTO users
            (first_name, last_name, mobile, email, password_hash)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                data.first_name,
                data.last_name,
                data.mobile,
                data.email,
                password_hash
            )
        )

        connection.commit()

        return {
            "success": True,
            "message": "Registration successful!"
        }

    finally:

        cursor.close()
        connection.close()


# ---------------- LOGIN ----------------

@router.post("/login", response_model=LoginResponse)
def login(data: LoginRequest):

    connection = get_db_connection()
    cursor = connection.cursor(cursor_factory=RealDictCursor)

    try:

        cursor.execute(
            """
            SELECT * FROM users
            WHERE email = %s AND is_active = TRUE
            """,
            (data.email,)
        )

        user = cursor.fetchone()

        if not user or not verify_password(
            data.password,
            user["password_hash"]
        ):

            raise HTTPException(
                status_code=401,
                detail="Invalid email or password."
            )

        token, token_hash = generate_token()

        expiry = datetime.now() + timedelta(hours=24)

        cursor.execute(
            """
            INSERT INTO user_tokens
            (user_id, token_hash, expires_at)
            VALUES (%s, %s, %s)
            """,
            (
                user["user_id"],
                token_hash,
                expiry
            )
        )

        connection.commit()

        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "user_id": user["user_id"],
                "first_name": user["first_name"],
                "last_name": user["last_name"],
                "mobile": user["mobile"],
                "email": user["email"]
            }
        }

    finally:

        cursor.close()
        connection.close()


# ---------------- CURRENT USER ----------------

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    if credentials is None:

        raise HTTPException(
            status_code=401,
            detail="Please login first."
        )

    token_hash = hashlib.sha256(
        credentials.credentials.encode()
    ).hexdigest()

    connection = get_db_connection()
    cursor = connection.cursor(cursor_factory=RealDictCursor)

    try:

        cursor.execute(
            """
            SELECT users.user_id,
                   users.first_name,
                   users.last_name,
                   users.mobile,
                   users.email
            FROM user_tokens
            JOIN users
            ON user_tokens.user_id = users.user_id
            WHERE user_tokens.token_hash = %s
            AND user_tokens.expires_at > CURRENT_TIMESTAMP
            AND users.is_active = TRUE
            """,
            (token_hash,)
        )

        user = cursor.fetchone()

        if not user:

            raise HTTPException(
                status_code=401,
                detail="Invalid or expired login session."
            )

        return UserResponse(**user)

    finally:

        cursor.close()
        connection.close()


# ---------------- PROFILE ----------------

@router.get("/profile")
def profile(current_user: UserResponse = Depends(get_current_user)):

    return {
        "success": True,
        "user": current_user
    }


# ---------------- LOGOUT ----------------

@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    if credentials is None:

        raise HTTPException(
            status_code=401,
            detail="Please login first."
        )

    token_hash = hashlib.sha256(
        credentials.credentials.encode()
    ).hexdigest()

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            DELETE FROM user_tokens
            WHERE token_hash = %s
            """,
            (token_hash,)
        )

        connection.commit()

        return {
            "success": True,
            "message": "Logout successful!"
        }

    finally:

        cursor.close()
        connection.close()


# ---------------- FORGOT PASSWORD ----------------

@router.post("/forgot-password")
def forgot_password(data: ForgotPasswordRequest):

    connection = get_db_connection()
    cursor = connection.cursor(cursor_factory=RealDictCursor)

    try:

        cursor.execute(
            """
            SELECT user_id FROM users
            WHERE email = %s AND is_active = TRUE
            """,
            (data.email,)
        )

        user = cursor.fetchone()

        if not user:

            raise HTTPException(
                status_code=404,
                detail="Email is not registered."
            )

        token = secrets.token_urlsafe(32)

        token_hash = hashlib.sha256(token.encode()).hexdigest()

        expiry = datetime.now() + timedelta(minutes=15)

        cursor.execute(
            """
            INSERT INTO password_reset_tokens
            (user_id, token_hash, expires_at)
            VALUES (%s, %s, %s)
            """,
            (user["user_id"], token_hash, expiry)
        )

        connection.commit()

        return {
            "success": True,
            "message": "Password reset link generated successfully!",
            "reset_link": f"http://127.0.0.1:8000/reset-password/{token}"
        }

    finally:

        cursor.close()
        connection.close()


# ---------------- RESET PASSWORD ----------------

@router.post("/reset-password/{token}")
def reset_password(token: str, data: ResetPasswordRequest):

    token_hash = hashlib.sha256(token.encode()).hexdigest()

    connection = get_db_connection()
    cursor = connection.cursor(cursor_factory=RealDictCursor)

    try:

        cursor.execute(
            """
            SELECT reset_id, user_id
            FROM password_reset_tokens
            WHERE token_hash = %s
            AND expires_at > CURRENT_TIMESTAMP
            AND used_at IS NULL
            """,
            (token_hash,)
        )

        reset_data = cursor.fetchone()

        if not reset_data:

            raise HTTPException(
                status_code=400,
                detail="Invalid or expired reset link."
            )

        new_password_hash = hash_password(data.new_password)

        cursor.execute(
            """
            UPDATE users
            SET password_hash = %s
            WHERE user_id = %s
            """,
            (new_password_hash, reset_data["user_id"])
        )

        cursor.execute(
            """
            UPDATE password_reset_tokens
            SET used_at = CURRENT_TIMESTAMP
            WHERE reset_id = %s
            """,
            (reset_data["reset_id"],)
        )

        cursor.execute(
            """
            DELETE FROM user_tokens
            WHERE user_id = %s
            """,
            (reset_data["user_id"],)
        )

        connection.commit()

        return {
            "success": True,
            "message": "Password reset successfully!"
        }

    finally:

        cursor.close()
        connection.close()