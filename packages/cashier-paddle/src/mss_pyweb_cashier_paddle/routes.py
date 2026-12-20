"""Opt-in assembly of independently verified Paddle webhook handlers."""
from fastapi import APIRouter
from pyweb.paddle_subscriptions import PaddleSubscriptions,webhook_router
from pyweb.paddle_payments import Payments
from pyweb.paddle_payment_routes import payment_router

def billing_router(*,subscriptions,payments):
    if not isinstance(subscriptions,PaddleSubscriptions) or not isinstance(payments,Payments):
        raise TypeError("Configured Paddle services required")
    if subscriptions.db is not payments.db:
        raise ValueError("Paddle projections must use the same database")
    router=APIRouter()
    router.include_router(webhook_router(subscriptions))
    router.include_router(payment_router(payments))
    return router
