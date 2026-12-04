# ToneFit AI

FastAPI backend for an AI fashion recommendation app. It covers user authentication, skin tone analysis, product and brand management, cart, payments (Stripe) and virtual try-on (MediaPipe pose).

## Tech Stack

- Python 3.10 or 3.11
- FastAPI + Uvicorn
- SQLAlchemy + MySQL (PyMySQL)
- MediaPipe, OpenCV, EasyOCR, NumPy
- AWS S3 (boto3) for product images
- Stripe for payments

## Prerequisites

- Python 3.10 or 3.11 (MediaPipe and EasyOCR may fail on newer versions)
- MySQL Server running locally (port 3306)
- Git

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/haniamugheez/tonefit_ai.git
cd tonefit_ai
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

`requirements.txt` does not list every package the project imports, so install the extra ones too:

```bash
pip install -r requirements.txt
pip install pymysql python-dotenv python-jose passlib bcrypt boto3 stripe requests python-multipart "pydantic[email]"
```

### 4. Create the local MySQL database

```sql
CREATE DATABASE tonefit_db;
```

### 5. Configure environment variables

Create a `.env` file in the project root:

```env
DATABASE_URL=mysql+pymysql://root:YOUR_MYSQL_PASSWORD@127.0.0.1:3306/tonefit_db
JWT_SECRET=any_long_random_string
AWS_ACCESS_KEY_ID=your_aws_key
AWS_SECRET_ACCESS_KEY=your_aws_secret
AWS_REGION=eu-north-1
STRIPE_API_KEY=your_stripe_test_key
```

AWS and Stripe keys are only needed for product images and payments. The rest of the API runs without them.

### 6. Point the app to your local database

`Authentication/database.py` currently connects to a remote AWS RDS instance. For local use, replace its contents with:

```python
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    pool_recycle=3600,
    connect_args={"connect_timeout": 60},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### 7. Create the tables

Tables are created automatically when the server starts. To create them manually:

```bash
python -m Authentication.init_db
```

### 8. Run the server

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

## Access the app

| What            | URL                              |
|-----------------|----------------------------------|
| API root        | http://127.0.0.1:8000/           |
| Swagger docs    | http://127.0.0.1:8000/docs       |

To test from a phone or another device on the same Wi-Fi, run with `--host 0.0.0.0` and use your computer's local IP.

## Quick test flow (Swagger)

1. `POST /register` to create a user.
2. `POST /verify-otp` with OTP `123456` (testing bypass).
3. `POST /login`, then click **Authorize** in Swagger and paste the token.
4. `POST /skintone/...` to upload a photo, then `GET /recommendations?category=Party Wear`.

## Project Structure

```
tonefit_ai/
├── main.py                              # App entry point
├── Authentication/                      # Auth, JWT, DB models, schemas
├── Skintone_analysis_recommendation/    # Skin tone detection
├── Product_Management/                  # Products and brands (S3)
├── Cart_Management/                     # Cart
├── Payment_Management/                  # Stripe payments
├── TryOn_Management/                    # Virtual try-on (MediaPipe)
├── models/                              # pose_landmarker_heavy.task
├── static/                              # Uploaded images
└── requirements.txt
```

## Troubleshooting

- **`ModuleNotFoundError`**: run the extra `pip install` command from step 3.
- **MySQL connection error**: check that MySQL is running and the password in `DATABASE_URL` is correct.
- **First run is slow**: EasyOCR and MediaPipe download model files the first time.
- **Port already in use**: use `--port 8001`.
