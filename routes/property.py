from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Optional, List

from database import get_db_connection
from routes.user import get_current_user

from pathlib import Path
import uuid

from fastapi import UploadFile, File

from psycopg2.extras import RealDictCursor


router = APIRouter(
    prefix="/properties",
    tags=["Properties"]
)


# -----------------------------------------
# PROPERTY MODEL
# -----------------------------------------

class PropertyCreate(BaseModel):

    city: str
    locality: str
    property_type: str

    bathrooms: int
    bhk: int

    gym: bool = False
    balconies: int = 0

    built_up_area_sqft: float
    carpet_area_sqft: float

    property_age_years: Optional[int] = None
    floor_number: Optional[int] = None
    total_floors: Optional[int] = None

    furnishing_status: Optional[str] = None

    parking_spaces: int = 0
    lift: bool = False
    security: bool = False

    distance_to_main_road_km: Optional[float] = None

    property_condition: Optional[str] = None
    description: Optional[str] = None

    seller_price: float = Field(gt=0)

    features: List[str] = Field(default_factory=list)


class PropertyUpdate(BaseModel):

    city: Optional[str] = None
    locality: Optional[str] = None
    property_type: Optional[str] = None

    bathrooms: Optional[int] = None
    bhk: Optional[int] = None

    gym: Optional[bool] = None
    balconies: Optional[int] = None

    built_up_area_sqft: Optional[float] = None
    carpet_area_sqft: Optional[float] = None

    property_age_years: Optional[int] = None
    floor_number: Optional[int] = None
    total_floors: Optional[int] = None

    furnishing_status: Optional[str] = None

    parking_spaces: Optional[int] = None
    lift: Optional[bool] = None
    security: Optional[bool] = None

    distance_to_main_road_km: Optional[float] = None

    property_condition: Optional[str] = None
    description: Optional[str] = None

    seller_price: Optional[float] = Field(default=None, gt=0)

    features: Optional[List[str]] = None


# -----------------------------------------
# ADD PROPERTY
# -----------------------------------------

