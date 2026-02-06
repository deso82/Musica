#!/bin/bash

# Start Django Backend Only

echo "Starting Django Backend..."
cd backend2/musica
python manage.py runserver 0.0.0.0:8000
