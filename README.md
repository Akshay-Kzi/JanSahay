# JanSahay - AI-Powered Government Service Navigator

JanSahay is a hackathon prototype demonstrating an AI-powered digital assistant that simplifies citizen interaction with large-scale government digital service platforms, focusing specifically on farmer-related schemes in India.

## Key Features

1. **User Profiling Flexibility**: Accepts structured input or natural-language descriptions to parse eligibility.
2. **Offline Scheme Discovery**: Quickly filters a local dataset of farmer schemes using precise rule-based matching.
3. **Mandi Price Integration**: Fetches live market data (placeholder approach) based on user locale and crop.
4. **Mock Application Flow**: Provides clear, numbered steps and simulates generating an application ID (`JS-YYYY-XXX`).
5. **Real-time Status Tracking**: Allows tracking a submitted mock application in the local memory database.
6. **Government UX Specifications**: Follows strict minimalist, high-contrast UX4G design principles using HTML/CSS (no heavy frontend frameworks).

## Setup Instructions

### Prerequisites
- Python 3.8+
- internet connection (for API fetching and remote font/icons loading)

### Running Locally

1. **Navigate to the project directory**
   ```bash
   cd Project
   ```

2. **Set up Environment Variables**
   Create a `.env` file in the root directory:
   ```bash
   DATA_GOV_API_KEY=your_real_api_key_here
   ```

3. **Install Dependencies**
   It's recommended to use a virtual environment.
   ```bash
   pip install -r requirements.txt
   ```
   *Required packages: `Flask`, `requests`, `python-dotenv`*

3. **Start the Flask Server**
   ```bash
   python app.py
   ```

4. **Access the Application**
   Open your browser and navigate to:
   ```
   http://127.0.0.1:8000
   ```

## Project Structure

- `app.py`: The single Flask application housing endpoints and simulated local data memory.
- `requirements.txt`: Python package requirements.
- `data/schemes.json`: Local simulated database of government schemes.
- `templates/index.html`: The SPA UI.
- `static/css/style.css`: Clean, standard Gov-grade styling.
- `static/js/main.js`: Core frontend logic and API integration.

## Notes on API Implementation

The `data.gov.in` Mandi price API (`/api/mandi-price`) is set up to call the actual data.gov endpoints but is provided a placeholder API key. It gracefully falls back to a standardized "Live market data currently unavailable" message if the request fails, simulating a robust failure state.