@router.post("/")
def add_property(
    data: PropertyCreate,
    current_user=Depends(get_current_user)
):

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            INSERT INTO properties (
                seller_id, city, locality, property_type,
                bathrooms, bhk, gym, balconies,
                built_up_area_sqft, carpet_area_sqft,
                property_age_years, floor_number, total_floors,
                furnishing_status, parking_spaces, lift, security,
                distance_to_main_road_km, property_condition,
                description, seller_price, status
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, 'active'
            )
            RETURNING property_id
            """,
            (
                current_user.user_id,
                data.city,
                data.locality,
                data.property_type,
                data.bathrooms,
                data.bhk,
                data.gym,
                data.balconies,
                data.built_up_area_sqft,
                data.carpet_area_sqft,
                data.property_age_years,
                data.floor_number,
                data.total_floors,
                data.furnishing_status,
                data.parking_spaces,
                data.lift,
                data.security,
                data.distance_to_main_road_km,
                data.property_condition,
                data.description,
                data.seller_price
            )
        )

        property_id = cursor.fetchone()[0]

        for feature in data.features:

            cursor.execute(
                """
                INSERT INTO property_features
                (property_id, feature_name)
                VALUES (%s, %s)
                """,
                (property_id, feature)
            )

        connection.commit()

        return {
            "success": True,
            "message": "Property added successfully!",
            "property_id": property_id
        }

    except Exception as e:

        connection.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:

        cursor.close()
        connection.close()


# -----------------------------------------
# GET ALL ACTIVE PROPERTIES
# -----------------------------------------

@router.get("/")
def get_all_properties():

    connection = get_db_connection()
    cursor = connection.cursor(cursor_factory=RealDictCursor)

    try:

        cursor.execute(
            """
            SELECT
                p.*,
                (
                    SELECT image_path
                    FROM property_images
                    WHERE property_id = p.property_id
                    ORDER BY is_primary DESC, uploaded_at DESC
                    LIMIT 1
                ) AS primary_image

            FROM properties p

            WHERE p.status = 'active'

            ORDER BY p.created_at DESC
            """
        )

        properties = cursor.fetchall()

        return {
            "success": True,
            "total_properties": len(properties),
            "properties": properties
        }

    finally:

        cursor.close()
        connection.close()


# -----------------------------------------
# GET SELLER'S OWN PROPERTIES
# -----------------------------------------

@router.get("/mine")
def get_my_properties(
    current_user=Depends(get_current_user)
):

    connection = get_db_connection()
    cursor = connection.cursor(cursor_factory=RealDictCursor)

    try:

        cursor.execute(
            """
            SELECT *
            FROM properties
            WHERE seller_id = %s
            ORDER BY created_at DESC
            """,
            (current_user.user_id,)
        )

        properties = cursor.fetchall()

        return {
            "success": True,
            "total_properties": len(properties),
            "properties": properties
        }

    finally:

        cursor.close()
        connection.close()


# -----------------------------------------
# GET SINGLE PROPERTY
# -----------------------------------------

@router.get("/{property_id}")
def get_property(property_id: int):

    connection = get_db_connection()
    cursor = connection.cursor(cursor_factory=RealDictCursor)

    try:

        cursor.execute(
            """
            SELECT *
            FROM properties
            WHERE property_id = %s
            AND status = 'active'
            """,
            (property_id,)
        )

        property_data = cursor.fetchone()

        if not property_data:

            raise HTTPException(
                status_code=404,
                detail="Property not found."
            )

        cursor.execute(
            """
            SELECT feature_name, feature_value
            FROM property_features
            WHERE property_id = %s
            """,
            (property_id,)
        )

        property_data["features"] = cursor.fetchall()

        cursor.execute(
            """
            SELECT image_path, is_primary
            FROM property_images
            WHERE property_id = %s
            ORDER BY is_primary DESC, uploaded_at DESC
            """,
            (property_id,)
        )

        property_data["images"] = cursor.fetchall()

        return {
            "success": True,
            "property": property_data
        }

    finally:

        cursor.close()
        connection.close()


# -----------------------------------------
# UPDATE PROPERTY
# -----------------------------------------

@router.put("/{property_id}")
def update_property(
    property_id: int,
    data: PropertyUpdate,
    current_user=Depends(get_current_user)
):

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            SELECT property_id
            FROM properties
            WHERE property_id = %s
            AND seller_id = %s
            AND status IN ('active', 'draft')
            """,
            (property_id, current_user.user_id)
        )

        if not cursor.fetchone():

            raise HTTPException(
                status_code=404,
                detail="Property not found or access denied."
            )

        update_data = data.model_dump(exclude_unset=True)

        features = update_data.pop("features", None)

        if not update_data and features is None:

            raise HTTPException(
                status_code=400,
                detail="No changes provided."
            )

        if update_data:

            columns = ", ".join(
                f"{column} = %s"
                for column in update_data
            )

            values = list(update_data.values())

            values.extend([property_id, current_user.user_id])

            cursor.execute(
                f"""
                UPDATE properties
                SET {columns}
                WHERE property_id = %s
                AND seller_id = %s
                """,
                tuple(values)
            )

        if features is not None:

            cursor.execute(
                """
                DELETE FROM property_features
                WHERE property_id = %s
                """,
                (property_id,)
            )

            for feature in features:

                cursor.execute(
                    """
                    INSERT INTO property_features
                    (property_id, feature_name)
                    VALUES (%s, %s)
                    """,
                    (property_id, feature)
                )

        connection.commit()

        return {
            "success": True,
            "message": "Property updated successfully!"
        }

    except Exception as e:

        connection.rollback()

        if isinstance(e, HTTPException):
            raise e

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:

        cursor.close()
        connection.close()


# -----------------------------------------
# WITHDRAW PROPERTY
# -----------------------------------------

