
web: gunicorn main:app

services:
  - type: web
    name: fiscal-do-grupo
    runtime: python
    buildCommand: pip install -r requirements.txt
    startCommand: gunicorn main:app
    healthCheckPath: /health
