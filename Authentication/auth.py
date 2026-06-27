# from passlib.context import CryptContext
# from datetime import datetime, timedelta
# from jose import jwt
# import hashlib

# SECRET_KEY = "change_this_to_a_random_secret_in_prod"
# ALGORITHM = "HS256"
# ACCESS_TOKEN_EXPIRE_MINUTES = 30

# pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# def _prehash(password: str) -> str:
#     return hashlib.sha256(password.encode("utf-8")).hexdigest()

# def hash_password(password: str) -> str:
#     return pwd_context.hash(_prehash(password))

# def verify_password(password: str, hashed: str) -> bool:
#     return pwd_context.verify(_prehash(password), hashed)

# def create_access_token(data: dict, expires_minutes: int = ACCESS_TOKEN_EXPIRE_MINUTES) -> str:
#     to_encode = data.copy()
#     expire = datetime.utcnow() + timedelta(minutes=expires_minutes)
#     to_encode.update({"exp": expire})
#     return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# from passlib.context import CryptContext
# from datetime import datetime, timedelta
# from jose import jwt, JWTError
# import hashlib
# from fastapi import Depends, HTTPException, status
# from fastapi.security import OAuth2PasswordBearer
# from sqlalchemy.orm import Session
# import Authentication.database as database, Authentication.models as models # Ensure these exist

# SECRET_KEY = "change_this_to_a_random_secret_in_prod"
# ALGORITHM = "HS256"
# ACCESS_TOKEN_EXPIRE_MINUTES = 30

# pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
# oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# def _prehash(password: str) -> str:
#     return hashlib.sha256(password.encode("utf-8")).hexdigest()

# def validate_password(password: str) -> bool:
#     """Password ko validate karo pehle hash karne se"""
#     if not password:
#         raise ValueError("Password cannot be emptys")
    
#     if len(password) < 8:
#         raise ValueError("Password should be at least 8 characters long")
    
#     # SHA256 hexdigest 64 bytes hota hai jo bcrypt ke limit se safe hai
#     # Lekin extra safety check karo
#     if len(password) > 100:
#         raise ValueError("Password is too long. Please choose a shorter password.")
    
#     return True

# # Phir hash_password() ko yeh se replace karo:
# def hash_password(password: str) -> str:
#     validate_password(password)  # Yeh line ADD KARO
#     return pwd_context.hash(_prehash(password))

# def verify_password(password: str, hashed: str) -> bool:
#     return pwd_context.verify(_prehash(password), hashed)

# def create_access_token(data: dict, expires_minutes: int = ACCESS_TOKEN_EXPIRE_MINUTES) -> str:
#     to_encode = data.copy()
#     expire = datetime.utcnow() + timedelta(minutes=expires_minutes)
#     to_encode.update({"exp": expire})
#     return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# # Is function ko verify karein ke email crud se kaise aa raha hai
# def get_current_user(db: Session = Depends(database.get_db), token: str = Depends(oauth2_scheme)):
#     credentials_exception = HTTPException(
#         status_code=status.HTTP_401_UNAUTHORIZED,
#         detail="Could not validate credentials",
#         headers={"WWW-Authenticate": "Bearer"},
#     )
#     try:
#         payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
#         email: str = payload.get("sub")
#         if email is None:
#             raise credentials_exception
#     except JWTError:
#         raise credentials_exception
    
#     # Direct model query (Circular import se bachne ke liye crud ki jagah yahan direct use karein)
#     user = db.query(models.User).filter(models.User.email == email).first()
#     if user is None:
#         raise credentials_exception
#     return user


# # Phir authenticate_user() ko yeh se replace karo:
# def authenticate_user(db: Session, email: str, password: str):
#     user = db.query(models.User).filter(
#         models.User.email == email, 
#         models.User.is_deleted == False  # Yeh line ADD KARO
#     ).first()
#     if not user:
#         return False
#     if not verify_password(password, user.password):
#         return False
#     return user

