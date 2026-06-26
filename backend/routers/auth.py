import random
import string
from datetime import timedelta, datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Response, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import update

from utils.rate_limit import limiter
from database import get_db
from models.user import User, RefreshToken
from schemas.auth import UserCreate, UserResponse, Token, VerifyRequest, ForgotPasswordRequest, ResetPasswordRequest
from services.email_service import send_verification_email, send_password_reset_email
from utils.auth import get_password_hash, verify_password, create_access_token, create_refresh_token, get_current_user
from config import settings

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/register", response_model=UserResponse)
@limiter.limit("5/minute")
async def register(request: Request, user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    # Check if user exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
        
    # Create new user
    hashed_password = get_password_hash(user_data.password)
    # Generate 6-digit verification code
    verification_code = ''.join(random.choices(string.digits, k=6))
    
    new_user = User(
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=user_data.full_name,
        hashed_verification_code=get_password_hash(verification_code),
        is_verified=False
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    # Send email in background (or asynchronously)
    await send_verification_email(new_user.email, verification_code)
    
    return new_user

@router.post("/login", response_model=Token)
@limiter.limit("5/minute")
async def login(request: Request, response: Response, form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email not verified. Please check your inbox for the verification code.",
        )
        
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    
    refresh_token = create_refresh_token()
    family_id = create_refresh_token()
    expires_at = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    
    db_refresh = RefreshToken(
        user_id=user.id,
        token=refresh_token,
        family_id=family_id,
        expires_at=expires_at
    )
    db.add(db_refresh)
    await db.commit()
    
    is_production = settings.ENVIRONMENT == "production"
    
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=is_production,
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=is_production,
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/refresh")
async def refresh_token(request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="Refresh token missing")
        
    result = await db.execute(select(RefreshToken).where(RefreshToken.token == token))
    db_token = result.scalar_one_or_none()
    
    if not db_token:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
        
    if db_token.is_revoked:
        # Replay Attack Detected! Revoke entire family.
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == db_token.family_id)
            .values(is_revoked=True)
        )
        await db.commit()
        response.delete_cookie("access_token")
        response.delete_cookie("refresh_token")
        raise HTTPException(status_code=401, detail="Session compromised. Please log in again.")
        
    if db_token.expires_at < datetime.now(timezone.utc).replace(tzinfo=None):
        raise HTTPException(status_code=401, detail="Refresh token expired")
        
    db_token.is_revoked = True
    new_refresh_token = create_refresh_token()
    expires_at = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    
    new_db_token = RefreshToken(
        user_id=db_token.user_id,
        token=new_refresh_token,
        family_id=db_token.family_id,
        expires_at=expires_at
    )
    db.add(new_db_token)
    
    user_result = await db.execute(select(User).where(User.id == db_token.user_id))
    user = user_result.scalar_one()
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data={"sub": user.email}, expires_delta=access_token_expires)
    
    await db.commit()
    
    is_production = settings.ENVIRONMENT == "production"
    
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=is_production, samesite="lax", max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60)
    response.set_cookie(key="refresh_token", value=new_refresh_token, httponly=True, secure=is_production, samesite="lax", max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60)
    
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/logout")
async def logout(request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    token = request.cookies.get("refresh_token")
    if token:
        result = await db.execute(select(RefreshToken).where(RefreshToken.token == token))
        db_token = result.scalar_one_or_none()
        if db_token:
            db_token.is_revoked = True
            await db.commit()
            
    is_production = settings.ENVIRONMENT == "production"
    response.delete_cookie(key="access_token", httponly=True, secure=is_production, samesite="lax")
    response.delete_cookie(key="refresh_token", httponly=True, secure=is_production, samesite="lax")
    return {"message": "Successfully logged out"}

@router.post("/verify")
@limiter.limit("5/minute")
async def verify_email(request: Request, verify_data: VerifyRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == verify_data.email))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        
    if user.is_verified:
        return {"message": "Email is already verified."}
        
    if not user.hashed_verification_code or not verify_password(verify_data.code, user.hashed_verification_code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification code")
        
    user.is_verified = True
    user.hashed_verification_code = None
    await db.commit()
    
    return {"message": "Email successfully verified!"}

@router.post("/forgot-password")
@limiter.limit("3/minute")
async def forgot_password(
    request: Request, 
    data: ForgotPasswordRequest, 
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()
    
    # Always return a generic message to prevent email enumeration
    message = {"message": "If an account exists with this email, a reset code has been sent."}
    
    if not user:
        return message
        
    reset_code = ''.join(random.choices(string.digits, k=6))
    user.hashed_verification_code = get_password_hash(reset_code)
    await db.commit()
    
    await send_password_reset_email(user.email, reset_code)
    
    return message


@router.post("/reset-password")
@limiter.limit("3/minute")
async def reset_password(
    request: Request, 
    data: ResetPasswordRequest, 
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        
    if not user.hashed_verification_code or not verify_password(data.code, user.hashed_verification_code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset code")
        
    user.hashed_password = get_password_hash(data.new_password)
    user.hashed_verification_code = None
    await db.commit()
    
    return {"message": "Password successfully reset. You can now log in."}


@router.get("/me", response_model=UserResponse)
async def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user
