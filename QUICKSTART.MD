═══════════════════════════════════════════════════════════════
                    FACESECURE - QUICK START
                     Manual Setup (5 Minutes)
═══════════════════════════════════════════════════════════════

📋 PREREQUISITES:
   - Python 3.8+ installed
   - MySQL 8.0+ installed and running
   - Webcam connected

═══════════════════════════════════════════════════════════════

🔧 STEP-BY-STEP SETUP:

1️⃣  CREATE DATABASE
   ─────────────────────────────────────────────────────────
   Open MySQL command line:
   
   mysql -u root -p
   
   Run these commands:
   
   CREATE DATABASE facesecure_db;
   EXIT;


2️⃣  CONFIGURE DATABASE PASSWORD
   ─────────────────────────────────────────────────────────
   Edit file:  database/config.py
   
   Find the DB_CONFIG section (around line 35):
   
   DB_CONFIG = {
       'host': 'localhost',
       'port': 3306,
       'user': 'root',              ← Your MySQL username
       'password': 'Rohan@#5828',   ← UPDATE WITH YOUR PASSWORD!
       'database': 'facesecure_db',
   }
   
   Example:
   'password': 'MyPassword123',


3️⃣  INSTALL DEPENDENCIES
   ─────────────────────────────────────────────────────────
   Open terminal in FaceSecure folder:
   
   pip install -r requirements.txt
   
   Wait 5-10 minutes for installation.


4️⃣  INITIALIZE DATABASE
   ─────────────────────────────────────────────────────────
   Run this command:
   
   python database/db_setup.py
   
   You should see:
   ✓ Database setup completed successfully!


5️⃣  START APPLICATION
   ─────────────────────────────────────────────────────────
   Option A - Automated (Recommended):
   
   python run.py
   
   Option B - Direct:
   
   python app.py


6️⃣  ACCESS APPLICATION
   ─────────────────────────────────────────────────────────
   Open browser and go to:
   
   http://localhost:5000
   
   Click "Register" and create your account!

═══════════════════════════════════════════════════════════════

⚠️  COMMON ISSUES:

   Issue: "Module not found"
   Fix:   pip install -r requirements.txt
   
   Issue: "Database connection failed"
   Fix:   Check MySQL is running
          Check password in config.py (Step 2)
   
   Issue: "Port 5000 in use"
   Fix:   Change port in app.py:
          app.run(port=8000)
   
   Issue: "Camera not working"
   Fix:   Allow camera permission in browser

═══════════════════════════════════════════════════════════════

📁 FILE EXECUTION ORDER (Manual):

   1. database/db_setup.py      (One time - creates tables)
   2. app.py or run.py          (Every time - starts server)

═══════════════════════════════════════════════════════════════

🔑 DEFAULT ADMIN CREDENTIALS:

   Username: admin
   Email:    admin@facesecure.com
   Password: YOUR FACE (register it first!)

═══════════════════════════════════════════════════════════════

📚 FULL DOCUMENTATION:

   Project Info:   README.md
   API Docs:       See README.md for full API documentation
   Analytics:      streamlit run streamlit_face_viewer.py

═══════════════════════════════════════════════════════════════

🎬 FIRST TIME SETUP WALKTHROUGH:

   1. Register Account
      ├─ Click "Register" button
      ├─ Enter username and email
      ├─ Click "Start Face Capture"
      ├─ Position face in frame
      ├─ Capture 5 frames
      └─ Click "Register"
   
   2. Login with Face
      ├─ Click "Login" button
      ├─ Enter your username
      ├─ Position face in frame
      └─ Click "Verify & Login"
   
   3. Upload Files
      ├─ Go to Dashboard
      ├─ Drag & drop or browse files
      ├─ Supported: PDF, DOCX, TXT, PNG, JPG, GIF
      └─ Max size: 10MB
   
   4. Manage Files
      ├─ Unlock: Face verification required
      ├─ Download: Get decrypted file
      ├─ Preview: View images/text
      ├─ Lock: Secure file again
      └─ Delete: Permanently remove

═══════════════════════════════════════════════════════════════

🔍 ANALYTICS DASHBOARD (Optional):

   View facial features analysis:
   
   pip install streamlit
   streamlit run streamlit_face_viewer.py
   
   Features:
   ✓ View all users
   ✓ Analyze facial features
   ✓ Compare two users
   ✓ Export features to file
   ✓ 9 different visualizations

═══════════════════════════════════════════════════════════════

🛡️ SECURITY FEATURES:

   ✓ Face Recognition Authentication
   ✓ Liveness Detection (anti-spoofing)
   ✓ AES-256 File Encryption
   ✓ Account Lockout (5 failed attempts)
   ✓ Session Timeout (30 minutes)
   ✓ Rate Limiting (100 req/hour)
   ✓ Secure File Deletion (3-pass overwrite)

═══════════════════════════════════════════════════════════════

💡 TIPS & TRICKS:

   • Good Lighting: Ensure face is well-lit
   • Face Position: Keep face centered in frame
   • Distance: Sit 30-60cm from camera
   • Angles: Capture from different angles
   • Quality: System accepts HIGH/MEDIUM quality
   • Liveness: Move head slightly during capture
   • Files: Larger files take longer to encrypt

═══════════════════════════════════════════════════════════════

🔧 ADVANCED CONFIGURATION:

   Edit database/config.py to customize:
   
   • Face detection parameters
   • Feature extraction settings
   • Authentication thresholds
   • Encryption settings
   • Session timeout
   • Rate limiting
   • Logging levels

═══════════════════════════��═══════════════════════════════════

📊 ADMIN FEATURES:

   Access at: http://localhost:5000/admin
   
   Features:
   ✓ View all users
   ✓ User management
   ✓ Login attempt logs
   ✓ File access audit trail
   ✓ System statistics
   ✓ Database health monitoring
   ✓ Analytics charts

═══════════════════════════════════════════════════════════════

✅ VERIFICATION CHECKLIST:

   [ ] MySQL is running
   [ ] Password set in config.py
   [ ] Dependencies installed (pip install...)
   [ ] Database initialized (db_setup.py)
   [ ] Application started (run.py or app.py)
   [ ] Browser opened to http://localhost:5000
   [ ] Registered first user
   [ ] Tested login with face

═══════════════════════════════════════════════════════════════

🎯 THAT'S IT! You're ready to use FaceSecure!

Questions? See SETUP_GUIDE.md or USAGE.md

═══════════════════════════════════════════════════════════════