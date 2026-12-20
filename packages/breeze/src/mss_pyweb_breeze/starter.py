"""Explicit composition of login, registration and account recovery views."""
from fastapi import APIRouter
from pyweb.breeze import breeze_router
from pyweb.breeze_recovery import recovery_router

def starter_router(*,api_prefix="/api",recovery=True):
    if type(recovery) is not bool:raise ValueError("Invalid recovery option")
    router=APIRouter()
    router.include_router(breeze_router(api_prefix=api_prefix))
    if recovery:router.include_router(recovery_router(api_prefix=api_prefix))
    return router