@router.delete("/{property_id}")
def withdraw_property(
    property_id: int,
    current_user=Depends(get_current_user)
):

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            UPDATE properties
            SET status = 'withdrawn'
            WHERE property_id = %s
            AND seller_id = %s
            AND status IN ('active', 'draft')
            """,
            (property_id, current_user.user_id)
        )

        if cursor.rowcount == 0:

            raise HTTPException(
                status_code=404,
                detail="Property not found or already withdrawn."
            )

        connection.commit()

        return {
            "success": True,
            "message": "Property withdrawn successfully!"
        }

    except Exception as e:

        connection.rollback()

        if isinstance(e, HTTPException):
            raise e

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:

        cursor.close()
        connection.close()


# =========================================
# UPLOAD PROPERTY IMAGES
# =========================================

UPLOAD_DIR = (
    Path(__file__).resolve().parent.parent
    / "static"
    / "uploads"
    / "properties"
)

if UPLOAD_DIR.is_file():
    UPLOAD_DIR.unlink()

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/{property_id}/images")
async def upload_property_images(
    property_id: int,
    files: List[UploadFile] = File(...),
    current_user=Depends(get_current_user)
):

    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    saved_files = []

    try:

        # Check property ownership

        cursor.execute(
            """
            SELECT property_id
            FROM properties
            WHERE property_id = %s
            AND seller_id = %s
            """,
            (property_id, current_user.user_id)
        )

        property_data = cursor.fetchone()

        if not property_data:

            raise HTTPException(
                status_code=404,
                detail="Property not found or you are not the owner."
            )

        if not files:

            raise HTTPException(
                status_code=400,
                detail="Please upload at least one image."
            )

        # Check existing images

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM property_images
            WHERE property_id = %s
            """,
            (property_id,)
        )

        existing_images = cursor.fetchone()["total"]

        allowed_extensions = {
            ".jpg", ".jpeg", ".png", ".webp"
        }

        for index, file in enumerate(files):

            extension = Path(file.filename).suffix.lower()

            if extension not in allowed_extensions:

                raise HTTPException(
                    status_code=400,
                    detail="Only JPG, JPEG, PNG and WEBP images are allowed."
                )

            content = await file.read(5 * 1024 * 1024 + 1)

            if len(content) > 5 * 1024 * 1024:

                raise HTTPException(
                    status_code=400,
                    detail="Each image must be 5 MB or smaller."
                )

            unique_name = f"{uuid.uuid4().hex}{extension}"

            file_path = UPLOAD_DIR / unique_name

            with open(file_path, "wb") as image_file:
                image_file.write(content)

            saved_files.append(file_path)

            image_url = f"/static/uploads/properties/{unique_name}"

            is_primary = (
                existing_images == 0 and index == 0
            )

            cursor.execute(
                """
                INSERT INTO property_images
                (property_id, image_path, is_primary)
                VALUES (%s, %s, %s)
                """,
                (property_id, image_url, is_primary)
            )

        conn.commit()

        return {
            "success": True,
            "message": "Property images uploaded successfully!",
            "total_uploaded": len(files)
        }

    except Exception:

        conn.rollback()

        for path in saved_files:

            if path.exists():
                path.unlink()

        raise

    finally:

        cursor.close()
        conn.close()


# =========================================
# PROPERTY ENQUIRY SYSTEM
# =========================================

class EnquiryCreate(BaseModel):

    message: str


class ReplyCreate(BaseModel):

    reply_message: str


# -----------------------------------------
# BUYER SEND ENQUIRY
# -----------------------------------------

@router.post("/{property_id}/enquiries")
def send_enquiry(
    property_id: int,
    data: EnquiryCreate,
    current_user=Depends(get_current_user)
):

    connection = get_db_connection()
    cursor = connection.cursor(cursor_factory=RealDictCursor)

    try:

        cursor.execute(
            """
            SELECT property_id, seller_id
            FROM properties
            WHERE property_id = %s
            AND status = 'active'
            """,
            (property_id,)
        )

        property_data = cursor.fetchone()

        if not property_data:

            raise HTTPException(
                status_code=404,
                detail="Property not found"
            )

        if property_data["seller_id"] == current_user.user_id:

            raise HTTPException(
                status_code=400,
                detail="You cannot enquire about your own property"
            )

        cursor.execute(
            """
            INSERT INTO property_enquiries
            (property_id, buyer_id, seller_id, message)
            VALUES (%s, %s, %s, %s)
            """,
            (
                property_id,
                current_user.user_id,
                property_data["seller_id"],
                data.message
            )
        )

        connection.commit()

        return {
            "success": True,
            "message": "Enquiry sent successfully!"
        }

    finally:

        cursor.close()
        connection.close()


# -----------------------------------------
# SELLER VIEW OWN ENQUIRIES
# -----------------------------------------

