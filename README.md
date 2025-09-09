System rezerwacji sal konferencyjnych
Prosty, działający system rezerwacji sal:
Sale (Rooms) – CRUD
Rezerwacje (Reservations) – tworzenie/usuwanie, walidacja konfliktów czasu
Dostępność (Availability) – wyszukiwanie wolnych sal na podany przedział czasu z filtrami
Frontend (HTML/JS) – szybki interfejs do klikania
Timezone – lokalny czas użytkownika → konwersja do UTC (domyślnie Europe/Warsaw)

Jak to działa:
Tworzymy sale (nazwa, pojemność, wyposażenie…).
Rezerwujemy salę podając lokalny start/koniec i strefę (Europe/Warsaw). Backend konwertuje je do UTC i zapisuje.
Przy tworzeniu rezerwacji system sprawdza konflikty:

istniejąca.start_utc < nowa.end_utc  AND  istniejąca.end_utc > nowa.start_utc

Jeśli konflikt ≠ brak rezerwacji.

Dostępność: system filtruje sale (pojemność, projektor, wyposażenie) i usuwa te, które mają konflikt w danym przedziale.
Frontend (statyczny HTML/JS) mówi do backendu przez REST.

Struktura projektu
glp-rooms/
├─ backend/
│  ├─ app.py
│  ├─ db.py
│  ├─ models.py
│  ├─ schemas.py
│  ├─ time_utils.py
│  ├─ requirements.txt
│  └─ data.db
├─ frontend/
│  ├─ index.html
│  ├─ styles.css
│  └─ app.js 
├─ .gitignore
└─ README.md               

Start:

Wymagania: Python 3.10+

cd "ścieżka do projektu\glp-rooms"

python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1

pip install -r backend\requirements.txt

# uruchom backend
uvicorn backend.app:app --reload

Sprawdzić w przeglądarce:
http://127.0.0.1:8000/health → powinno być {"status":"ok","db_url":"sqlite:///.../backend/data.db"}
http://127.0.0.1:8000/docs → interaktywne API

W drugim oknie PowerShell:

cd "ścieżka do projektu\glp-rooms\frontend"
python -m http.server 5500

Otwórzyć: http://127.0.0.1:5500/

W polu Backend URL wpisać http://127.0.0.1:8000 i kliknąć Ping 
powinno pokazać ok



Testowanie:
scenariusz:

Utwórzyć Sala A i Sala B.
Zarezerwować Sala A 10:00–11:00 (Europe/Warsaw).
Spróbować zarezerwować Sala A 10:30–11:30 → 409 (konflikt).
Sprawdzić dostępność 10:30–11:30 → powinna pojawić się Sala B.
Zarezerwować Sala B 10:30–11:30 → ok.
Ponowna dostępność w tym przedziale → pusto.
