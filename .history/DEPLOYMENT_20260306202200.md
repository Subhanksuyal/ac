# Deployment to PythonAnywhere

## Step 1: Create PythonAnywhere Account
1. Go to [PythonAnywhere.com](https://www.pythonanywhere.com/)
2. Click "Sign Up" and create a free account
3. Choose "Beginner" account (free tier)

## Step 2: Upload Files
1. Log into PythonAnywhere
2. Go to the **Files** tab
3. Create a new folder called `nurse_rounding`
4. Upload the following files:
   - `app.py`
   - Create a `templates` folder and upload all HTML files
   - Create a `static` folder and upload `style.css`

## Step 3: Set up WSGI Configuration
1. Go to the **Web** tab
2. Click "Add a new web app"
3. Select "Flask" and choose Python version (3.9 or 3.10)
4. Click through the configuration

## Step 4: Edit WSGI File
1. In the Web tab, click on the WSGI file link
2. Replace the content with:

```python
import sys
path = '/home/yourusername/nurse_rounding'
if path not in sys.path:
    sys.path.insert(0, path)

from app import app as application
```

## Step 5: Configure Static Files
1. In the Web tab, go to "Static files"
2. Add:
   - URL: `/static/` 
   - Path: `/home/yourusername/nurse_rounding/static/`

## Step 6: Create Database
1. Go to the **Consoles** tab
2. Start a Bash console
3. Run:
```bash
cd nurse_rounding
python app.py
```
This will create the database.db file

## Step 7: Reload the App
1. Go to the **Web** tab
2. Click the "Reload" button

## Your website will be live at:
```
https://yourusername.pythonanywhere.com
```

## Important Notes:
- Free tier has some limitations (no custom domain, limited hours)
- For production, consider upgrading to a paid plan
- Database will be reset on PythonAnywhere (use their MySQL for persistent storage)

