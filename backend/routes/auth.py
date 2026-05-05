"""
Auth API Routes
"""
from fastapi import APIRouter, HTTPException
from backend.services.auth_service import auth_service, UserLoginRequest, UserRegisterRequest

router = APIRouter()

@router.post("/register")
def register(request: UserRegisterRequest):
    if len(request.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    
    success = auth_service.register(request)
    if not success:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    return {"message": "Registration successful"}

@router.post("/login")
def login(request: UserLoginRequest):
    user_info = auth_service.login(request)
    if not user_info:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    
    return {"message": "Login successful", "user": user_info}
