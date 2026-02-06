# Musica - Quick Start Guide

## 🚀 Quick Start (Single Command)

To run both backend and frontend together:

```bash
./start.sh
```

This will start:
- **Backend** on http://localhost:8000
- **Frontend** on http://localhost:5173

Press `Ctrl+C` to stop both servers.

---

## 📋 Prerequisites

- **Python 3.11+**
- **Node.js 18+** and npm
- **Git**

---

## 🔧 Project Structure

```
Musica/
├── backend2/               # Django Backend
│   ├── musica/            # Main Django project
│   │   ├── api/           # API app (models, views, urls)
│   │   ├── musica/        # Project settings
│   │   └── manage.py      # Django management script
│   ├── requirements.txt   # Full Python dependencies (with AI packages)
│   └── requirements-minimal.txt  # Minimal dependencies (currently installed)
├── Musica/                # React Frontend (Vite)
│   ├── src/              # React source code
│   ├── public/           # Static assets
│   ├── package.json      # Node dependencies
│   └── vite.config.js    # Vite configuration
├── start.sh              # Start both servers
├── start-backend.sh      # Start backend only
└── start-frontend.sh     # Start frontend only
```

---

## 🎯 Running the Application

### Option 1: Run Both Servers Together (Recommended)

```bash
./start.sh
```

### Option 2: Run Servers Separately

**Terminal 1 - Backend:**
```bash
./start-backend.sh
# OR manually:
cd backend2/musica
python manage.py runserver 0.0.0.0:8000
```

**Terminal 2 - Frontend:**
```bash
./start-frontend.sh
# OR manually:
cd Musica
npm run dev
```

---

## 🌐 Access the Application

- **Frontend (React UI):** http://localhost:5173
- **Backend API:** http://localhost:8000
- **API Endpoints:** http://localhost:8000/api/
- **Django Admin:** http://localhost:8000/admin/ (after creating superuser)

---

## 🔑 Creating an Admin User

```bash
cd backend2/musica
python manage.py createsuperuser
```

---

## ⚙️ Current Setup Status

### ✅ Installed & Working

- Django backend (minimal packages)
- React frontend
- Database (SQLite) with migrations applied
- CORS configured
- Basic API endpoints

### ⚠️ Not Yet Installed (Optional AI Features)

The following AI packages are **not installed** to speed up setup:
- `torch` (915 MB) - PyTorch for deep learning
- `torchaudio` - Audio processing
- `transformers` - Hugging Face transformers (MusicGen)
- `diffusers` - Stable Diffusion for image generation
- `soundfile` - Audio file I/O
- `openai` - OpenAI API client

These packages are required for:
- AI music generation (MusicGen)
- AI image generation (Stable Diffusion)
- Audio processing and streaming

**To install AI packages:**
```bash
cd backend2
pip3 install -r requirements.txt
```
⚠️ Warning: This will download ~1.5 GB of packages and may take 10-30 minutes.

---

## 📚 Available API Endpoints

### Core Endpoints
- `GET /api/` - API index
- `GET /api/home-data/` - Homepage data (public songs)

### AI Features (require full installation)
- `POST /api/music-generation/` - Generate music (requires AI packages)
- `POST /api/lyrics-generation/` - Generate lyrics (returns mock data without API key)

### Song Management
- `GET /api/song-details-fetch/?id=<song_id>` - Get song details

### Utilities
- `POST /api/cors-proxy/` - CORS proxy for external requests

---

## 🛠️ Development Commands

### Backend (Django)

```bash
cd backend2/musica

# Run development server
python manage.py runserver

# Create migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Django shell
python manage.py shell

# Check for issues
python manage.py check
```

### Frontend (React + Vite)

```bash
cd Musica

# Install dependencies
npm install --legacy-peer-deps

# Run development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Lint code
npm run lint
```

---

## 🔍 Troubleshooting

### Backend Issues

**Problem:** `ModuleNotFoundError: No module named 'django'`
```bash
cd backend2
pip3 install -r requirements-minimal.txt
```

**Problem:** Migration conflicts
```bash
cd backend2/musica
rm db.sqlite3
python manage.py migrate
```

**Problem:** AI features not working
- This is expected. AI packages are not installed by default.
- To enable, run: `cd backend2 && pip3 install -r requirements.txt`

### Frontend Issues

**Problem:** `ERESOLVE` peer dependency conflicts
```bash
cd Musica
npm install --legacy-peer-deps
```

**Problem:** Port 5173 already in use
- Kill the process using the port
- Or modify `vite.config.js` to use a different port

---

## 📦 Dependencies Installed

### Backend (Minimal Setup)
- Django 5.2.7
- djangorestframework
- django-cors-headers 4.9.0
- django-import-export 4.3.10
- requests
- numpy 2.3.4

### Frontend
- React 18.3.1
- Vite 5.4.1
- TailwindCSS 3.4.13
- React Router DOM 6.26.2
- Axios (via dependencies)
- Jotai 2.10.0 (state management)
- And more (see package.json)

---

## 🎨 Features

### Current Features (Working)
- Frontend user interface
- Backend API framework
- Database models (User, Song, Lyrics, MusicGenerateRecord)
- CORS support for cross-origin requests
- RESTful API structure

### Features Requiring AI Packages
- AI-powered music generation (MusicGen)
- AI-powered lyrics generation (Ollama API)
- AI image generation for album covers (Stable Diffusion)
- Audio streaming and processing

---

## 📝 Notes

1. **Custom User Model:** The project uses a custom User model (`api.User`) which extends Django's AbstractUser.

2. **Database:** Currently using SQLite for development. For production, configure PostgreSQL in `settings.py`.

3. **Environment Variables:**
   - Backend: Configure in `backend2/musica/musica/settings.py`
   - Frontend: Configure in `Musica/.env`

4. **AI API Keys:** To enable lyrics generation with Ollama, add `OLLAMA_API_KEY` to Django settings.

5. **Frontend URL:** The frontend is configured to connect to backend at `http://127.0.0.1:8000` (see `Musica/.env`).

---

## 🤝 Contributing

The project structure has been refactored for better organization:
- Minimal dependencies installed by default
- AI features are optional
- Clear separation between backend and frontend
- Simple startup scripts for easy development

---

## 📄 License

MIT License - See the main README.md for details.

---

**Happy Coding! 🎵**
