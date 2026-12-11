ZEEYAAH PISONET AND COMPUTER PARTS — ONLINE REPAIR APPOINTMENT SYSTEM
=====================================================================

1. RUN ON LOCALHOST & SHOP WIFI ONLY:
   - Double-click: start_local.bat
   - Open: http://localhost:5000
   - Admin Dashboard: http://localhost:5000/admin (Default PIN: 1234)

2. RUN ON LOCALHOST + LIVE PUBLIC INTERNET URL (CLOUDFLARE TUNNEL):
   - Double-click: start_live.bat
   - Copy the generated https://....trycloudflare.com link to share with customers.

3. DEPLOY 24/7 TO RENDER CLOUD (WITHOUT KEEPING PC ON):
   - Upload all files inside this folder to a GitHub repository.
   - Create a New Web Service on https://render.com connected to that repo.

4. CUSTOMIZE SETTINGS:
   - Open app.py in Notepad/VS Code and edit the CONFIG section at the top
     (ADMIN_PIN, PRICE_LIST, SMTP_EMAIL, or SEMAPHORE_API_KEY).
