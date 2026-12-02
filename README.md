# Atlas - My AI Chat App

This is a small project I'm building to learn how a web app can connect to an AI service. Right now, you can chat with Gemini or OpenAI through a simple web page.

## What I used

- HTML, CSS and plain JavaScript for the frontend
- Python and FastAPI for the backend
- Gemini or OpenAI for chat responses

I wrote the styles myself; this project does not use Bootstrap. It doesn't use SQL either. Chats are stored in the backend's memory, so they disappear when the server stops.

The Memory, Documents, Career, Tasks and Settings pages are coming soon. Sign-in and saved chat history aren't available yet.

## Run it on Windows

You need Python 3.12 and an API key for the provider you want to use.

1. Open PowerShell in this project folder.
2. Set up the Python environment and install the packages:

   ```powershell
   cd backend
   python -m venv venv
   .\venv\Scripts\pip.exe install -r requirements.txt
   ```

3. While you're still in `backend`, copy the example settings file:

   ```powershell
   Copy-Item .env.example .env
   ```

   Edit `.env` and add your Gemini or OpenAI API key. Set `AI_PROVIDER` to `gemini` or `openai`. For Gemini, also set `GEMINI_MODEL`.
4. Go back to the project folder and start both servers:

   ```powershell
   cd ..
   .\run.ps1
   ```

5. Open <http://localhost:5500> in your browser. Press Ctrl+C in PowerShell to stop the servers.

The backend health check is at <http://localhost:8000/api/health>, and the API page is at <http://localhost:8000/docs>.

Keep your API key in `backend\.env`. Don't put it in the frontend files or commit it to Git.

## Current limitations

- The app needs an internet connection and a working provider API key to reply.
- Chats are temporary and stored in memory.
- The extra sections are just placeholders for now.