@router.get("/enquiries/mine")
def get_my_enquiries(
    current_user=Depends(get_current_user)
):

    connection = get_db_connection()
    cursor = connection.cursor(cursor_factory=RealDictCursor)

    try:

        cursor.execute(
            """
            SELECT
                e.enquiry_id,
                e.property_id,
                e.buyer_id,
                e.message,
                e.status,
                e.created_at,

                p.city,
                p.locality,
                p.property_type,
                p.seller_price,

                u.first_name AS buyer_first_name,
                u.last_name AS buyer_last_name,
                u.mobile AS buyer_mobile,
                u.email AS buyer_email

            FROM property_enquiries e

            JOIN properties p
                ON e.property_id = p.property_id

            JOIN users u
                ON e.buyer_id = u.user_id

            WHERE e.seller_id = %s

            ORDER BY e.created_at DESC
            """,
            (current_user.user_id,)
        )

        enquiries = cursor.fetchall()

        return {
            "success": True,
            "total_enquiries": len(enquiries),
            "enquiries": enquiries
        }

    finally:

        cursor.close()
        connection.close()


# -----------------------------------------
# SELLER REPLY TO ENQUIRY
# -----------------------------------------

@router.post("/enquiries/{enquiry_id}/reply")
def reply_to_enquiry(
    enquiry_id: int,
    data: ReplyCreate,
    current_user=Depends(get_current_user)
):

    message = data.reply_message.strip()

    if len(message) < 2:

        raise HTTPException(
            status_code=400,
            detail="Reply message is too short"
        )

    if len(message) > 2000:

        raise HTTPException(
            status_code=400,
            detail="Reply message is too long"
        )

    connection = get_db_connection()
    cursor = connection.cursor(cursor_factory=RealDictCursor)

    try:

        cursor.execute(
            """
            SELECT enquiry_id
            FROM property_enquiries
            WHERE enquiry_id = %s
            AND seller_id = %s
            """,
            (enquiry_id, current_user.user_id)
        )

        enquiry = cursor.fetchone()

        if not enquiry:

            raise HTTPException(
                status_code=404,
                detail="Enquiry not found"
            )

        cursor.execute(
            """
            SELECT reply_id
            FROM property_enquiry_replies
            WHERE enquiry_id = %s
            """,
            (enquiry_id,)
        )

        existing_reply = cursor.fetchone()

        if existing_reply:

            raise HTTPException(
                status_code=400,
                detail="You have already replied to this enquiry"
            )

        cursor.execute(
            """
            INSERT INTO property_enquiry_replies
            (enquiry_id, seller_id, reply_message)
            VALUES (%s, %s, %s)
            """,
            (
                enquiry_id,
                current_user.user_id,
                message
            )
        )

        cursor.execute(
            """
            UPDATE property_enquiries
            SET status = 'replied'
            WHERE enquiry_id = %s
            """,
            (enquiry_id,)
        )

        connection.commit()

        return {
            "success": True,
            "message": "Reply sent successfully!"
        }

    finally:

        cursor.close()
        connection.close()


# -----------------------------------------
# BUYER VIEW SENT ENQUIRIES
# -----------------------------------------

@router.get("/enquiries/sent/mine")
def get_my_sent_enquiries(
    current_user=Depends(get_current_user)
):

    connection = get_db_connection()
    cursor = connection.cursor(cursor_factory=RealDictCursor)

    try:

        cursor.execute(
            """
            SELECT
                e.enquiry_id,
                e.property_id,
                e.message AS buyer_message,
                e.status,
                e.created_at,

                p.city,
                p.locality,
                p.property_type,
                p.seller_price,

                u.first_name AS seller_first_name,
                u.last_name AS seller_last_name,
                u.mobile AS seller_mobile,
                u.email AS seller_email,

                r.reply_message,
                r.created_at AS reply_date

            FROM property_enquiries e

            JOIN properties p
                ON e.property_id = p.property_id

            JOIN users u
                ON e.seller_id = u.user_id

            LEFT JOIN property_enquiry_replies r
                ON e.enquiry_id = r.enquiry_id

            WHERE e.buyer_id = %s

            ORDER BY e.created_at DESC
            """,
            (current_user.user_id,)
        )

        enquiries = cursor.fetchall()

        return {
            "success": True,
            "total_enquiries": len(enquiries),
            "enquiries": enquiries
        }

    finally:

        cursor.close()
        connection.close()