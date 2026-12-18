# Melbourne City Circle Tram Planner

An interactive web app that helps tourists explore Melbourne using the free City Circle tram (Route 35).

![City Circle Tram Planner: map of the tram loop with nearby attractions for the selected stop](docs/screenshot.png)

## The problem
Static maps and printed guides don't consider a traveller's interests, walking distances or accessibility needs, so the City Circle tram is often underused.

## Features
- Interactive map of the City Circle route and stops
- Nearby landmarks for each stop, with walking times along real footpaths
- Filters by interest: arts & culture, parks & outdoors, sport, food & drink
- Walking route from the stop to any place, drawn on the map
- Live tram positions *(planned)*
- Accessibility and multi-language support *(planned)*

## Tech stack
- Backend: Python, FastAPI, pandas, NumPy, OSMnx and NetworkX (walking network and shortest paths)
- Frontend: React, Vite, Leaflet
- Data: City of Melbourne Open Data

## Getting started

### Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate   # Windows (use source venv/bin/activate on Mac/Linux)
pip install -r requirements.txt
uvicorn main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Data sources
- Walking network: © OpenStreetMap contributors (ODbL), downloaded with OSMnx
- City Circle Tram Stops and Route, Landmarks and Places of Interest, Café, restaurant, bistro seats, Footpaths: City of Melbourne Open Data Platform (CC BY 4.0)

## Origins
Started as a data analysis use case at Deakin University (data cleaning, Folium mapping, geospatial analysis) and extended into a full application.

## Roadmap
See the Issues tab.

## License
MIT