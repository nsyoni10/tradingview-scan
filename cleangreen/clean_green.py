# -*- coding: utf-8 -*-
"""clean_green.py — מרוקן את רשימת הדגל הירוקה ב-TradingView Desktop. רק לפי בקשה.

שימוש:
  python clean_green.py probe          קריאה בלבד: כמה מניות יש בירוקה ואיזה נתיב עובד
  python clean_green.py clean          מרוקן (שואל לאישור, מקלידים y)
  python clean_green.py clean --yes    מרוקן בלי שאלה (כשביקשת במפורש מ-Claude)
  python clean_green.py restore        מחזיר את מה שהיה לפני הניקוי האחרון (מהגיבוי)
"""
import sys
from tv_green import TV, read_green, symbols_of, clear_green, restore_green


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'probe'
    yes = '--yes' in sys.argv
    tv = TV()
    try:
        L, src = read_green(tv)
        syms = symbols_of(L)
        print('הרשימה הירוקה נמצאה (%s): %d מניות' % (src, len(syms)))
        if cmd == 'probe':
            print(', '.join(s.split(':')[-1] for s in syms) or '(ריקה)')
            print('מזהה הרשימה: %s, סוג: %s' % (L.get('id'), L.get('type')))
            return 0
        if cmd == 'clean':
            if not syms:
                print('הרשימה כבר ריקה.')
                return 0
            if not yes:
                a = input('למחוק את כל %d המניות מהרשימה הירוקה, כולל מה שהוספת ידנית? (y/n) ' % len(syms))
                if a.strip().lower() not in ('y', 'yes', 'כ', 'כן'):
                    print('בוטל, לא נמחק כלום.')
                    return 0
            r = clear_green(tv)
            if r.get('verified'):
                tv.refresh()
                print('✅ הרשימה הירוקה רוקנה (%d מניות). גיבוי: %s' % (r['before'], r.get('backup')))
                return 0
            print('❌ ' + r.get('error', 'לא הצלחתי'))
            return 1
        if cmd == 'restore':
            r = restore_green(tv)
            if r.get('error'):
                print('❌ ' + r['error'])
                return 1
            tv.refresh()
            print('✅ הוחזרו %d מניות מהגיבוי %s' % (len(r['added']), r['from']))
            return 0
        print(__doc__)
        return 2
    finally:
        tv.close()


if __name__ == '__main__':
    sys.exit(main())
