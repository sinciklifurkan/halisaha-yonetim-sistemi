# auth endpointleri (login, register, me)

from fastapi import APIRouter, HTTPException, status, Depends
from app.schemas.auth import LoginRequest, RegisterRequest, Token, UserOut
from app.services.auth_service import get_user_by_id, login_user, register_customer
from app.dependencies import CurrentUser, get_current_user

router = APIRouter()


@router.post("/login", response_model=Token, summary="Kullanıcı Girişi")
async def login(body: LoginRequest):
    result = await login_user(body.email, body.password)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-posta veya parola hatalı.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return result


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Müşteri Kaydı",
)
async def register(body: RegisterRequest):
    # users + customers tek transaction
    return await register_customer(body)


@router.get("/me", response_model=UserOut, summary="Oturum Bilgisi")
async def me(current_user: CurrentUser = Depends(get_current_user)):
    user = await get_user_by_id(current_user.user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kullanici bulunamadi.")
    return user
