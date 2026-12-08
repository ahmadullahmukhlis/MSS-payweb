from fastapi import Response

def no_store(response:Response):
    response.headers["Cache-Control"]="private, no-store"
    response.headers["Pragma"]="no-cache"
