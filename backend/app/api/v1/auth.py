from fastapi import APIRouter, HTTPException, status
from backend.app.schemas.auth import AdminLogin, Token, AdminOut

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=Token, summary="Admin Login")
async def login(credentials: AdminLogin):
    """
    Authenticate Admin credentials and issue JWT bearer token.
    (Phase 0 stub response)
    """
    if credentials.username == "admin" and credentials.password == "admin123":
        return Token(
            access_token="stubbed_jwt_bearer_token_for_phase_0",
            token_type="bearer"
        )
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect username or password"
    )


@router.post("/logout", summary="Admin Logout")
async def logout():
    """
    Admin Logout endpoint stub.
    """
    return {"message": "Successfully logged out"}
