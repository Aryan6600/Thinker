from fastapi import middleware, Request

async def ensure_user_is_logged_in(req: Request, call_next):
    
    res = await call_next(req)
    return res