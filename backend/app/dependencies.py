# token'dan kullanıcıyı bulma + rol kontrolleri
from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.database import fetch_one
from app.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False, description="Login cevabındaki access_token değerini girin.")


@dataclass
class CurrentUser:
    user_id: int
    role: str  # 'admin' | 'employee' | 'customer'
    email: str
    first_name: str
    last_name: str

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_staff(self) -> bool:
        return self.role in ("admin", "employee")

    @property
    def is_customer(self) -> bool:
        return self.role == "customer"


_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Oturum geçersiz veya süresi dolmuş. Lütfen tekrar giriş yapın.",
    headers={"WWW-Authenticate": "Bearer"},
)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> CurrentUser:
    if credentials is None:
        raise _UNAUTHORIZED
    payload = decode_access_token(credentials.credentials)
    if not payload or "sub" not in payload:
        raise _UNAUTHORIZED
    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError):
        raise _UNAUTHORIZED

    # rolü her seferinde db'den okuyoruz, token'a güvenmiyoruz
    row = await fetch_one(
        """
        SELECT u.user_id, r.role_name, u.email, u.first_name, u.last_name
        FROM users u
        JOIN roles r ON r.role_id = u.role_id
        WHERE u.user_id = %s
        """,
        (user_id,),
    )
    if row is None:
        raise _UNAUTHORIZED
    return CurrentUser(
        user_id=row["user_id"],
        role=row["role_name"],
        email=row["email"],
        first_name=row["first_name"],
        last_name=row["last_name"],
    )


def require_roles(*roles: str):
    # rol uymuyorsa 403

    async def checker(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Bu işlem için yetkiniz yok.")
        return user

    return checker


require_admin = require_roles("admin")
require_employee_or_admin = require_roles("admin", "employee")
require_customer = require_roles("customer")
