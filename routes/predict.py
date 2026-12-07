# ==========================================
# REAL ESTATE PRICE PREDICTION
# ==========================================

from fastapi import APIRouter, HTTPException, Body
import pandas as pd
import numpy as np
import joblib

from pathlib import Path


# ==========================================
# ROUTER CONFIGURATION
# ==========================================

router = APIRouter(
    prefix="/predict",
    tags=["Prediction"]
)


# ==========================================
# LOAD TRAINED ML MODEL
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE_DIR / "final_model.pkl"

try:
    model = joblib.load(MODEL_PATH)
    print("Real Estate ML Model Loaded Successfully!")

except Exception as e:
    raise RuntimeError(f"Model Loading Error: {e}")


# ==========================================
# GET MODEL FEATURES
# ==========================================

FEATURE_COLUMNS = list(model.feature_names_in_)


# ==========================================
# PROPERTY PRICE PREDICTION API
# ==========================================

@router.post("/")

def predict_price(
    property_data: dict = Body(...)
):

    try:

        # Check missing features
        missing_features = [
            feature for feature in FEATURE_COLUMNS
            if feature not in property_data
        ]

        if missing_features:

            raise HTTPException(
                status_code=422,
                detail={
                    "message": "Missing required features",
                    "missing_features": missing_features
                }
            )


        # Convert input into DataFrame
        input_data = pd.DataFrame(
            [property_data]
        )


        # Arrange features in training order
        input_data = input_data[FEATURE_COLUMNS]


        # Make prediction
        prediction = model.predict(input_data)


        # Extract predicted price
        predicted_price = float(prediction[0])


        # Check prediction validity
        if not np.isfinite(predicted_price):

            raise ValueError("Invalid prediction generated")


        # Return response
        return {

            "success": True,

            "predicted_price": round(
                predicted_price, 2
            ),

            "message": "Property price predicted successfully!"

        }


    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Prediction Error: {str(e)}"
        )

# ==========================================
# GET MODEL FEATURES
# ==========================================

@router.get("/features")
def get_model_features():

    return {
        "success": True,
        "features": FEATURE_COLUMNS
    }
    
@router.post("/seller")
def predict_seller_price(property_data: dict = Body(...)):
    try:
        missing_features = [
            feature for feature in FEATURE_COLUMNS
            if feature not in property_data
        ]

        if missing_features:
            raise HTTPException(
                status_code=422,
                detail={
                    "message": "Missing required features",
                    "missing_features": missing_features
                }
            )

        input_data = pd.DataFrame([property_data])
        input_data = input_data[FEATURE_COLUMNS]

        prediction = model.predict(input_data)
        predicted_price = float(prediction[0])

        if not np.isfinite(predicted_price):
            raise ValueError("Invalid prediction")

        return {
            "success": True,
            "predicted_price": round(predicted_price, 2),
            "message": "AI price estimated successfully!"
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Prediction Error: {str(e)}"
        )