# ✈️ AI Travel Planner (Hybrid RAG + Real-Time APIs)

An intelligent, production-ready travel planning system that combines **Persistent User Memory**, **Hybrid Vector Search**, and **Real-Time World Data** to generate personalized, budget-aware itineraries.

![Architecture Diagram](https://mermaid.ink/svg/pako:eNqVVMtOwzAQ_JWVTxVqD-QHHLhVvYA48FCHXmxs7STWjtclbaqiv86mSZM2RURyid9rz8zOrGfLSVvF69pX_mY57Z-G_vXW3_U9N6f-Tff_f-3f-p_jVnZ7-Zmdnv5mZ2e_mdnY7-XndpP9bn5_v-m3AzeX7U978W-pnd56_mZvpzf-pS-_v-ZfB-9G_rN9B8_v-D_N7_S-7vN_Z7-Xv9p_OnZ--_kbup3f8n-Xf-7m_08LPM_f4W_28N4hPHwO4vKxN9W-z0N6uWvxE9N8YI8vV_16uW_5I_M_Mv899vg-e3yfwL-t9f1-gP_W3v8P8P9vP58g-z7Mv_W2Pvz_x3D6vOvyEz1_08ufI_88f9H7P8v_H_i9_H8B-f8Z-P_O-v8Z-B_68v8p5O8z_D_P__H8X8_f_PAnS79p8f_O_P8D_68v_59C_jzD_7P8H8_P_fCPv_z5S7-p8_fOfP_A__vL_6dQv87w_yf_n87P_fS_A_T_Cf5_L_8f_P9vPv_zF3_b5vef_P8D_-_P_59B_TPD_5_8fzo_96s_ANt_X99_-S8AFA)

---

## 🌟 Core Features

- **🧠 Persistent User Profile**: After every trip, the system "learns" from your choices (budget preferences, hotel tiers, activity types) and updates a persistent vector in ChromaDB. Trip #2 will remember you preferred cheaper hotels in Trip #1.
- **📊 Tiered Budget Tracking**: Dynamic re-planning based on your budget ($500 = budget, $2000 = mid, $5000+ = luxury). Itinerary costs are calculated in real-time.
- **🌍 100% Real-Time Data**:
  - **Hotels/Restaurants**: Ratings, user reviews, photos, and addresses via **Google Places API**.
  - **Routes**: Real distances (km) and travel durations (mins) via **Google Directions API**.
  - **Weather**: Live forecasts via **Open-Meteo** (Free, no-key).
  - **Attractions**: Detailed descriptions and history via **Wikipedia API**.
  - **Flights**: Realistic price and duration estimations via **Ollama (Phi-3.5)**.
- **📱 Multi-Platform UI**: 
  - **Next.js 15 PWA**: Installable mobile app with glassmorphism design.
  - **Streamlit**: Fast dashboard for quick iterations.

---

## 🛠 Tech Stack

- **Backend**: Python 3.11+, FastAPI, LangGraph, LangChain.
- **Database**: ChromaDB (Vector store for RAG & User Profiles).
- **LLMs**: Ollama (Phi-3.5) for entity extraction and complex reasoning.
- **Frontend**: Next.js 15 (Tailwind CSS, TypeScript), Streamlit.
- **Deployment**: Docker, Docker Compose.

---

## 🏗 System Architecture

```mermaid
graph TD
    User([User]) --> Streamlit[Streamlit UI :8501]
    User --> NextJS[Next.js PWA :3000]
    
    Streamlit --> Backend[FastAPI Backend :8000]
    NextJS --> Backend
    
    subgraph "Backend (LangGraph)"
        Backend --> Extraction[Ollama: Entity Extraction]
        Extraction --> Searcher[ChromaDB: RAG Search]
        Searcher --> Builder[Itinerary Builder]
        
        subgraph "Real-Time APIs"
            Builder --> GPlaces[Google Places]
            Builder --> GDir[Google Directions]
            Builder --> OMeteo[Open-Meteo Weather]
            Builder --> Wiki[Wikipedia API]
            Builder --> GGeocode[Google Geocoding]
        end
        
        Builder --> ProfileUpdater[Profile Vector Updater]
        ProfileUpdater --> Chroma[(ChromaDB: User Profiles)]
    end
    
    subgraph "External Models"
        Extraction --> OllamaSrv[Ollama: Phi-3.5]
        Builder --> OllamaSrv
    end
```

---

## 🚀 Quick Start

### Prerequisites
- [Ollama](https://ollama.com) installed and running.
- [Python 3.11+](https://www.python.org/)
- [Node.js 20+](https://nodejs.org/)

### 1. Setup Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: .\venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### 2. Setup Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev
```

### 3. Open the App
- **Next.js PWA**: `http://localhost:3000`
- **Streamlit**: `http://localhost:8501`

---

Environment variable in `backend/.env` or root `.env`:
- `GOOGLE_MAPS_API_KEY`: Required for Places and Directions.
- `OPENWEATHER_API_KEY`: (Optional) Open-Meteo is used by default for free access.

---

## 🧪 Testing
Run the automated integration test to verify real-time data flow:
```bash
python test_real_data.py
```

---

## 📄 License
MIT License. Created with ❤️ for AI Travel Planning.