# import hashlib
# from datetime import datetime, timedelta
# from jose import jwt, JWTError
# from passlib.context import CryptContext
# from fastapi import Depends, HTTPException, status, APIRouter
# from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
# from sqlalchemy.orm import Session
# import Authentication.database as database
# import Authentication.models as models


# SECRET_KEY = "change_this_to_a_random_secret_in_prod"
# ALGORITHM = "HS256"
# ACCESS_TOKEN_EXPIRE_MINUTES = 30

# pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# # Yeh line Swagger UI mein login button / authorize popup chalane ke liye zaroori hai
# # oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")
# oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# router = APIRouter(tags=["Authentication"])

# def _prehash(password: str) -> str:
#     return hashlib.sha256(password.encode("utf-8")).hexdigest()

# def validate_password(password: str) -> bool:
#     if not password:
#         raise ValueError("Password cannot be empty")
#     if len(password) < 8:
#         raise ValueError("Password should be at least 8 characters long")
#     if len(password) > 100:
#         raise ValueError("Password is too long.")
#     return True

# def hash_password(password: str) -> str:
#     validate_password(password)
#     return pwd_context.hash(_prehash(password))

# def verify_password(password: str, hashed: str) -> bool:
#     return pwd_context.verify(_prehash(password), hashed)

# def create_access_token(data: dict, expires_minutes: int = ACCESS_TOKEN_EXPIRE_MINUTES) -> str:
#     to_encode = data.copy()
#     expire = datetime.utcnow() + timedelta(minutes=expires_minutes)
#     to_encode.update({"exp": expire})
#     return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# def authenticate_user(db: Session, email: str, password: str):
#     user = db.query(models.User).filter(
#         models.User.email == email, 
#         models.User.is_deleted == False
#     ).first()
#     if not user:
#         return False
#     if not verify_password(password, user.password):
#         return False
#     return user

# # CURRENT USER DEPENDENCY (Isi se endpoints par lock icon aayega)
# def get_current_user(db: Session = Depends(database.get_db), token: str = Depends(oauth2_scheme)):
#     credentials_exception = HTTPException(
#         status_code=status.HTTP_401_UNAUTHORIZED,
#         detail="Could not validate credentials",
#         headers={"WWW-Authenticate": "Bearer"},
#     )
#     try:
#         payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
#         email: str = payload.get("sub")
#         if email is None:
#             raise credentials_exception
#     except JWTError:
#         raise credentials_exception
    
#     user = db.query(models.User).filter(models.User.email == email).first()
#     if user is None:
#         raise credentials_exception
#     return user

# SWAGGER-COMPATIBLE LOGIN ENDPOINT
# @router.post("/login")
# def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(database.get_db)):
#     # Swagger username field mein email bhejta hai
#     user = authenticate_user(db, email=form_data.username, password=form_data.password)
#     if not user:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED, 
#             detail="Incorrect email or password"
#         )
        
#     access_token = create_access_token(data={"sub": user.email})
#     return {"access_token": access_token, "token_type": "bearer"}

# SWAGGER-COMPATIBLE LOGIN ENDPOINT (With OTP & Delete Validations)
# @router.post("/login")
# def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(database.get_db)):
#     user = authenticate_user(db, email=form_data.username, password=form_data.password)
    
#     if not user:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED, 
#             detail="Incorrect email or password"
#         )
    
#     # Check 1: Account Deleted to nahi hai?
#     if hasattr(user, 'is_deleted') and user.is_deleted:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED, 
#             detail="This account has been deleted"
#         )

#     # Check 2: OTP Verify ki hui hai?
#     if hasattr(user, 'is_active') and not user.is_active:
#         raise HTTPException(
#             status_code=status.HTTP_403_FORBIDDEN, 
#             detail="Please verify your OTP first"
#         )
        
#     access_token = create_access_token(data={"sub": user.email})
#     return {"access_token": access_token, "token_type": "bearer"}

import hashlib
from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status, APIRouter
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
import Authentication.database as database
import Authentication.models as models
import bcrypt


SECRET_KEY = "change_this_to_a_random_secret_in_prod"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ✅ FIX 3: tokenUrl changed to "auth/login" so Swagger Authorize button works
# The /auth/login endpoint below accepts form-data (which Swagger sends)
# oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/swagger-login")

