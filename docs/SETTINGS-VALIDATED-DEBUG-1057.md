# Fail fast on malformed debug environment configuration

APP_DEBUG accepts explicit true/false and 1/0 values, ignoring surrounding whitespace and case. Invalid settings fail at startup instead of silently changing behavior.
