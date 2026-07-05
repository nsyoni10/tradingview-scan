# -*- coding: utf-8 -*-
# pmg_clean.py — clean של preMarketGaps. אפס לוגיקה משלו — רק קורא ל-watchlist clean.
# כל הלוגיקה (ניקוי ציורים + ריקון הרשימה + אימות + refresh) חיה ב-wl_clean.py.
import subprocess, sys
subprocess.run([sys.executable, r"C:\Users\nsyon\SCAN\wl_clean.py", "preMarketGaps"])