# auth.py mein ye change karein:
#oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

router = APIRouter(tags=["Authentication"])

# def _prehash(password: str) -> str: --old code --
#     return hashlib.sha256(password.encode("utf-8")).hexdigest()


# def validate_password(password: str) -> bool:
#     if not password:
#         raise ValueError("Password cannot be empty")
#     if len(password) < 8:
#         raise ValueError("Password should be at least 8 characters long")
#     if len(password) > 100:
#         raise ValueError("Password is too long.")
#     return True

def _prehash(password: str) -> bytes:
    # SHA256 hex = 64 chars, bcrypt ki 72 byte limit se safely under
    return hashlib.sha256(password.encode("utf-8")).hexdigest().encode("utf-8")

def validate_password(password: str) -> bool:
    if not password:
        raise ValueError("Password cannot be empty")
    if len(password) < 8:
        raise ValueError("Password should be at least 8 characters long")
    # Bcrypt ki limit 72 hai, isliye 72 se zyada allow na karna hi behtar hai
    if len(password) > 72:
        raise ValueError("Password cannot be longer than 72 characters")
    return True

# def hash_password(password: str) -> str:  --old code--
#     validate_password(password)
#     return pwd_context.hash(_prehash(password))


# def verify_password(password: str, hashed: str) -> bool: --old code -- 
#     return pwd_context.verify(_prehash(password), hashed)
 
def hash_password(password: str) -> str:
    validate_password(password)
    hashed = bcrypt.hashpw(_prehash(password), bcrypt.gensalt())
    return hashed.decode("utf-8")

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(_prehash(password), hashed.encode("utf-8"))



def create_access_token(data: dict, expires_minutes: int = ACCESS_TOKEN_EXPIRE_MINUTES) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=expires_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def authenticate_user(db: Session, email: str, password: str):
    # ✅ FIX 1: "is_deleted == False" does NOT match NULL in SQL.
    # New users have is_deleted = NULL (not set), so they were NEVER found → "Invalid password"
    # Fix: use "is_deleted != True" which correctly matches both False AND NULL
    user = db.query(models.User).filter(
        models.User.email == email,
        models.User.is_deleted != True   # ← FIXED (was: is_deleted == False)
    ).first()
    if not user:
        return False
    if not verify_password(password, user.password):
        return False
    return user


# def get_current_user(db: Session = Depends(database.get_db), token: str = Depends(oauth2_scheme)):
#     credentials_exception = HTTPException(
#         status_code=status.HTTP_401_UNAUTHORIZED,
#         detail="Could not validate credentials",
#         headers={"WWW-Authenticate": "Bearer"},
#     )
#     try:
#         payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
#         email: str = payload.get("sub")
#         if email is None:
#             raise credentials_exception
#     except JWTError:
#         raise credentials_exception

#     user = db.query(models.User).filter(models.User.email == email).first()
#     if user is None:
#         raise credentials_exception
#     return user


def get_current_user(db: Session = Depends(database.get_db), token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # Debugging: Print token to console
        print(f"DEBUG: Received Token: {token}") 
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError as e:
        print(f"DEBUG: JWT Error: {e}") # Yeh console mein dikhayega ke galti kahan hai
        raise credentials_exception

    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise credentials_exception
    return user

# ✅ FIX 3: This endpoint accepts FORM DATA (what Swagger Authorize button sends).
# It is registered at /auth/login because main.py does: include_router(auth_router, prefix="/auth")
@router.post("/login")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(database.get_db)
):
    """
    Swagger Authorize button uses this endpoint (form-data format).
    Enter your EMAIL in the 'username' field and your password in 'password'.
    """
    # Swagger sends email in the 'username' field
    user = authenticate_user(db, email=form_data.username, password=form_data.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )

    # Check: Account deleted?
    if hasattr(user, 'is_deleted') and user.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This account has been deleted"
        )

    # Check: OTP verified?
    if hasattr(user, 'is_active') and not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your OTP first"
        )

    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}

