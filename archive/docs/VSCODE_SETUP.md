# Step-by-Step Guide: Running Hospital Queue System in VS Code

## Prerequisites
- VS Code installed
- Python 3.x installed (you have Python 3.12.1 ✓)
- Internet connection (for installing packages)

---

## Step 1: Open Project in VS Code

1. **Open VS Code**
2. Click **File** → **Open Folder** (or press `Ctrl+K, Ctrl+O`)
3. Navigate to: `C:\Users\Dhananjay Kasekar\Desktop\cyber batch p`
4. Click **Select Folder**

---

## Step 2: Select Python Interpreter

1. Press `Ctrl+Shift+P` to open Command Palette
2. Type: `Python: Select Interpreter`
3. Select your Python 3.12.1 interpreter
   - If not visible, click "Enter interpreter path..." and browse to your Python installation

---

## Step 3: Open Terminal in VS Code

**Option A:** Press `` Ctrl+` `` (backtick key)

**Option B:** 
- Click **Terminal** → **New Terminal** from menu
- Or click **View** → **Terminal**

The terminal will open at the bottom of VS Code.

---

## Step 4: Install Dependencies

In the VS Code terminal, run:

```powershell
pip install -r requirements.txt
```

**Or install individually:**
```powershell
pip install Flask
```

**Expected output:**
```
Successfully installed Flask-3.0.0 Werkzeug-3.0.1 ...
```

---

## Step 5: Run the Application

### Option A: Using Terminal (Recommended)

In the VS Code terminal, type:

```powershell
python app.py
```

**Or if `python` doesn't work:**
```powershell
py app.py
```

### Option B: Using VS Code Run Button

1. Open `app.py` file
2. Click the **▶️ Run** button that appears at the top-right of the editor
3. Or press `F5` (may ask to create launch.json - select "Python File")

### Option C: Using Debug Panel

1. Press `Ctrl+Shift+D` to open Debug panel
2. Click **create a launch.json file** (if first time)
3. Select **Python File**
4. Press `F5` to start debugging

---

## Step 6: Verify Application is Running

You should see output like this in the terminal:

```
 * Serving Flask app 'app'
 * Debug mode: on
WARNING: This is a development server...
 * Running on http://127.0.0.1:5000
Press CTRL+C to quit
```

---

## Step 7: Open in Browser

1. **Keep the terminal open** (don't close it!)
2. Open your web browser
3. Go to: **http://localhost:5000** or **http://127.0.0.1:5000**

---

## Step 8: Test the Application

### For Patients:
1. You'll see the registration form
2. Fill in:
   - Patient Name
   - Department (select from dropdown)
   - Symptoms
3. Click **Register**
4. You'll receive a token number
5. Click **View Queue** to see your position

### For Doctors:
1. Click **Doctor Login** (or go to `/login`)
2. Enter credentials:
   - **Username:** `doctor`
   - **Password:** `doctor123`
3. Click **Login**
4. You'll see the dashboard with:
   - Statistics
   - Next patient in queue
   - Current patient in consultation
5. Click **Call Next Patient** to start consultation
6. Click **Mark as Completed** when done

---

## Quick Reference Commands

### Start the app:
```powershell
python app.py
```

### Stop the app:
- Press `Ctrl+C` in the terminal

### Check if Flask is installed:
```powershell
pip show Flask
```

### Reinstall dependencies:
```powershell
pip install -r requirements.txt --upgrade
```

---

## VS Code Extensions (Optional but Recommended)

Install these extensions for better experience:

1. **Python** (by Microsoft) - Python language support
2. **Python Debugger** - Debugging support
3. **Flask** - Flask snippets and support

**To install:**
- Press `Ctrl+Shift+X` to open Extensions
- Search for "Python" and install
- Search for "Flask" and install

---

## Troubleshooting

### Problem: "python is not recognized"
**Solution:**
```powershell
py app.py
```
Or add Python to PATH in system environment variables.

### Problem: "ModuleNotFoundError: No module named 'flask'"
**Solution:**
```powershell
pip install Flask
```

### Problem: "Port 5000 already in use"
**Solution 1:** Close other Flask apps
**Solution 2:** Change port in `app.py`:
```python
app.run(debug=True, port=5001)
```
Then access: `http://localhost:5001`

### Problem: Terminal shows errors
**Solution:** Make sure you're in the correct directory:
```powershell
cd "C:\Users\Dhananjay Kasekar\Desktop\cyber batch p"
```

### Problem: Database errors
**Solution:** The SQLite database (`hospital.db`) is created automatically. If issues occur, delete `hospital.db` and restart the app.

---

## VS Code Features You Can Use

### 1. **Integrated Terminal**
- Split terminal: `Ctrl+\`
- New terminal: `Ctrl+Shift+` ` (backtick)

### 2. **Debugging**
- Set breakpoints: Click left of line numbers
- Press `F5` to start debugging
- Use debug console to inspect variables

### 3. **Code Navigation**
- `Ctrl+P` - Quick file open
- `Ctrl+F` - Find in file
- `Ctrl+Shift+F` - Find in all files
- `F12` - Go to definition

### 4. **Git Integration**
- View changes: Click Source Control icon (left sidebar)
- Commit changes: Write message and press `Ctrl+Enter`

---

## Project Structure in VS Code

```
cyber batch p/
├── app.py              ← Main Flask app (SQLite)
├── app_mysql.py        ← MySQL version (if using XAMPP)
├── requirements.txt    ← Dependencies
├── database.sql        ← MySQL schema (if needed)
├── hospital.db         ← SQLite database (auto-created)
└── templates/          ← HTML templates
    ├── base.html
    ├── register.html
    ├── login.html
    ├── dashboard.html
    ├── queue.html
    └── success.html
```

---

## Tips for VS Code

1. **Auto-save:** Enable in File → Auto Save
2. **Format on Save:** Install Python extension, enable in settings
3. **Terminal:** Right-click terminal → "Split Terminal" to run multiple commands
4. **Live Reload:** Flask debug mode auto-reloads on code changes
5. **IntelliSense:** VS Code provides code completion for Flask

---

## Next Steps

Once running:
- ✅ Test patient registration
- ✅ Test doctor login
- ✅ Test queue management
- ✅ Customize templates in `templates/` folder
- ✅ Modify routes in `app.py`

---

## Summary

1. Open folder in VS Code
2. Select Python interpreter (`Ctrl+Shift+P` → "Python: Select Interpreter")
3. Open terminal (`` Ctrl+` ``)
4. Install dependencies: `pip install -r requirements.txt`
5. Run: `python app.py`
6. Open browser: `http://localhost:5000`
7. Keep terminal open while using the app

**That's it! Your Hospital Queue Management System is now running in VS Code! 🎉**
