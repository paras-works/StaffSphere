# StaffSphere – Employee Management System

Live Website URL: [https://staffsphere-frontend-web.onrender.com/](https://staffsphere-frontend-web.onrender.com/)

StaffSphere is a web-based Employee Management System built using Python and FastAPI. It provides a simple dashboard to manage employee records through REST APIs.

## Features

- Add, view, update and delete employees.
- Search employees by name.
- Filter employees by department.
- View individual employee details.
- Track total employee count.
- Validate request data using Pydantic.

## Technologies Used

- **Backend:** Python, FastAPI, Pydantic
- **Frontend:** HTML, CSS
- **Data Storage:** JSON
- **Communication:** REST API, Python Proxy Server

## Project Structure

```text
StaffSphere/
│
├── backend/
│   ├── main.py
│   └── employees.json
│
├── frontend/
│   ├── proxy_server.py
│   └── static/
│       ├── index.html
│       └── style.css
│
├── requirements.txt
├── .gitignore
└── README.md
```

## How to Run

### 1. Clone the repository

```bash
git clone <your-repository-url>
```

### 2. Navigate to the project directory

```bash
cd StaffSphere
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the Backend

Open a terminal:

```bash
cd backend
python -m uvicorn main:app --reload
```

Backend URL: http://127.0.0.1:8000

### 5. Start the Frontend

Open another terminal:

```bash
cd frontend
python proxy_server.py
```

Frontend URL: http://127.0.0.1:5500

## API Documentation

FastAPI provides interactive API documentation through Swagger UI.

After starting the backend, visit:

http://127.0.0.1:8000/docs

## Learning Outcomes

- REST API development using FastAPI.
- Validating request data using Pydantic.
- Frontend-backend integration.
- Implementing CRUD operations.
- JSON file handling and HTTP communication.
- Organizing backend and frontend code into separate directories.
- Testing API endpoints using FastAPI's interactive Swagger documentation.
- Understanding how decoupled frontend and backend applications communicate.
  
---
**Developed by Paras Chavan**
