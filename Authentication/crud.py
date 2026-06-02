# from sqlalchemy.orm import Session
# from models import User
# from auth import hash_password, verify_password

# def get_user_by_username(db: Session, username: str):
#     return db.query(User).filter(User.username == username).first()

# def get_user_by_email(db: Session, email: str):
#     return db.query(User).filter(User.email == email).first()

# def create_user(db: Session, username: str, email: str, password: str):
#     user = User(username=username, email=email, password=hash_password(password))
#     db.add(user)
#     db.commit()
#     db.refresh(user)
#     return user

# def authenticate_user(db: Session, username: str, password: str):
#     user = get_user_by_username(db, username)
#     if not user or not verify_password(password, user.password):
#         return None
#     return user
# from sqlalchemy.orm import Session
# from models import User
# from auth import hash_password, verify_password

# # 1. Email ke zariye user dhoondna
# def get_user_by_email(db: Session, email: str):
#     return db.query(User).filter(User.email == email).first()

# # 2. Naya user create karna (Registration ke liye)
# def create_user(db: Session, first_name: str, last_name: str, email: str, phone_number: str, password: str):
#     db_user = User(
#         first_name=first_name,
#         last_name=last_name,
#         email=email,
#         phone_number=phone_number,
#         password=hash_password(password) # Password hamesha hash karke save karein
#     )
#     db.add(db_user)
#     db.commit()
#     db.refresh(db_user)
#     return db_user

# # 3. Authenticate user (Login ke liye)
# def authenticate_user(db: Session, email: str, password: str):
#     # Pehle email se user dhoondein
#     user = get_user_by_email(db, email)
#     if not user:
#         return None
#     # Phir password match karein
#     if not verify_password(password, user.password):
#         return None
#     return user

# ----------------- FINAL CRUD LOGIC -----------------

from sqlalchemy.orm import Session
from Authentication.models import User
from Authentication.auth import hash_password, verify_password

# 1. Email se user dhoondna
def get_user_by_email(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()

# 2. Registration Logic (Updated with is_active default)
def create_user(db: Session, user_data: dict):
    hashed_pwd = hash_password(user_data['password'])
    
    db_user = User(
        first_name=user_data['first_name'],
        last_name=user_data['last_name'],
        phone_number=user_data['phone_number'],
        email=user_data['email'],
        password=hashed_pwd,
        is_active=False  # Naya user pehle inactive hoga jab tak OTP verify na ho
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

# 3. Authentication Logic
def authenticate_user(db: Session, email: str, password: str):
    user = get_user_by_email(db, email)
    if not user:
        return None
    if not verify_password(password, user.password):
        return None
    return user

# 4. OTP Verification Logic
def verify_user_otp(db: Session, phone_number: str, otp_code: str):
    user = db.query(User).filter(User.phone_number == phone_number).first()
    # Testing ke liye '1234' rakha hai, aap yahan apni OTP logic laga sakte hain
    if user and otp_code == "1234":
        user.is_active = True
        db.commit()
        return user
    return None

# 5. Password Update (For Change/Reset Password)
def update_password(db: Session, user_id: int, new_password: str):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.password = hash_password(new_password)
        db.commit()
        return True
    return False

# 6. Profile Image Update
def update_user_image(db: Session, user_id: int, image_path: str):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.profile_image = image_path
        db.commit()

# 7. Delete User
def delete_user(db: Session, user_id: int):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        db.delete(user)
        db.commit()

def soft_delete_user(db: Session, user_id: int):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.is_deleted = True  # Hard delete ki bajaye sirf flag change kiya
        db.commit()
        return True
    return False

# 8. Reset Password Logic (Specifically for Forget Password flow)
def reset_password_with_otp(db: Session, email: str, otp_code: str, new_password: str):
    # Pehle check karein ke user exist karta hai aur deleted nahi hai
    user = db.query(User).filter(User.email == email, User.is_deleted == False).first()
    
    # # OTP Check (Abhi '1234' testing ke liye hai)
    if user and otp_code == "1234":
        user.password = hash_password(new_password)
        db.commit()
        return True
    return False

# Authenticate ko bhi update karein taake deleted user login na ho sakay
def authenticate_user(db: Session, email: str, password: str):
    # Yahan 'is_deleted == False' lazmi check karein
    user = db.query(User).filter(User.email == email, User.is_deleted == False).first()
    if not user:
        return None
    if not verify_password(password, user.password):
        return None
    return user