from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Import project routes
from routes.predict import router as predict_router
from routes.user import router as user_router

from routes.property import router as property_router

#FOR chat bot 
from routes.chat import router as chat_router


# -----------------------------------------
# PROJECT PATHS
# -----------------------------------------

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"


# -----------------------------------------
# FASTAPI APPLICATION
# -----------------------------------------

app = FastAPI(
    title="EstateIQ - Real Estate Price Prediction",
    description="Machine Learning Based Real Estate Price Prediction System",
    version="1.0.0"
)

app.include_router(chat_router)


# -----------------------------------------
# STATIC FILES
# -----------------------------------------

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)


# -----------------------------------------
# INCLUDE ROUTERS
# -----------------------------------------

app.include_router(predict_router)
app.include_router(user_router)
app.include_router(property_router)


# -----------------------------------------
# HOME PAGE
# -----------------------------------------

@app.get("/", include_in_schema=False)
async def home():

    home_page = STATIC_DIR / "home.html"

    return FileResponse(home_page)


# -----------------------------------------
# PREDICTION PAGE
# -----------------------------------------

@app.get("/predict-page", include_in_schema=False)
async def prediction_page():

    prediction_page = STATIC_DIR / "index.html"

    return FileResponse(prediction_page)

# ---------------- AUTHENTICATION PAGES ----------------

@app.get("/register", include_in_schema=False)
async def register_page():
    return FileResponse(STATIC_DIR / "register.html")


@app.get("/login", include_in_schema=False)
async def login_page():
    return FileResponse(STATIC_DIR / "login.html")


@app.get("/forgot-password", include_in_schema=False)
async def forgot_password_page():
    return FileResponse(STATIC_DIR / "forgot-password.html")


@app.get("/reset-password/{token}", include_in_schema=False)
async def reset_password_page(token: str):
    return FileResponse(STATIC_DIR / "reset-password.html")


# ---------------- PROPERTY PAGES ----------------

@app.get("/sell-property", include_in_schema=False)
async def sell_property_page():
    return FileResponse(STATIC_DIR / "sell-property.html")

# ------------

@app.get("/buy-properties")
def buy_properties_page():

    return FileResponse(
        BASE_DIR / "static" / "buy-properties.html"
    )

# ------------
    
@app.get("/property-details")
def property_details_page():

    return FileResponse(
        BASE_DIR / "static" / "property-details.html"
    )

# ------------

@app.get("/my-listings")
def my_listings_page():

    return FileResponse(
        BASE_DIR / "static" / "my-listings.html"
    )
    
# ------------

@app.get("/my-enquiries")
def my_enquiries_page():
    return FileResponse(BASE_DIR / "static" / "my-enquiries.html")

# ------------

@app.get("/buyer-enquiries")
def buyer_enquiries_page():
    return FileResponse(BASE_DIR / "static" / "buyer-enquiries.html")


# -----------------------------------------
# HEALTH CHECK
# -----------------------------------------

@app.get("/health")
async def health_check():

    return {
        "success": True,
        "message": "EstateIQ API is running successfully!!!!"
    }


# -----------------------------------------
# ROOT API INFORMATION
# -----------------------------------------

@app.get("/api")
async def api_information():

    return {
        "project": "EstateIQ",
        "version": "1.0.0",
        "status": "Running",
        "available_routes": {
            "home": "/",
            "prediction_page": "/predict-page",
            "prediction_api": "/predict/",
            "register": "/user/register",
            "login": "/user/login",
            "profile": "/user/profile",
            "logout": "/user/logout",
            "documentation": "/docs",
            "health_check": "/health"
        }
    }



# from pathlib import Path

# from fastapi import FastAPI
# from fastapi.staticfiles import StaticFiles
# from fastapi.responses import FileResponse

# # Import project routes
# from routes.predict import router as predict_router
# from routes.user import router as user_router


# # -----------------------------------------
# # PROJECT PATHS
# # -----------------------------------------

# BASE_DIR = Path(__file__).resolve().parent
# STATIC_DIR = BASE_DIR / "static"


# # -----------------------------------------
# # FASTAPI APPLICATION
# # -----------------------------------------

# app = FastAPI(
#     title="EstateIQ - Real Estate Price Prediction",
#     description="Machine Learning Based Real Estate Price Prediction System",
#     version="1.0.0"
# )



# # -----------------------------------------
# # STATIC FILES
# # -----------------------------------------

# app.mount(
#     "/static",
#     StaticFiles(directory=str(STATIC_DIR)),
#     name="static"
# )


# # -----------------------------------------
# # INCLUDE ROUTERS
# # -----------------------------------------

# app.include_router(predict_router)
# app.include_router(user_router)


# # -----------------------------------------
# # HOME PAGE
# # -----------------------------------------

# @app.get("/", include_in_schema=False)
# async def home():

#     home_page = STATIC_DIR / "home.html"

#     return FileResponse(home_page)


# # -----------------------------------------
# # PREDICTION PAGE
# # -----------------------------------------

# @app.get("/predict-page", include_in_schema=False)
# async def prediction_page():

#     prediction_page = STATIC_DIR / "index.html"

#     return FileResponse(prediction_page)


# # -----------------------------------------
# # HEALTH CHECK
# # -----------------------------------------

# @app.get("/health")
# async def health_check():

#     return {
#         "success": True,
#         "message": "EstateIQ API is running successfully!!!!"
#     }


# # -----------------------------------------
# # ROOT API INFORMATION
# # -----------------------------------------

# @app.get("/api")
# async def api_information():

#     return {
#         "project": "EstateIQ",
#         "version": "1.0.0",
#         "status": "Running",
#         "available_routes": {
#             "home": "/",
#             "prediction_page": "/predict-page",
#             "prediction_api": "/predict/",
#             "register": "/user/register",
#             "login": "/user/login",
#             "profile": "/user/profile",
#             "logout": "/user/logout",
#             "documentation": "/docs",
#             "health_check": "/health"
#         }
#     }