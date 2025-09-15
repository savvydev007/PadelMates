# from fastapi import APIRouter, Depends, Request, Response, status
# from fastapi.exceptions import HTTPException
# from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
# from log import LoggingRoute

# from database import firebase_credentials

# from internal import get_user_token

# # Initialize API Router
# router = APIRouter(route_class=LoggingRoute)


# @router.post("/", include_in_schema=True)
# async def get_token(
#     rqst: Request,
#     res: Response,
#     credential: HTTPAuthorizationCredentials = Depends(HTTPBearer(auto_error=False)),
# ):
#     if firebase_credentials is None:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Bearer authentication is needed",
#             headers={"WWW-Authenticate": 'Bearer realm="auth_required"'},
#         )

#     user_token = await get_user_token(rqst=rqst, res=res, credential=credential)
#     print(type(user_token), user_token)
#     return user_token
